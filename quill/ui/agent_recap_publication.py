"""Exact native owner/model/epoch lease for explicit local recap publication."""

from __future__ import annotations

from typing import Any

from quill.core.ai.agent_recap_export import RecapHandoff
from quill.core.ai.conversation_model import ConversationModel
from quill.core.announce.presentation_transition import ReplayLease
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_views_host import LIVE_AGENT_VIEWS, agent_window_is_live
from quill.ui.conversation_read_privacy import ReadReviewScope
from quill.ui.surface_lifetime import window_is_going


class RecapPublication:
    """A review is invalidated permanently by either privacy transition or model event."""

    def __init__(self, view: Any, hooks: Any) -> None:
        self.view = view
        self.hooks = hooks
        self.window = view.window
        self.model = view.model
        if not isinstance(self.model, ConversationModel):
            raise ValueError("The recap has no verified conversation model.")
        self.session = self.model.session
        self.dispatch = view._dispatch
        self.voice = view._voice
        self.owner = hooks.owner
        self.settings = hooks.settings
        self.service = hooks.announcements
        if not isinstance(self.service, AnnouncementService):
            raise ValueError("The recap has no verified owner announcement service.")
        self.handoff = RecapHandoff()
        self._scope = ReadReviewScope(self.window)
        self._lease = ReplayLease(self.service, self.service.presentation_epoch, self.invalidate)
        self._detach_model = self.model.subscribe(lambda _event: self.invalidate())
        try:
            self._scope.bind(self.invalidate)
        except BaseException:
            self.close()
            raise

    def invalidate(self) -> None:
        # Never let a locked staging file prevent a presentation transition.
        # The exclusive destination was not created by a canceled stage.
        try:
            self.handoff.cancel()
        except OSError:
            pass

    def current(self) -> bool:
        if self.handoff.cancelled.is_set():
            return False
        try:
            valid = bool(
                self.owner is not None
                and self.voice is not None
                and not self.voice.closed
                and self.view._voice is self.voice
                and self.voice.hooks is self.hooks
                and self.view.window is self.window
                and agent_window_is_live(self.window, self.view)
                and not window_is_going(self.window)
                and not self.view._closed
                and self.view.model is self.model
                and self.view._dispatch is self.dispatch
                and self.model.session is self.session
                and LIVE_AGENT_VIEWS.get(self.session.id) is self.view
                and self.hooks.owner is self.owner
                and self.hooks.settings is self.settings
                and getattr(self.owner, "settings", None) is self.settings
                and self.hooks.announcements is self.service
                and self._lease.valid
                and not self.service.presentation_active
                and not self._scope.protected
                and self._scope.valid
                and not presenting(self.owner)
                and not presenting(self.window)
            )
        except (AttributeError, RuntimeError, TypeError):
            valid = False
        if not valid:
            self.invalidate()
        return valid

    def close(self) -> None:
        self.invalidate()
        self._detach_model()
        self._lease.close()
        self._scope.close()
