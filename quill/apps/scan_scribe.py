"""Explicit, per-document Scribe conversion for the standalone scanner."""

from pathlib import Path

import wx

from quill.core.scribe import unavailable_reason
from quill.ui.dialog_contract import show_message_box
from quill.ui.scribe_app_host import AppScribeHost, AppScribeMixin


class ScanScribeHost(AppScribeHost):
    scribe_image_descriptions_allowed = False

    def scribe_ai_off(self):
        return True

    def scribe_announce(self, text):
        self._owner.say(text)
        self.scribe_said(text)

    def scribe_status_text(self, text):
        self._owner.state = text
        self._owner.update()


class ScanScribeMixin(AppScribeMixin):
    scribe_app_name = "QUILL Scan"

    def scribe_file_commands(self):
        return [
            (
                "scribe_page",
                "Convert page &image with Scribe for Documents...",
                lambda: self.convert_with_scribe(True),
            ),
            (
                "scribe_file",
                "Convert saved &file with Scribe for Documents...",
                lambda: self.convert_with_scribe(False),
            ),
        ]

    def _scribe_make_host(self):
        return ScanScribeHost(self, self.scribe_app_name)

    def current_page_scribe_allowed(self):
        return self.current is not None and not getattr(self.current, "pair_id", "")

    def convert_with_scribe(self, current_page):
        if current_page and self.current is None:
            return
        if current_page and not self.current_page_scribe_allowed():
            # Every route (menu, palette, context menu, direct call) lands here.
            self.say("Current-page conversion unavailable. Sensitive card sides stay local.")
            return
        reason = unavailable_reason(self.scribe_app_name)
        if reason:
            self.say(reason)
            return
        if current_page:
            page = self.page_list.GetSelection() + 1
            # The shared queue can outlive our private temporary workspace.
            # Save the chosen image where the user can keep it before queueing.
            path = self.save(True)
            if path is None:
                return
            source = f"the original image of page {page} ({path.name})"
        else:
            paths = self._scribe_pick(multiple=False)
            if not paths:
                return
            path = Path(paths[0])
            source = f"the selected file {path.name}"
        answer = show_message_box(
            f"Continue to Pneuma Solutions Scribe for Documents with {source}? "
            "Choosing Send in the conversion dialog sends a copy to the online service "
            "using your Scribe account and may use account pages. "
            "Choose No to keep it on this computer.",
            "Online document conversion",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            self,
        )
        if answer != wx.YES:
            self.say("Scribe conversion cancelled. No document sent.")
            return
        try:
            controller = self._scribe()
            jobs = controller.convert_files([path])
            if jobs:
                self.scribe_jobs_started = True
                self.update()
                self.open_scribe_jobs()
        except Exception:
            self.say(
                "Could not complete the Scribe request. Check the account or connection. "
                "Your local page is available."
            )

    def open_scribe_jobs(self):
        if not self.scribe_jobs_started:
            return
        try:
            self._scribe().open_conversions()
        except Exception:
            self.say(
                "Conversion queued. To follow it, choose File, Export, "
                "Scribe conversions on this computer."
            )
