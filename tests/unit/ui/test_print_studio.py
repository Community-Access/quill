"""Tests for Print Studio (#891): pagination-aware printing and the
accessible preview, on the real MainFrame print methods."""

from __future__ import annotations

from pathlib import Path

import pytest
import wx

from quill.core.document import Document
from quill.core.print_pagination import PrintPreview
from quill.ui.main_frame import MainFrame
from tests.wx_session import shared_wx_app


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


class _Editor:
    def __init__(self, text: str) -> None:
        self._text = text

    def GetValue(self) -> str:
        return self._text


def _build_frame(wx_app, text: str) -> MainFrame:
    frame = MainFrame.__new__(MainFrame)
    frame._wx = wx
    frame.document = Document(path=Path("note.md"))
    frame.editor = _Editor(text)
    frame.frame = wx.Frame(None)
    frame._print_data = wx.PrintData()
    frame._page_setup_data = wx.PageSetupDialogData(frame._print_data)
    frame.status: list[str] = []
    frame._set_status = lambda msg: frame.status.append(msg)
    frame._announce = lambda _msg: None
    return frame


def test_compute_print_preview_short_document_is_one_page(wx_app) -> None:
    frame = _build_frame(wx_app, "just one short line")
    preview = frame._compute_print_preview(frame.editor.GetValue())
    assert isinstance(preview, PrintPreview)
    assert preview.page_count == 1
    frame.frame.Destroy()


def test_compute_print_preview_long_document_is_multiple_pages(wx_app) -> None:
    text = "\n".join(f"line {i}" for i in range(500))
    frame = _build_frame(wx_app, text)
    preview = frame._compute_print_preview(text)
    assert preview.page_count > 1
    frame.frame.Destroy()


def test_paginate_for_dc_splits_a_long_document_into_multiple_pages(wx_app) -> None:
    # Exercises the real pagination math against a live wx.PrinterDC -- the
    # same DC type both _compute_print_preview and the actual print job use.
    text_lines = [f"line {i}" for i in range(500)]
    frame = _build_frame(wx_app, "\n".join(text_lines))
    dc = wx.PrinterDC(frame._print_data)
    pages = frame._paginate_for_dc(dc, text_lines)
    assert len(pages) >= 2
    assert sum(len(p) for p in pages) == len(text_lines)
    frame.frame.Destroy()


def test_build_text_printout_without_a_live_dc_falls_back_to_one_page(wx_app) -> None:
    # wx only attaches a real DC to a Printout during an actual print job;
    # calling OnPreparePrinting outside of one (as this unit test does) sees
    # no DC, exercising the documented fallback: treat the document as a
    # single page rather than raising.
    text = "\n".join(f"line {i}" for i in range(500))
    frame = _build_frame(wx_app, text)
    printout = frame._build_text_printout("Test", text)
    printout.OnPreparePrinting()
    _min_page, max_page, _from, _to = printout.GetPageInfo()
    assert max_page == 1
    printout.Destroy()
    frame.frame.Destroy()


def test_build_text_printout_with_explicit_pages_restricts_to_valid_pages(wx_app) -> None:
    # With no live DC the fallback is a single real page; requesting pages
    # [1, 3] must be filtered down to just the page that actually exists.
    text = "short document"
    frame = _build_frame(wx_app, text)
    printout = frame._build_text_printout("Test", text, pages=[1, 3])
    printout.OnPreparePrinting()
    _min_page, max_page, _from, _to = printout.GetPageInfo()
    assert max_page == 1
    printout.Destroy()
    frame.frame.Destroy()


def test_print_studio_cancelled_dialog_does_not_print(wx_app, monkeypatch) -> None:
    class _FakeDialog:
        def __init__(self, parent, preview, announce_cb=None) -> None:
            pass

        def show(self) -> bool:
            return False

        def close(self) -> None:
            pass

    ran: list[bool] = []
    monkeypatch.setattr("quill.ui.print_studio_dialog.PrintStudioDialog", _FakeDialog)
    frame = _build_frame(wx_app, "hello world")
    frame._run_print_job = lambda printout: ran.append(True)
    frame.print_studio()
    assert ran == []
    assert frame.status == ["Print Studio cancelled"]
    frame.frame.Destroy()


def test_print_studio_accepted_runs_the_print_job_with_selected_pages(wx_app, monkeypatch) -> None:
    from quill.core.print_pagination import PageSetOption

    class _FakeDialog:
        def __init__(self, parent, preview, announce_cb=None) -> None:
            self.page_set = PageSetOption.ALL
            self.reverse = False
            self.skip_first_page = False

        def show(self) -> bool:
            return True

        def close(self) -> None:
            pass

    captured: dict[str, object] = {}
    monkeypatch.setattr("quill.ui.print_studio_dialog.PrintStudioDialog", _FakeDialog)
    frame = _build_frame(wx_app, "hello world")
    frame._run_print_job = lambda printout: captured.__setitem__("printout", printout)
    frame.print_studio()
    assert "printout" in captured
    captured["printout"].Destroy()
    frame.frame.Destroy()


