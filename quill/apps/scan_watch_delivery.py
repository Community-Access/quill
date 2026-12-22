"""Explicit delivery of staged watch-folder items into Scan."""

from pathlib import Path

import wx

from quill.io.scanning.watch_delivery import deliver_separate_document, provenance_notes
from quill.io.scanning.watched_folders import CURRENT_SESSION, SEPARATE_DOCUMENT
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


def _complete_watch_pages(pages, item_id):
    marker = f"Watch item: {item_id}"
    prefix = f"Watch item pages: {item_id} "
    matches = [page for page in pages if marker in page.notes]
    if not matches:
        return False
    expected = {f"{prefix}{number}/{len(matches)}" for number in range(1, len(matches) + 1)}
    actual = [[note for note in page.notes if note.startswith(prefix)] for page in matches]
    return all(len(notes) == 1 for notes in actual) and {notes[0] for notes in actual} == expected


class ScanWatchDelivery:
    def deliver_watch_item(self, item):
        automatic = item.item_id in getattr(self, "_automatic_watch_items", set())
        if self.busy or self.closed:
            self.say("Scan is busy. The watched item remains in the queue.")
            if automatic:
                getattr(self, "_automatic_watch_items", set()).discard(item.item_id)
            return
        if item.mode == SEPARATE_DOCUMENT:
            self._deliver_watch_document(item)
        elif item.mode == CURRENT_SESSION:
            self._deliver_watch_pages(item, automatic=automatic)
        else:
            self.say("Unknown watch destination. The item remains in the queue.")

    def _deliver_watch_document(self, item):
        with wx.DirDialog(
            self,
            "Choose where to save this separate Scan document",
            style=wx.DD_DEFAULT_STYLE | wx.DD_DIR_MUST_EXIST,
        ) as dialog:
            if show_modal_dialog(dialog, "Save watched document") != wx.ID_OK:
                return
            destination = Path(dialog.GetPath())
        self.busy = True
        self.say("Saving the watched item as a separate document. It will not be read yet.")

        def complete(result):
            if result.exception():
                self.finish(f"Watched document not saved: {result.exception()}")
                return
            self._scan_watch_worker.submit("acknowledge", item.item_id)
            self.finish(
                f"Saved or confirmed {result.result()}. Queue confirmation is pending. "
                "Open the session to read its waiting pages."
            )

        self.worker(lambda: deliver_separate_document(item, destination), complete)

    def _deliver_watch_pages(self, item, automatic=False):
        marker = f"Watch item: {item.item_id}"
        partial = getattr(self, "_watch_partial_pages", {}).get(item.item_id, set())
        if partial.intersection(page.page_id for page in self.pages):
            self.say(
                "This item has pages from an incomplete import. Review and remove them before "
                "trying again; the item remains in the queue."
            )
            return
        if any(marker in page.notes for page in self.pages):
            expected = getattr(self, "_watch_complete_pages", {}).get(item.item_id)
            present = {page.page_id for page in self.pages if marker in page.notes}
            if (expected is None or present == expected) and _complete_watch_pages(
                self.pages, item.item_id
            ):
                self._save_watch_pages(item, automatic=automatic)
            else:
                self.say(
                    "This item already has pages in this session. Review them before importing "
                    "again; the item remains in the queue."
                )
            return
        if item.staged_path is None:
            self.say("The staged copy is missing. The item remains in the queue.")
            return
        first = len(self.pages)
        provenance = provenance_notes(item)
        if len(provenance) > 13:
            self.say("The source path is too long to record. The item remains in the queue.")
            return

        def complete(success):
            pages = self.pages[first:]
            for page in pages:
                page.source_file = ""
                if len(page.notes) + len(provenance) <= 16:
                    page.notes = (*page.notes, *provenance)
                else:
                    if len(page.notes) < 16:
                        page.notes = (*page.notes, marker)
                    success = False
            if not pages or any(len(page.notes) >= 16 for page in pages):
                success = False
            if not success:
                if not hasattr(self, "_watch_partial_pages"):
                    self._watch_partial_pages = {}
                self._watch_partial_pages[item.item_id] = {page.page_id for page in pages}
                self.say(
                    "The import was incomplete. Review retained pages before trying again; "
                    "the source remains in the queue."
                )
                return
            for index, page in enumerate(pages, 1):
                page.notes = (*page.notes, f"Watch item pages: {item.item_id} {index}/{len(pages)}")
            if not hasattr(self, "_watch_complete_pages"):
                self._watch_complete_pages = {}
            self._watch_complete_pages[item.item_id] = {page.page_id for page in pages}
            self._save_watch_pages(item)

        self.add_pictures(
            [item.staged_path], "from a watched folder", read=False, completed=complete
        )

    def _save_watch_pages(self, item, automatic=False):
        if automatic:
            getattr(self, "_automatic_watch_items", set()).discard(item.item_id)
            self.say(
                "Watched pages added automatically. Save this session to acknowledge "
                "the item; source files remain in place."
            )
            return
        answer = show_message_box(
            "Save this session now to mark the watched item complete? "
            "Choose No to leave it in the queue. Pages have not been read yet.",
            "Save watched pages",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer not in (wx.YES, wx.ID_YES):
            self.say("Pages added; the watched item stays in the queue until saved.")
            return

        def saved():
            self._scan_watch_worker.submit("acknowledge", item.item_id)
            self.finish("Session saved. Queue confirmation is pending.")

        if not self.session(True, then=saved):
            self.say("Session not saved. The watched item remains in the queue.")
