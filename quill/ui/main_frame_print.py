"""Printing commands for MainFrame (#891, #892) -- Page Setup, Print, Print
Studio's accessible preview + odd/even/reverse/skip-first-page options, and
the Header/Footer Builder.

Extracted into a mixin (CQ-1). ``PrintMixin`` relies on ``self.editor``,
``self.document``, ``self.frame``, ``self._wx``, ``self._print_data``,
``self._page_setup_data``, ``self._set_status``, ``self._announce``,
``self._show_modal_dialog``, and ``self._show_message_box`` staying on
``MainFrame``.

Print Studio sits *before* the OS print dialog, not in place of it: no
WYSIWYG renderer (explicitly out of scope, per #891), just a spoken/textual
preview -- "3 pages, Letter, default margins" -- and a page-set choice, both
computed from the pure :mod:`quill.core.print_pagination` before any native
dialog opens. Header/footer *authoring* (#892) is a keyboard-first builder
over a small, fixed token set (:mod:`quill.core.header_footer`), stored per
document (:mod:`quill.core.header_footer_store`) and drawn on every printed
page here -- DOCX/RTF native header/footer export is a deliberately
separate follow-up (add.md's own note: confirm the round-trip before
committing further, once real usage is in).
"""

from __future__ import annotations

import datetime


