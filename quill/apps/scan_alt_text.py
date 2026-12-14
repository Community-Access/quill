"""Write, review and copy alternative text for the selected Scan page image (#4032).

Manual text needs no account. It stays with the page and its saved session, and
is never published or replaced without the reader copying reviewed words in.
Optional suggestions reuse the family's reviewed-picture dialog: one approved
request on the reader's ChatGPT plan or own key, for all four lengths at once.
"""

import os

import wx

from quill.io.scanning.alt_text import (
    is_sensitive,
    keep_drafts,
    needs_review,
    page_drafts,
    page_picture,
)
from quill.ui.dialog_contract import show_message_box, show_modal_dialog
from quill.ui.hosted_ai_service_access import HostedAiServiceMixin

STALE = "This text was written for a different version of the page image. Review it before use."
SENSITIVE = "Suggestions are off for this sensitive card side. Text stays on this computer."


class ScanAltHost(HostedAiServiceMixin):
    """What the shared reviewed-picture dialog asks of its host, for one Scan page."""

    _show_modal_dialog = staticmethod(show_modal_dialog)
    _reviewed_picture_no_route = (
        "Sign in to My ChatGPT plan and select a picture-capable model, or choose "
        "a picture-capable model under My own key. Manual alternative text still "
        "works offline. Nothing was sent."
    )

    def __init__(self, frame, sensitive):
        self.frame = frame
        self.sensitive = sensitive
        self._safe_mode = os.environ.get("QUILL_SAFE_MODE") == "1"
        self._task_manager = self

    def _ai_host(self):
        from quill.ui.hosted_ai_app_adapter import AppAiHost

        host = getattr(self.frame, "_scan_ai_host", None)
        if host is None:
            host = AppAiHost(self.frame, app="scan", agent_name="QUILL Scan")
            self.frame._scan_ai_host = host
        return host

    def _announce(self, message):
        self.frame.say(message)

    def _show_message_box(self, message, title, style):
        return show_message_box(message, title, style, self.frame)

    def _confirm_ai_send(self, message, title):
        from quill.apps.scan_send_ask import confirm_ai_send

        return confirm_ai_send(self.frame, message, title)

    def _ai_switched_on(self):
        # Checked again just before anything is sent: sensitive sides never leave.
        return not (self._safe_mode or getattr(self.frame, "_safe_mode", False) or self.sensitive)

    def _reviewed_plan_route(self):
        from quill.apps.scan_plan_pictures import plan_picture_route

        return plan_picture_route(self._ai_service()) if self._ai_switched_on() else None

    def submit(self, _name, work, *, on_success, on_failure):
        def done(result):
            error = result.exception()
            if error is None:
                on_success(None, result.result())
            else:
                on_failure(None, error)

        self.frame.worker(work, done)


class ScanAltText:
    def alt_text_commands(self):
        return [("alt_text", "&Alternative text for page image...", self.review_alt_text)]

    def alt_text_states(self):
        return {"alt_text": self.current is not None and not self.busy}

    def review_alt_text(self, describe=False):
        page = self.current
        if page is None or self.busy:
            return
        source, turns = page.working_source, page.turns
        number = next(i for i, p in enumerate(self.pages, 1) if p is page)
        self.busy = True
        self.say(f"Preparing page {number} image for alternative text.")

        def ready(result):
            self.busy = False
            changed = page.working_source != source or page.turns != turns
            if result.exception() or self.current is not page or changed:
                self.say(
                    "Could not prepare the page image."
                    if result.exception()
                    else "Page changed. Choose alternative text again."
                )
                return
            self.edit_alt_text(page, number, *result.result(), describe=describe)

        self.worker(lambda: page_picture(source, turns), ready)

    def edit_alt_text(self, page, number, picture, size, describe=False):
        from quill.ui.reviewed_picture_alt import PictureAltDialog

        sensitive = is_sensitive(page)
        drafts = page_drafts(page)
        notes = " ".join(
            note
            for note, shown in (
                (STALE, needs_review(page, picture.version)),
                (SENSITIVE, sensitive),
            )
            if shown
        )
        label = f"page {number} working image, {size[0]} by {size[1]} pixels"
        with PictureAltDialog(self, ScanAltHost(self, sensitive), label, picture, drafts) as dialog:
            try:
                if sensitive:
                    dialog.allow_suggest(False)  # never sent, whatever the purpose
                if describe:
                    # Describe this page: the type's wording and the read text
                    # steer the suggestion; the person can still change it.
                    dialog.context.SetValue(self.describing_context(page))
                if notes:
                    dialog.GetSizer().Insert(0, wx.StaticText(dialog, label=notes), 0, wx.ALL, 4)
                    dialog.Fit()
                    self._announce(notes)
                show_modal_dialog(dialog, "Describe this page" if describe else "Alternative text")
            finally:
                dialog.stop()
        kept = keep_drafts(page, drafts, picture.version)
        if describe and self.keep_description(page, number, drafts):
            return
        if kept:
            self.unsaved = True
            self.say(f"Page {number} alternative text kept with the page.")
        elif describe:
            self.say("Description unchanged.")
        else:
            self.say("Alternative text unchanged.")