def test_print_studio_no_matching_pages_reports_status_without_printing(
    wx_app, monkeypatch
) -> None:
    from quill.core.print_pagination import PageSetOption

    class _FakeDialog:
        def __init__(self, parent, preview, announce_cb=None) -> None:
            self.page_set = PageSetOption.EVEN
            self.reverse = False
            self.skip_first_page = False

        def show(self) -> bool:
            return True

        def close(self) -> None:
            pass

    ran: list[bool] = []
    monkeypatch.setattr("quill.ui.print_studio_dialog.PrintStudioDialog", _FakeDialog)
    frame = _build_frame(wx_app, "just one short line")  # single page -> no even pages
    frame._run_print_job = lambda printout: ran.append(True)
    frame.print_studio()
    assert ran == []
    assert "No pages match" in frame.status[-1]
    frame.frame.Destroy()


def test_paginate_for_dc_wraps_long_lines_instead_of_clipping_them() -> None:
    """#3792: one long paragraph line must become several drawn rows, not be cut off."""
    from types import SimpleNamespace

    from quill.ui.main_frame_print import PrintMixin

    class FakeDC:
        def SetFont(self, _font) -> None:
            pass

        def GetSize(self) -> tuple[int, int]:
            return (300, 400)  # 200 usable px across, 300 down at 50 px margins

        def GetTextExtent(self, text: str) -> tuple[int, int]:
            return (len(text) * 10, 18)  # 20 characters fit a row; 15 rows a page

    fake_self = SimpleNamespace(_PRINT_MARGIN_PX=50, _print_font=lambda: None)
    paragraph = "word " * 100  # 500 characters on one logical line
    pages = PrintMixin._paginate_for_dc(fake_self, FakeDC(), [paragraph.strip()])
    rows = [row for page in pages for row in page]
    assert len(rows) > 20
    assert all(len(row) <= 20 for row in rows)
    assert len(pages) > 1


def test_print_studio_uses_heading_marked_printable_text() -> None:
    from pathlib import Path

    source = Path("quill/ui/main_frame_print.py").read_text(encoding="utf-8")
    studio = source.split("def print_studio(", 1)[1].split("def _run_print_job", 1)[0]
    assert "text = self._printable_text()" in studio
    assert "text = self.editor.GetValue()" not in studio


def test_page_setup_margins_decide_where_quill_draws_plain_text() -> None:
    """#3173, in QUILL too: the margins Print Studio reads out are the page's."""
    from types import SimpleNamespace

    from quill.ui.main_frame_print import PrintMixin

    class FakeDC:
        def SetFont(self, _font) -> None:
            pass

        def GetSize(self) -> tuple[int, int]:
            return (2400, 3000)

        def GetPPI(self) -> tuple[int, int]:
            return (300, 300)

        def GetTextExtent(self, text: str) -> tuple[int, int]:
            return (len(text) * 20, 48)

    def setup(left: int, top: int, right: int, bottom: int) -> SimpleNamespace:
        return SimpleNamespace(
            GetMarginTopLeft=lambda: SimpleNamespace(x=left, y=top),
            GetMarginBottomRight=lambda: SimpleNamespace(x=right, y=bottom),
        )

    def frame(page_setup: SimpleNamespace) -> SimpleNamespace:
        return SimpleNamespace(
            _PRINT_MARGIN_PX=50, _print_font=lambda: None, _page_setup_data=page_setup
        )

    unset = PrintMixin._print_text_area(frame(setup(0, 0, 0, 0)), FakeDC())
    # Fifty screen pixels, at this printer's 300 dots an inch.
    assert (unset.left, unset.top, unset.width, unset.height) == (156, 156, 2088, 2688)

    wide = PrintMixin._print_text_area(frame(setup(50, 40, 50, 40)), FakeDC())
    assert (wide.left, wide.top) == (round(50 * 300 / 25.4), round(40 * 300 / 25.4))

    lines = [("word " * 80).strip()] * 60
    default_pages = PrintMixin._paginate_for_dc(frame(setup(0, 0, 0, 0)), FakeDC(), lines)
    wide_pages = PrintMixin._paginate_for_dc(frame(setup(50, 40, 50, 40)), FakeDC(), lines)
    assert len(wide_pages) > len(default_pages)
    assert all(len(row) * 20 <= wide.width for page in wide_pages for row in page)


def test_text_prints_at_its_point_size_on_a_printer_not_in_screen_pixels(wx_app) -> None:
    """Ten points on a 600 dpi printer is 83 dots tall, not the screen's 13.

    wx sizes a font in screen pixels and a printer DC draws them as its own
    dots, so a real job came out at 1.8 points with 300 lines on a sheet.
    """
    from quill.ui.print_font import font_for_dc, printed_pixel_height

    assert printed_pixel_height(10, 600) == 83
    assert printed_pixel_height(11, 96) == 15

    class PrinterLikeDC:
        """Reports the height of whatever font it was last given, as wx does."""

        def __init__(self, ppi: int) -> None:
            self._ppi = ppi
            self.font = None

        def GetPPI(self) -> tuple[int, int]:
            return (self._ppi, self._ppi)

        def SetFont(self, font) -> None:
            self.font = font

        def GetCharHeight(self) -> int:
            return int(self.font.GetPixelSize().height)

    font = wx.Font(10, wx.FONTFAMILY_TELETYPE, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL)
    on_paper = font_for_dc(font, PrinterLikeDC(600))
    assert on_paper.GetPixelSize().height == 83
    assert on_paper.GetFaceName() == font.GetFaceName()
    # A device already drawing it at the right size gets the same font back.
    assert font_for_dc(font, PrinterLikeDC(96)) is font
    # And nothing that goes wrong here may stop a print job.
    assert font_for_dc(None, object()) is None
