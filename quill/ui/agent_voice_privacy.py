"""Owner-scoped native voice output lease; no automatic Presentation toggle."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.announce.message import Announcement
from quill.core.announce.presentation_transition import ReplayLease
from quill.core.announce.service import AnnouncementService
from quill.ui.agent_presenting_output import presenting

VOICE_HELD = "Agent voice reply withheld. Reopen the conversation to use local voice."


class VoicePresentationLease:
    """A transition permanently invalidates this binding's native output.

    The actual owner service advances both on entry and exit. A separately
    installed window/owner policy also refuses output. No already playing
    audio is assumed drained merely because Stop has been requested.
    """

    def __init__(
        self,
        service: AnnouncementService,
        *,
        window: Any,
        owner: Any,
        current: Callable[[], bool],
        stop: Callable[[], None],
    ) -> None:
        self._service = service
        self._window = window
        self._owner = owner
        self._current = current
        self._stop = stop
        self._held = False
        self._notified = False
        self._lease = ReplayLease(service, service.presentation_epoch, self._invalidate)
        if service.presentation_active or presenting(window) or presenting(owner):
            self._invalidate()

    def _invalidate(self) -> None:
        if not self._held:
            self._held = True
            self._stop()

    def _owner_current(self) -> bool:
        try:
            return self._current()
        except (AttributeError, RuntimeError):
            return False

    def hold_reply(self) -> bool:
        """True means no raw local audio or ordinary fallback may run."""
        current = self._owner_current()
        if (
            not current
            or not self._lease.valid
            or self._service.presentation_active
            or presenting(self._window)
            or presenting(self._owner)
        ):
            self._invalidate()
        if not self._held:
            return False
        # Never disclose into a different owner's service or replay a raw
        # string after a transition. This constant can be delivered once.
        if current and not self._notified:
            self._notified = True
            self._service.announce(Announcement(text=VOICE_HELD))
        return True

    def close(self) -> None:
        self._lease.close()
        self._held = True
        self._notified = True
