"""Revise this copy with AI: one reviewed edit of the selected ordinary Scan page.

The page list's own action, not an AI menu. It reuses Studio's settings and key
source, the shared adapter (:mod:`quill.core.ai.reviewed_picture_revision`) and
its review dialog, so the request, consent and candidate handling stay one path.
The original page, its OCR, editor text and descriptions are never changed.
"""

import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import wx

from quill.core.ai.model_manager import load_ai_enabled
from quill.core.ai.reviewed_picture_revision import revision_route
from quill.io.picture_clean_copy import prepare_share_picture
from quill.io.scanning.working_page import working_image
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

SENSITIVE = "Revision unavailable. Sensitive card sides stay local."
NO_ROUTE = (
    "Revision unavailable. It needs your own OpenAI key: open AI, Choose Your AI "
    "(Ctrl+4), choose My own key with OpenAI, and save a billing-enabled API key. "
    "Charges are separate from a chat subscription."
)
#: The family's one AI switch is QUILL's (``load_ai_enabled``); Scan has no menu
#: row that turns it on, so the sentence names where it is, not a Scan command.
AI_OFF = (
    "Revision unavailable. AI is turned off in QUILL, and Scan follows that switch. "
    "Nothing is sent."
)


def page_is_sensitive(page) -> bool:
    """A page from the two-sided sensitive workflow, or one marked sensitive."""
    return bool(getattr(page, "pair_id", "") or getattr(page, "sensitive", False))


def prepare_page_picture(page_image, turns):
    """The sanitized, opaque, metadata-free PNG of the visible working page."""
    with working_image(page_image, turns) as source:
        return prepare_share_picture(source, "PNG")


def own_key_route(frame):
    """Scan's own key: (ready, provider), from Scan's own AI settings.

    Read through the window's AI service, which holds Scan's settings
    (scan-ai.json), the ones Choose Your AI in Scan saves -- never the QUILL
    editor's. Gemini chosen and signed in to in Scan once read as the editor's
    OpenAI default with no key, and Make the picture said no key was saved
    (2026-12-08). Usable when My own key is chosen, or Auto is and the key is
    saved: the one rule Studio and QUILLPress use (wordpress_picture_ai).
    """
    from quill.ui.wordpress_picture_ai import own_key_provider

    provider = own_key_provider(frame)  # the one rule Studio and QUILLPress use too
    return bool(provider), provider


class ScanRevisionHost:
    """The narrow host the shared review dialog needs, backed by the Scan window."""

    def __init__(self, frame):
        self._frame = frame
        self._manager = None

    @property
    def _safe_mode(self):
        return os.environ.get("QUILL_SAFE_MODE") == "1"

    @property
    def _task_manager(self):
        if self._manager is None:
            from quill.stability.task_manager import TaskManager

            self._manager = TaskManager(max_workers=1)
        return self._manager

    def _ai_service(self):
        active, provider = own_key_route(self._frame)
        return SimpleNamespace(own_key_active=active, own_key_provider=provider)

    def _announce(self, message):
        self._frame.say(message)

    def _show_message_box(self, message, caption, style=wx.OK):
        parent = wx.GetActiveWindow() or self._frame
        return show_message_box(message, caption, style, parent)

    _show_modal_dialog = staticmethod(show_modal_dialog)

    def _confirm_ai_send(self, message, caption):
        from quill.apps.scan_send_ask import confirm_ai_send

        return confirm_ai_send(self._frame, message, caption)

    def shutdown(self):
        if self._manager is not None:
            self._manager.shutdown(wait=False, cancel_pending=True)


class ScanReviseMixin:
    def revise_commands(self):
        return [("revise", "Re&vise this copy with AI...", self.revise_page)]

    def revise_states(self):
        page = self.current
        return {"revise": page is not None and not page_is_sensitive(page) and not self.busy}

    def revision_unavailable(self):
        """Why the selected page cannot be revised now, or "" when it can."""
        page = self.current
        if page is None:
            return "Select a page first."
        if page_is_sensitive(page):
            return SENSITIVE
        if os.environ.get("QUILL_SAFE_MODE") == "1":
            return "Revision unavailable in Safe Mode. Nothing is sent."
        if not load_ai_enabled():
            return AI_OFF
        active, provider = own_key_route(self)
        route = revision_route(provider if active else "", safe_mode=False, ai_enabled=True)
        return "" if route is not None else NO_ROUTE

    def revise_page(self):
        # Every route (menu, palette, context menu, direct call) lands here.
        reason = self.revision_unavailable()
        if reason:
            self.say(reason)
            return
        page = self.current
        source, turns = page.working_source, page.turns
        number = self.page_list.GetSelection() + 1
        self.busy = True
        self.say("Preparing the selected page picture locally.")

        def prepared(result):
            changed = page.working_source != source or page.turns != turns
            if result.exception() or self.current is not page or changed:
                self.finish(
                    "Could not prepare the page picture."
                    if result.exception()
                    else "Page changed. Choose the page again."
                )
                return
            self.finish(f"Page {number} picture ready.")
            # The page, as a clean copy, is version 1 of the Picture Maker: it is
            # checked ("what is in this picture?"), changed and checked again as
            # often as wanted, and the version kept is added as a new page. The
            # copy is staged in Scan's own temporary storage, gone when Scan
            # closes: opening and cancelling leaves no file in the person's
            # Pictures folder (versions made from it are still saved there).
            folder = Path(self.storage.name) / f"revise-{uuid4().hex}"
            try:
                folder.mkdir(parents=True, exist_ok=True)
                start = folder / f"Page {number}.png"
                start.write_bytes(result.result().encoded)
            except OSError as error:
                self.say(f"Could not prepare the page picture: {error}")
                return
            pages = len(self.pages)
            self.open_picture_maker(start=start)
            # Add as a page has its own sentence (and is still adding while
            # Scan is busy); only a visit that added nothing says so.
            if len(self.pages) == pages and not self.busy:
                self.say(f"Page {number} unchanged.")

        self.worker(lambda: prepare_page_picture(source, turns), prepared)
