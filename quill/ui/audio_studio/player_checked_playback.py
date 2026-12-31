"""Session-local chapter plans and the PlayerPanel engine completion/tick path."""

from __future__ import annotations

import wx

from quill.core.i18n import _


class PlayerCheckedPlaybackMixin:
    """Handle checked playback and dispatch the original engine callbacks."""

    def cancel_checked_chapters(self, *, announce=True) -> None:
        self._checked_end_guard = False
        if getattr(self, "_checked_plan", None) is not None:
            self._checked_plan = None
            timer = getattr(self, "_checked_timer", None)
            if timer is not None:
                timer.Stop()
            if announce:
                self._announce("Checked chapter playback cancelled.")

    def start_checked_chapters(self, plan) -> None:
        self.cancel_checked_chapters(announce=False)
        self._checked_plan = plan
        action = plan.begin(self.playhead_ms())
        if action[0] != "stop":
            self.play()
        self._checked_action(action)
        if self._checked_plan is not None:
            if getattr(self, "_checked_timer", None) is None:
                self._checked_timer = wx.Timer(self)
                self.Bind(wx.EVT_TIMER, self._checked_tick, self._checked_timer)
                from quill.ui.surface_lifetime import stop_timer_on_destroy

                stop_timer_on_destroy(self, self._checked_timer)
            self._checked_timer.Start(100)

    def _checked_tick(self, _event) -> None:
        plan = getattr(self, "_checked_plan", None)
        if plan is not None:
            if self.is_playing():
                self._checked_action(plan.tick(self.playhead_ms()))
            else:
                plan.paused()

    def _checked_action(self, action) -> None:
        kind, target = action
        if kind == "seek" and self._engine is not None:
            try:
                self._engine.seek(target)
            except (OSError, RuntimeError):
                self._checked_action(("failed", None))
        elif kind in ("stop", "failed"):
            self.cancel_checked_chapters(announce=False)
            self._checked_end_guard = True
            self.pause()
            self._announce(
                "Checked chapters finished."
                if kind == "stop"
                else "Checked chapter playback stopped because seeking did not complete."
            )

    def _on_engine_finished(self) -> None:
        if getattr(self, "_checked_end_guard", False):
            self._sync_play_label()
            return
        if getattr(self, "_checked_plan", None) is not None:
            self.cancel_checked_chapters(announce=False)
            self._sync_play_label()
            self._announce("Checked chapters finished.")
            return
        self._sync_play_label()
        self._announce(_("End of book") if self._chapters else _("End of file"))
        if self._on_finished_cb is not None:
            self._on_finished_cb()

    def _on_engine_error(self, message: str) -> None:
        self.cancel_checked_chapters()
        self._status.SetLabel(message)
        self._announce(message)

    def _on_tick(self) -> None:
        if not self._loaded:
            return
        pos = self.playhead_ms()
        # Don't fight the user mid-drag; only follow during playback -- and not
        # while the slider has focus, where every move is a value change the
        # screen reader speaks, twice a second (owner report, 2026-12-23).
        if self._engine is not None and self._engine.is_playing():
            if not self._position.HasFocus():
                self._position.SetValue(min(pos, self._position.GetMax()))
            self._announce_chapter(self._chapter_at(pos))
        self._update_status()
        self._sync_play_label()
        if self._on_tick_cb is not None:
            self._on_tick_cb()
