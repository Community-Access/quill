"""Checked chapter playback and completion dispatch for the Cast controller."""

from __future__ import annotations

from typing import TYPE_CHECKING

import wx

if TYPE_CHECKING:
    from quill.ui.podcasts.player_controller import PodcastPlayerState


class PodcastCheckedPlaybackMixin:
    """Use only the controller's own engine and suppress natural auto-advance."""

    def cancel_checked_chapters(self, *, announce=True) -> None:
        self._checked_end_guard = False
        if getattr(self, "_checked_plan", None) is None:
            return
        self._checked_plan = None
        timer = getattr(self, "_checked_timer", None)
        if timer is not None:
            timer.Stop()
        if announce:
            self._checked_announce("Checked chapter playback cancelled.")

    def start_checked_chapters(self, plan, announce, still_current=lambda: True) -> None:
        self.cancel_checked_chapters(announce=False)
        self._checked_plan = plan
        self._checked_announce = announce
        self._checked_current = still_current
        action = plan.begin(self.position_ms())
        if action[0] != "stop" and not self.is_playing():
            self.toggle_play_pause()
        self._checked_action(action)
        if self._checked_plan is not None:
            if getattr(self, "_checked_timer", None) is None:
                self._checked_timer = wx.Timer(self._checked_parent)
                self._checked_parent.Bind(wx.EVT_TIMER, self._checked_tick, self._checked_timer)
                from quill.ui.surface_lifetime import stop_timer_on_destroy

                stop_timer_on_destroy(self._checked_parent, self._checked_timer)
            self._checked_timer.Start(100)

    def _checked_tick(self, _event) -> None:
        plan = getattr(self, "_checked_plan", None)
        if plan is not None:
            if not self._checked_current():
                self.cancel_checked_chapters()
                return
            if self.is_playing():
                self._checked_action(plan.tick(self.position_ms()))
            else:
                plan.paused()

    def _checked_action(self, action) -> None:
        kind, target = action
        if kind == "seek" and self._engine is not None:
            self._outro_last_ms = None
            try:
                self._engine.seek(target)
            except (OSError, RuntimeError):
                self._checked_action(("failed", None))
        elif kind in ("stop", "failed"):
            self.cancel_checked_chapters(announce=False)
            self._checked_end_guard = True
            if self.is_playing():
                self.toggle_play_pause()
            self._checked_announce(
                "Checked chapters finished."
                if kind == "stop"
                else "Checked chapter playback stopped because seeking did not complete."
            )

    def finish_now(self) -> bool:
        """Finish the playing episode here, as if it had reached its end.

        For Next Chapter on the last chapter: the listener is done with it.
        Does nothing, and returns False, unless it is playing.
        """
        if not self.is_playing() or not self._state.episode_guid:
            return False
        self.cancel_checked_chapters(announce=False)
        self._outro_fired = True  # the outro skip must not finish it again
        if self._engine is not None:
            self._engine.close()
        self._enhance_relay.stop()
        self._on_finished()
        return True

    def _on_finished(self) -> None:
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        if getattr(self, "_checked_end_guard", False):
            return
        if getattr(self, "_checked_plan", None) is not None:
            self.cancel_checked_chapters(announce=False)
            self._state.show_id = None
            self._state.episode_guid = None
            self._state.title = ""
            self._set_state(PodcastPlayerState.STOPPED)
            self._checked_announce("Checked chapters finished.")
            return  # never auto-advance or mark the whole episode played
        show_id, episode_guid = self._state.show_id, self._state.episode_guid
        self._state.show_id = None
        self._state.episode_guid = None
        self._state.title = ""
        self._set_state(PodcastPlayerState.STOPPED)
        if show_id and episode_guid and self._on_episode_finished is not None:
            self._on_episode_finished(show_id, episode_guid)

    def _set_state(self, state: PodcastPlayerState, *, message: str = "") -> None:
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        if state not in (PodcastPlayerState.PLAYING, PodcastPlayerState.PAUSED):
            self.cancel_checked_chapters()
        if state in (PodcastPlayerState.STOPPED, PodcastPlayerState.ERROR):
            self._duration.clear()
        self._state.state = state
        self._state.message = message
        if self._on_state_changed is not None:
            self._on_state_changed(self._state)
