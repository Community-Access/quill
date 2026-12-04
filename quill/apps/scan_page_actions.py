"""Local commands that operate on one Scan page."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.core.atomic_io import atomic_copy
from quill.io.scanning.working_page import page_facts, working_image
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


class ScanPageActions:
    def turn_page(self, action):
        page = self.current
        page.orient(action)
        self.unsaved = True
        self.say(f"Working copy rotated {page.turns * 90} degrees clockwise from original.")

    def check_page(self):
        page = self.current
        snapshot = replace(page)
        self.busy = True
        self.say("Checking page locally.")

        def checked(result):
            message = "Image unavailable or unreadable." if result.exception() else result.result()
            self.finish(
                message if self.current is page else "Check finished for the previous page."
            )
            if self.current is page:
                show_message_box(message, "Check this page", wx.OK, self)

        self.worker(lambda: page_facts(snapshot), checked)

    def review_retry(self):
        page = self.current
        if page.candidate is None:
            return
        answer = show_message_box(
            page.candidate + "\n\nReplace this page’s editor text with the retry result?",
            "Review retry text",
            wx.YES_NO | wx.NO_DEFAULT,
            self,
        )
        if answer == wx.YES and self.current is page:
            page.corrected = page.candidate
            page.edited = self.unsaved = True
            self.editor.ChangeValue(page.corrected)
            self.say("Editor text replaced. Original OCR retained.")

    def export_working(self):
        page = self.current
        with wx.FileDialog(
            self,
            "Save working image copy",
            wildcard="PNG image (*.png)|*.png",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save working image copy") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        self.busy = True
        self.say("Saving working copy.")

        def export():
            with working_image(page.image, page.turns) as source:
                atomic_copy(source, target)

        self.worker(
            export,
            lambda result: self.finish(
                "Could not save working image."
                if result.exception()
                else "Working image copy saved."
            ),
        )
