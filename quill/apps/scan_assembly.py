"""Move existing page records without replacing their images or text."""

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import wx

from quill.apps.scan_image_menu import ScanImageMenu
from quill.apps.scan_pair import PairCommands
from quill.io.scanning.alt_text import offer_file_alt_text
from quill.io.scanning.document import ScanPage, WorkingImageUndo
from quill.io.scanning.inbox import import_image
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


class AssemblyCommands(ScanImageMenu, PairCommands):
    move_history = ()

    def confirm_discard(self):
        return (
            not self.unsaved
            or show_message_box(
                "Discard unsaved changes? Save a session or export the pages you want to keep.",
                "QUILL Scan",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            == wx.YES
        )

    def assembly_commands(self):
        return [
            *self.pair_commands(),
            ("move_page", "Move current page to position...", self.move_page),
            (
                "insert_page",
                "Insert image before current page...",
                lambda: self.assembly_import(False),
            ),
            ("rescan_page", "Rescan current working image...", self.rescan_page),
            ("remove_page", "Remove current page...", self.remove_page),
            ("undo_move", "Undo last arrangement", self.undo_page_move),
        ]

    def assembly_states(self):
        return {
            **self.pair_states(),
            **self.image_states(),
            "insert_page": not self.busy and len(self.pages) < MAX_PAGES,
            "rescan_page": not self.busy
            and self.current is not None
            and self.scanners.GetSelection() != wx.NOT_FOUND,
            "remove_page": not self.busy and self.current is not None,
            "move_page": not self.busy and len(self.pages) > 1,
            "undo_move": not self.busy
            and bool(self.move_history or (self.current and self.current.image_undo)),
        }

    def move_page(self):
        if self.busy or self.current is None or len(self.pages) < 2:
            return
        page = self.current
        original = next(i for i, p in enumerate(self.pages) if p is page)
        labels = [f"Position {i + 1} of {len(self.pages)}" for i in range(len(self.pages))]
        with wx.SingleChoiceDialog(
            self, "Choose the final position of the current page.", "Move page", labels
        ) as dialog:
            dialog.SetSelection(original)
            if show_modal_dialog(dialog, "Move page") != wx.ID_OK:
                return
            target = dialog.GetSelection()
        if original == target:
            return
        self.remember(lambda: self.relocate(self.pages.index(page), original))
        self.relocate(original, target)

    def undo_page_move(self):
        if self.busy:
            return
        if not self.move_history:
            page = self.current
            if page is not None and page.image_undo is not None:
                self.restore_working_image(page, page.image_undo)
            return
        revert = self.move_history[-1]
        self.move_history = self.move_history[:-1]
        revert()
        self.update()

    def relocate(self, source, target):
        moved = self.pages.pop(source)
        self.pages.insert(target, moved)
        self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
        self.select_page(next(i for i, p in enumerate(self.pages) if p is self.current))
        self.unsaved = True
        self.say(f"Moved page {source + 1} to position {target + 1}.")

    def remember(self, revert):
        self.move_history = (*self.move_history[-63:], revert)

    def new_capture_record(self):
        return ScanPage(Path(self.storage.name) / f"capture-{uuid4().hex}.png")

    def redraw_pages(self, focus):
        self.page_list.SetItems([p.label(i) for i, p in enumerate(self.pages, 1)])
        if focus is not None:
            self.select_page(self.pages.index(focus))
        else:
            self.current = None
            self.editor.ChangeValue("")
            self.editor.SetEditable(False)
            self.page_list.SetFocus()
        self.unsaved = True
        self.update()

    def picture_file_of(self, page):
        """The person's own picture file behind *page*, if it is still there and
        no other page in the document came from it; otherwise None."""
        if not page.source_file:
            return None
        path = Path(page.source_file)
        shared = any(p is not page and p.source_file == page.source_file for p in self.pages)
        return path if path.is_file() and not shared else None

    def remove_page(self):
        """Remove the current page (Delete in the page list, or the Page menu).

        Scan > Scanning options decides whether to ask, and, when it does not,
        whether the page's own picture file goes to the Recycle Bin with it.
        The page comes back with Ctrl+Z (Edit > Undo, which reaches Page >
        Arrange > Undo last arrangement outside a text box); a file sent to the
        Recycle Bin comes back from there.
        """
        page = self.current
        if page is None or self.busy:
            return
        index = self.pages.index(page)
        picture = self.picture_file_of(page)
        options = self.options
        delete_file = bool(picture) and options.remove_picture_files
        if options.ask_before_removing:
            answer = self.ask_to_remove(index, picture)
            if answer is None:
                return
            delete_file = answer
        self.remove_record(page)

        def undo():
            self.pages.insert(index, page)
            self.redraw_pages(page)
            self.say("Removed page restored.")

        self.remember(undo)
        if not delete_file:
            self.say("Page removed. Press Ctrl+Z to bring it back.")
            return
        from quill.core.native_trash import trash_name
        from quill.platform.windows.recycle_bin import send_to_recycle_bin

        if send_to_recycle_bin(picture):
            self.say(
                f"Page removed, and {picture.name} sent to the {trash_name()}. "
                "Press Ctrl+Z to bring the page back."
            )
        else:
            self.say(f"Page removed. {picture.name} could not be deleted and is still there.")

    def ask_to_remove(self, index, picture):
        """True: remove the page and its file; False: the page only; None: neither."""
        if picture is None:
            answer = show_message_box(
                f"Remove page {index + 1} from this document?",
                "Remove page",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            return False if answer == wx.YES else None
        from quill.core.native_trash import trash_name

        answer = show_message_box(
            f"Remove page {index + 1} from this document?\n\n"
            f"It came from a picture on this computer: {picture.name}, in {picture.parent}. "
            f"Also send that picture to the {trash_name()}?\n\n"
            "Yes removes the page and the picture. No removes only the page. "
            "Cancel keeps both.\n\n"
            "To stop being asked, turn off Ask before removing a page, under Scan, "
            "Scanning options.",
            "Remove page",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT,
            self,
        )
        if answer == wx.CANCEL:
            return None
        return answer == wx.YES

    def take_out_inserted(self, page):
        """Undo an insertion, and say so: a page leaving silently is a page lost."""
        if page not in self.pages:
            return
        number = self.pages.index(page) + 1
        self.remove_record(page)
        self.say(f"Inserted page {number} taken out.")

    def remove_record(self, page):
        index = self.pages.index(page)
        self.pages.pop(index)
        focus = self.current
        if focus is page:
            focus = self.pages[min(index, len(self.pages) - 1)] if self.pages else None
        self.redraw_pages(focus)

    def assembly_import(self, replace):
        if self.busy:
            return
        anchor = self.current
        with wx.FileDialog(
            self,
            "Choose local replacement or insert image",
            wildcard="PNG and JPEG|*.png;*.jpg;*.jpeg",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if show_modal_dialog(dlg, "Choose page image") != wx.ID_OK:
                return
            source = Path(dlg.GetPath())
        record = self.new_capture_record()
        self.busy = True
        self.say("Reading selected image.")

        def read():
            used = sum(p.stat().st_size for p in Path(self.storage.name).rglob("*.png"))
            evidence = import_image(source, record.image, MAX_SESSION - used)
            # A replacement keeps the page's own text; only an inserted page is offered
            # the alternative text its picture file carries.
            return evidence, (not replace) and offer_file_alt_text(record, source)

        def saved(result):
            if result.exception():
                self.finish(f"Image unchanged. {result.exception()}")
                return
            record.import_evidence, offered = result.result()
            if replace:
                self.complete_rescan(anchor, record, "")
            else:
                self.pages.insert(self.pages.index(anchor) if anchor else 0, record)
                self.remember(lambda: self.take_out_inserted(record))
                self.redraw_pages(record)
                own = (
                    " Its picture brought its own alternative text; review it with "
                    "Alternative text."
                    if offered
                    else ""
                )
                self.finish(f"Page inserted. Press Ctrl+Z to take it out again.{own}")

        self.worker(read, saved)

    def crop_side(self, initial="0 0 0 0"):
        from quill.io.scanning.card_crop import crop_side
        from quill.io.scanning.geometry import working_geometry

        page = self.current
        if page is None or self.busy:
            return
        with wx.TextEntryDialog(
            self,
            "Percent to remove from left, top, right and bottom, separated by spaces. "
            "An optional fifth percentage adds padding to every edge. Zero keeps an edge. "
            "Cancel keeps all edges.",
            "Crop working side",
            initial,
        ) as dialog:
            if show_modal_dialog(dialog, "Crop working side") != wx.ID_OK:
                return
            try:
                values = tuple(int(part) for part in dialog.GetValue().split())
                if len(values) == 5:
                    *insets, padding = values
                    if any(not 0 <= n < 100 for n in values):
                        raise ValueError
                    margins = tuple(max(0, n - padding) for n in insets)
                else:
                    margins = values
            except ValueError:
                self.say("Crop unchanged. Enter four whole percentages.")
                return
        if margins == (0, 0, 0, 0):
            self.say("All edges retained.")
            return
        record = self.new_capture_record()
        source, turns = page.working_source, page.turns
        snapshot = replace(page)
        self.busy = True
        self.say("Cropping local working copy.")

        def finished(result):
            if result.exception():
                self.finish(f"Crop unchanged. {result.exception()}")
            elif (
                self.current is not page
                or page.turns != turns
                or page.working_source != source
                or not any(existing is page for existing in self.pages)
            ):
                record.image.unlink(missing_ok=True)
                self.finish("Page changed. The crop was not applied.")
            else:
                record.geometry = result.result()
                self.complete_rescan(
                    page, record, "", "Working side cropped. Alt+Shift+Z restores its edges."
                )

        def crop():
            geometry = working_geometry(snapshot)
            steps = crop_side(source, turns, record.image, margins)
            if geometry and working_geometry(snapshot) != geometry:
                record.image.unlink(missing_ok=True)
                raise ValueError("Page image changed during cropping.")
            try:
                if geometry:
                    return geometry.append(*steps).with_working_image(record.image)
                return None
            except (OSError, ValueError):
                return None

        self.worker(crop, finished)

    def rescan_page(self):
        if (
            show_message_box(
                "Rescan this page? Its original image and text are retained.",
                "Rescan page",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            == wx.YES
        ):
            self.scan(False, replace_page=self.current)

    def complete_rescan(self, page, record, issue, done=None):
        if issue:
            record.image.unlink(missing_ok=True)
            self.finish(f"Replacement cancelled. Prior image retained. {issue}")
            return
        previous_undo = page.image_undo
        old = WorkingImageUndo.of(page)

        def undo():
            self.restore_working_image(page, old, previous_undo)

        self.remember(self.image_step(page, undo))
        page.image_undo = old
        page.replacement = record.image
        page.geometry = record.geometry
        page.text_image_stale = bool(
            page.text_image_stale
            or page.attempted
            or page.original
            or page.corrected
            or page.reading
            or page.comparison
        )
        page.reading, page.comparison = None, []
        page.summary, page.notes = "", ()
        page.mail_review = None
        page.table_review = None
        page.table_review_stale = False
        page.turns, page.history, page.candidate, page.problem = 0, (), None, ""
        page.import_evidence = record.import_evidence
        self.unsaved = True
        # One outcome, said once: a crop, a flip or a clean-up says its own.
        self.finish(
            done
            or "Working image replaced. Earlier text and edits are retained but may not match. "
            "To read the new picture, choose Read, Read this page again."
        )

    def restore_working_image(self, page, old, previous_undo=None):
        page.replacement = old.replacement
        page.geometry = old.geometry
        page.turns, page.history, page.candidate = old.turns, old.history, old.candidate
        page.import_evidence, page.problem = old.import_evidence, old.problem
        page.original, page.attempted = old.original, old.attempted
        page.reading, page.comparison = old.reading, list(old.comparison)
        page.text_image_stale = old.text_image_stale or page.corrected != old.corrected
        page.image_undo = previous_undo
        page.summary, page.notes = old.summary, old.notes
        page.mail_review = old.mail_review
        page.table_review = old.table_review
        page.table_review_stale = old.table_review_stale
        if page.corrected != page.original:
            page.edited = True
        self.redraw_pages(page)
        self.say("Previous working image restored. Editor text retained.")
