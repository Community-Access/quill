"""A Scribe controller lives as long as its host's window (#4705 row 23).

A mixin of :class:`quill.ui.scribe_controller.ScribeController`, kept apart so
the controller stays within its size budget. When the host names its window
(``scribe_owner_window``), destroying that window releases the controller:
this app's queue runner stops (the runner lock passes to the next app), its
task pool is shut down, late runner events are dropped instead of reaching a
closed window, and the registry forgets it. An app-wide host (QUILL Lite) names
no window and lasts as long as the app.
"""

from __future__ import annotations

import atexit
from collections.abc import Callable
from typing import Any

import wx


class ScribeLifetimeMixin:
    """Follow the host's window; release everything when it is destroyed."""

    host: Any
    released: bool
    _chunk_listeners: dict[str, Callable[[str], None]]
    shutdown: Callable[[], None]
    _on_event: Callable[[str, Any], None]

    def follow_owner_window(self) -> None:
        """Release this controller when the host's own window is destroyed."""
        hook = getattr(self.host, "scribe_owner_window", None)
        window = hook() if callable(hook) else None
        if not isinstance(window, wx.Window):
            return

        from quill.ui.surface_lifetime import destroy_event_matches

        window_id = window.GetId()

        def destroyed(event: Any) -> None:
            # By ID, not identity: while the window is going wx hands back a
            # fresh wrapper, so ``GetEventObject() is window`` never held and
            # the controller outlived its window. Its children's destroy
            # events carry their own IDs.
            if destroy_event_matches(event, window, window_id):
                self.release()
            event.Skip()

        window.Bind(wx.EVT_WINDOW_DESTROY, destroyed)

    def release(self) -> None:
        """The host's window is gone: stop this app's runner and forget the host."""
        if self.released:
            return
        self.released = True
        self.shutdown()
        atexit.unregister(self.shutdown)
        self._chunk_listeners.clear()
        from quill.ui.scribe_controller import _INSTANCES

        if _INSTANCES.get(id(self.host)) is self:
            del _INSTANCES[id(self.host)]
        if getattr(self.host, "_scribe_controller", None) is self:
            self.host._scribe_controller = None

    def _deliver(self, kind: str, job: Any) -> None:
        """A runner event, on the UI thread; dropped once the host is gone."""
        if not self.released:
            self._on_event(kind, job)


__all__ = ["ScribeLifetimeMixin"]