class PrintMixin:
    """Page Setup, Print, Print Studio, and the Header/Footer Builder."""

    _PRINT_MARGIN_PX = 50
    _PRINT_FONT_POINT_SIZE = 10

    def _print_font(self) -> object:
        wx = self._wx
        return wx.Font(
            self._PRINT_FONT_POINT_SIZE,
            wx.FONTFAMILY_TELETYPE,
            wx.FONTSTYLE_NORMAL,
            wx.FONTWEIGHT_NORMAL,
        )

    def _paginate_for_dc(self, dc: object, lines: list[str]) -> list[list[str]]:
        from quill.core.print_pagination import paginate_lines, wrap_lines
        from quill.ui.print_font import font_for_dc

        # At its size on paper: wx draws a font in screen pixels, which on a
        # 600 dpi printer is text under a millimetre tall (quill.ui.print_font).
        dc.SetFont(font_for_dc(self._print_font(), dc))
        area = PrintMixin._print_text_area(self, dc)
        line_height = dc.GetTextExtent("A")[1] + 2
        lines_per_page = max(1, area.height // line_height)
        # DrawText never wraps: break long lines to the printable width first, so the
        # page count and the printout agree and nothing is cut off at the right edge.
        wrapped = wrap_lines(lines, area.width, lambda text: dc.GetTextExtent(text)[0])
        return paginate_lines(wrapped, lines_per_page)

    def _print_margins_mm(self) -> tuple[int, int, int, int]:
        """Page Setup's margins as left, top, right, bottom millimetres.

        All zero until somebody sets them, which Print Studio reads out as
        "default margins" and the page draws at the fifty pixels it always
        has, now scaled to the printer.
        """
        setup = getattr(self, "_page_setup_data", None)
        try:
            top_left = setup.GetMarginTopLeft()
            bottom_right = setup.GetMarginBottomRight()
            return (
                int(top_left.x),
                int(top_left.y),
                int(bottom_right.x),
                int(bottom_right.y),
            )
        except Exception:  # noqa: BLE001 - no page setup yet is "no margins set"
            return (0, 0, 0, 0)

    def _print_text_area(self, dc: object) -> object:
        """Where text goes on *dc*'s page: inside Page Setup's margins.

        The margins Print Studio announces are the ones the page is drawn
        with; they were announced and then ignored (#3173, found in QUILL
        Lite, and true here for the same reason). The arithmetic is
        :func:`quill.core.print_pagination.text_area`, which QUILL Lite prints
        through too.
        """
        from quill.core.print_pagination import text_area

        try:
            ppi = dc.GetPPI()
            resolution = (int(ppi[0]) or 96, int(ppi[1]) or 96)
        except Exception:  # noqa: BLE001 - a DC that cannot say its resolution
            resolution = (96, 96)
        paper = None
        try:
            rect = dc.GetPaperRect()
            paper = (int(rect.x), int(rect.y), int(rect.width), int(rect.height))
        except Exception:  # noqa: BLE001 - not a printer DC: the surface is the sheet
            paper = None
        return text_area(
            tuple(dc.GetSize()),
            PrintMixin._print_margins_mm(self),
            resolution,
            paper_rect=paper,
        )

    #: What both commands say when Windows has no printer to offer (#4691 row
    #: 9). It names the cause and the remedy, because "Printing cancelled" --
    #: what wx reports when the native dialog could not open -- blames a
    #: choice the user never made.
    _NO_PRINTER_MESSAGE = (
        "No printer is available, so nothing was printed. "
        "Add a printer in Windows Settings, then try again."
    )

    def _printer_dc(self) -> object | None:
        """A usable ``wx.PrinterDC`` for the current print data, or ``None``.

        With no printer installed (or the spooler stopped) wx still returns a
        DC object, but one that is not ``IsOk()``: its size is zero and its
        text metrics assert, which is how Print Studio used to fall over
        before it had shown anything (#4691 row 9). Never raises.
        """
        try:
            dc = self._wx.PrinterDC(self._print_data)
            return dc if dc.IsOk() else None
        except Exception:  # noqa: BLE001 - "no printer" must not be a traceback
            return None

    def _compute_print_preview(self, text: str) -> object | None:
        """A :class:`~quill.core.print_pagination.PrintPreview` for *text*.

        ``None`` when there is no printer to measure against.

        Uses a throwaway ``wx.PrinterDC`` for realistic font-metric-based
        pagination without starting an actual print job -- the same DC type
        ``print_document`` prints through, so the page count Print Studio
        shows matches what actually prints.
        """
        from quill.core.print_pagination import PrintPreview, margins_text, paper_name

        dc = self._printer_dc()
        if dc is None:
            return None
        pages = self._paginate_for_dc(dc, text.splitlines() or [""])
        paper_id = self._page_setup_data.GetPaperId()
        top_left = tuple(self._page_setup_data.GetMarginTopLeft())
        bottom_right = tuple(self._page_setup_data.GetMarginBottomRight())
        return PrintPreview(
            page_count=len(pages),
            paper_name=paper_name(int(paper_id)),
            margins_text=margins_text(top_left, bottom_right),
        )

    def _draw_header_footer_row(
        self,
        dc: object,
        left: str,
        center: str,
        right: str,
        y: int,
        width: int,
        *,
        left_x: int | None = None,
        right_x: int | None = None,
    ) -> None:
        """One header or footer row, between *left_x* and *right_x*.

        Those are the text area's edges, so the row lines up with the text
        under Page Setup's margins; left out, they are the old fixed margin.
        """
        margin = self._PRINT_MARGIN_PX
        start = margin if left_x is None else left_x
        end = width - margin if right_x is None else right_x
        if left:
            dc.DrawText(left, start, y)
        if center:
            text_width = dc.GetTextExtent(center)[0]
            dc.DrawText(center, start + (end - start - text_width) // 2, y)
        if right:
            text_width = dc.GetTextExtent(right)[0]
            dc.DrawText(right, end - text_width, y)

    def _build_text_printout(
        self,
        title: str,
        text: str,
        pages: list[int] | None = None,
        header_footer: object | None = None,
    ) -> object:
        from quill.core.header_footer import render_zone
        from quill.ui.print_font import font_for_dc

        wx = self._wx
        font = self._print_font()
        lines = text.splitlines() or [""]
        paginate_for_dc = self._paginate_for_dc
        text_area_for = self._print_text_area
        margins_set = any(self._print_margins_mm())
        draw_row = self._draw_header_footer_row
        doc_title = title.rsplit(".", 1)[0] if "." in title else title
        today = datetime.date.today().isoformat()

        class _TextPrintout(wx.Printout):
            def __init__(self, print_title: str) -> None:
                super().__init__(print_title)
                self._pages: list[list[str]] = [lines]
                self._print_order: list[int] = [1]

            def OnPreparePrinting(self) -> None:
                dc = self.GetDC()
                self._pages = paginate_for_dc(dc, lines) if dc is not None else [lines]
                if pages is not None:
                    self._print_order = [p for p in pages if 1 <= p <= len(self._pages)]
                else:
                    self._print_order = list(range(1, len(self._pages) + 1))

            def OnPrintPage(self, page_index: int) -> bool:
                dc = self.GetDC()
                if dc is None or not (1 <= page_index <= len(self._print_order)):
                    return False
                real_page = self._print_order[page_index - 1]
                dc.SetFont(font_for_dc(font, dc))
                width, height = dc.GetSize()
                area = text_area_for(dc)
                line_height = dc.GetTextExtent("A")[1] + 2
                if margins_set:
                    # A line and a half clear of the text, inside the margin.
                    header_y = max(0, area.top - line_height - line_height // 2)
                    footer_y = min(height - line_height, area.bottom + line_height // 2)
                else:
                    # Where they always were, in the fifty-pixel margin.
                    header_y = area.top // 4
                    footer_y = height - (height - area.bottom) // 2

                if header_footer is not None:
                    is_first = real_page == 1
                    use_first = is_first and header_footer.first_page_different
                    displayed_page = header_footer.start_page_number + (real_page - 1)
                    ctx = {
                        "title": doc_title,
                        "filename": title,
                        "date": today,
                        "page_number": displayed_page,
                        "page_number_style": header_footer.page_number_style,
                    }
                    h_left, h_center, h_right = (
                        (
                            header_footer.first_page_header_left,
                            header_footer.first_page_header_center,
                            header_footer.first_page_header_right,
                        )
                        if use_first
                        else (
                            header_footer.header_left,
                            header_footer.header_center,
                            header_footer.header_right,
                        )
                    )
                    f_left, f_center, f_right = (
                        (
                            header_footer.first_page_footer_left,
                            header_footer.first_page_footer_center,
                            header_footer.first_page_footer_right,
                        )
                        if use_first
                        else (
                            header_footer.footer_left,
                            header_footer.footer_center,
                            header_footer.footer_right,
                        )
                    )
                    draw_row(
                        dc,
                        render_zone(h_left, **ctx) if h_left else "",
                        render_zone(h_center, **ctx) if h_center else "",
                        render_zone(h_right, **ctx) if h_right else "",
                        header_y,
                        width,
                        left_x=area.left,
                        right_x=area.right,
                    )
                    draw_row(
                        dc,
                        render_zone(f_left, **ctx) if f_left else "",
                        render_zone(f_center, **ctx) if f_center else "",
                        render_zone(f_right, **ctx) if f_right else "",
                        footer_y,
                        width,
                        left_x=area.left,
                        right_x=area.right,
                    )

                y = area.top
                for line in self._pages[real_page - 1]:
                    dc.DrawText(line, area.left, y)
                    y += line_height
                return True

            def HasPage(self, page: int) -> bool:
                return 1 <= page <= len(self._print_order)

            def GetPageInfo(self) -> tuple[int, int, int, int]:
                count = max(1, len(self._print_order))
                return (1, count, 1, count)

        return _TextPrintout(title)

    def page_setup(self) -> None:
        wx = self._wx
        dialog = wx.PageSetupDialog(self.frame, self._page_setup_data)
        try:
            if self._show_modal_dialog(dialog, "Page Setup") != wx.ID_OK:
                self._set_status("Page setup cancelled")
                return
            self._page_setup_data = dialog.GetPageSetupData()
            self._print_data = self._page_setup_data.GetPrintData()
            self._set_status("Page setup updated")
        finally:
            dialog.Destroy()

    def _header_footer_store(self) -> object:
        if not hasattr(self, "_header_footer_store_instance"):
            from quill.core.header_footer_store import HeaderFooterStore
            from quill.core.paths import app_data_dir

            self._header_footer_store_instance = HeaderFooterStore.load(
                app_data_dir() / "header_footer.json"
            )
        return self._header_footer_store_instance

    def _current_header_footer_spec(self) -> object | None:
        from quill.core.header_footer_store import key_for

        return self._header_footer_store().get(key_for(self.document.path))

    def edit_header_footer(self) -> None:
        """File > Header and Footer...: the keyboard-first builder (#892)."""
        from quill.core.header_footer_store import key_for
        from quill.ui.header_footer_dialog import HeaderFooterDialog

        key = key_for(self.document.path)
        if key is None:
            self._set_status("Save the document first to set its header and footer.")
            return
        dlg = HeaderFooterDialog(
            self.frame, self._current_header_footer_spec(), announce_cb=self._announce
        )
        result = dlg.show()
        dlg.close()
        if result is None:
            self._set_status("Header and footer unchanged")
            return
        self._header_footer_store().set(key, result)
        self._set_status("Header and footer saved")

    def print_document(self) -> None:
        printout = self._build_text_printout(
            self.document.name,
            self._printable_text(),
            header_footer=self._current_header_footer_spec(),
        )
        self._run_print_job(printout)

    def _printable_text(self) -> str:
        """The document as text for printing, with headings marked.

        QUILL printed ``editor.GetValue()`` and nothing else, so a rich document
        came out as a wall of body text with every heading, every bold run and
        every list gone -- while QUILL Lite at least wrote the level in front of
        each heading line, which made the **small** product better on paper
        (bad.md PR1). The marker is core's, so the two print the same thing.

        Plain and markup documents are untouched: a Markdown heading already
        carries its own ``##`` onto the page.
        """
        from quill.core.print_pagination import mark_headings_for_print

        text = self.editor.GetValue()
        lines = text.splitlines() or [""]
        levels = self._heading_levels_by_line(text)
        return "\n".join(mark_headings_for_print(lines, levels))

    def _heading_levels_by_line(self, text: str) -> dict[int, int]:
        """``{line index: level}`` for a rich document. Empty for anything else.

        Best effort and never raises: printing must not fail because a readback
        from the Text Object Model did.
        """
        richedit = getattr(self, "_active_richedit", None)
        surface = richedit() if callable(richedit) else None
        if surface is None or not hasattr(surface, "all_headings"):
            return {}
        try:
            return {
                text.count("\n", 0, min(int(offset), len(text))): int(level)
                for offset, level, _title in surface.all_headings()
            }
        except Exception:  # noqa: BLE001 - a readback failure is not a failed print
            return {}

    def print_studio(self) -> None:
        """File > Print Studio...: an accessible preview + page-set options.

        Computes real pagination first (the same DC type the print job
        itself uses, so the page count matches what actually prints), shows
        Print Studio, then hands off to the identical ``wx.Printer`` flow
        ``print_document`` uses -- Print Studio is a step *before* the OS
        print dialog, not a replacement for it (no WYSIWYG renderer; that
        is explicitly out of scope).
        """
        from quill.core.print_pagination import select_pages
        from quill.ui.print_studio_dialog import PrintStudioDialog

        text = self._printable_text()
        preview = self._compute_print_preview(text)
        if preview is None:
            # A dialog, not a status line: the command was asked to open a
            # window and is opening none, so the refusal is the only thing
            # that happens and must not be missable.
            self._show_message_box(
                self._NO_PRINTER_MESSAGE, "Print Studio", self._wx.ICON_INFORMATION | self._wx.OK
            )
            self._set_status("No printer is available")
            return
        dlg = PrintStudioDialog(self.frame, preview, announce_cb=self._announce)
        accepted = dlg.show()
        dlg.close()
        if not accepted:
            self._set_status("Print Studio cancelled")
            return
        pages = select_pages(
            preview.page_count,
            page_set=dlg.page_set,
            reverse=dlg.reverse,
            skip_first_page=dlg.skip_first_page,
        )
        if not pages:
            self._set_status("No pages match the chosen options -- nothing to print.")
            return
        printout = self._build_text_printout(
            self.document.name, text, pages=pages, header_footer=self._current_header_footer_spec()
        )
        self._run_print_job(printout)

    def _run_print_job(self, printout: object) -> None:
        wx = self._wx
        printer = wx.Printer(wx.PrintDialogData(self._print_data))
        self.cue_printing(finished=False)
        try:
            success = bool(printer.Print(self.frame, printout, True))
        except Exception as error:
            printout.Destroy()
            self._show_message_box(f"Printing failed: {error}", "Print", wx.ICON_ERROR | wx.OK)
            return
        if not success:
            read_last_error = getattr(printer, "GetLastError", None)
            last_error = read_last_error() if callable(read_last_error) else None
            cancelled_code = getattr(wx, "PRINTER_CANCELLED", None)
            no_error_code = getattr(wx, "PRINTER_NO_ERROR", None)
            printout.Destroy()
            if callable(getattr(wx, "PrinterDC", None)) and self._printer_dc() is None:
                # wx reports a native print dialog that could not open as
                # PRINTER_CANCELLED, so without this check a machine with no
                # printer was told the user had cancelled (#4691 row 9).
                # Windows has usually shown its own "install a printer" box
                # by now; this is the outcome, said once, with no second box.
                self._set_status(self._NO_PRINTER_MESSAGE)
                return
            if last_error == cancelled_code or last_error in {None, no_error_code}:
                self._set_status("Printing cancelled")
                return
            self._show_message_box("Printing failed.", "Print", wx.ICON_ERROR | wx.OK)
            return
        self._print_data = printer.GetPrintDialogData().GetPrintData()
        printout.Destroy()
        # Handed to the spooler, which is as far as this app can see -- and it
        # is the fact the user is waiting for.
        self.cue_printing(finished=True)
        self._set_status("Printed document")
