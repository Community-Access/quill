"""Accepted transport actions, including intent changes while an episode loads."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class PodcastTransportMixin:
    #: Shift+N, the family's Night mode key (quill/ui/media/family_sound.py):
    #: Sound Enhancements' own Night mode, live for this listening session.
    _night_mode_enabled: bool = False
    #: Alt+Shift+0: every Sound Enhancement set aside to compare, kept.
    _effects_off: bool = False

    def toggle_night_mode(self) -> bool:
        """Night mode on or off, heard from the place you are at."""
        self._night_mode_enabled = not self._night_mode_enabled
        self._reload_sound()
        return self._night_mode_enabled

    def toggle_effects_off(self) -> bool:
        """True when every enhancement is now set aside; the settings stay."""
        self._effects_off = not self._effects_off
        self._reload_sound()
        return self._effects_off

    def _reload_sound(self) -> None:
        """The relay cannot change a running chain, so restart it where we are."""
        self.set_enhancement(
            bass_db=self._eq_bass_db,
            mid_db=self._eq_mid_db,
            treble_db=self._eq_treble_db,
            compressor_enabled=self._compressor_enabled,
            smart_speed_enabled=self._smart_speed_enabled,
            channel_mode=self._channel_mode,
        )

    def toggle_play_pause(self) -> None:
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        if getattr(self, "_closed", False):
            return
        state = self._state.state
        if state is PodcastPlayerState.LOADING:
            self._pending_play_after_load = not self._pending_play_after_load
            self._set_state(
                PodcastPlayerState.LOADING,
                message=(
                    "Playback will start after loading."
                    if self._pending_play_after_load
                    else "Playback will remain paused after loading."
                ),
            )
            return
        if state not in (PodcastPlayerState.PLAYING, PodcastPlayerState.PAUSED):
            return
        if self._engine is None:
            self._set_state(
                PodcastPlayerState.ERROR, message="The playback engine is no longer available."
            )
            return
        try:
            if state is PodcastPlayerState.PLAYING:
                self._engine.pause()
            else:
                self._checked_end_guard = False
                self._engine.play()
        except (OSError, RuntimeError):
            logger.exception("The podcast audio engine rejected a transport action")
            self._set_state(
                PodcastPlayerState.ERROR,
                message="The audio engine could not pause or resume playback.",
            )
            return
        if self._state.state is not state:
            return
        self._set_state(
            PodcastPlayerState.PAUSED
            if state is PodcastPlayerState.PLAYING
            else PodcastPlayerState.PLAYING
        )
        if state is PodcastPlayerState.PLAYING:
            self._checkpoint_current()

    def forget_current_episode(self) -> None:
        """Stop answering for the loaded episode without saving a place for it.

        For Mark as Played and Next: the episode is already finished, so the
        checkpoint that the next start or a stop would write must not put a
        position back on it (earshot.md F1). Playback itself is untouched.
        """
        self._state.show_id = None
        self._state.episode_guid = None

    def _on_loaded(self, _length_ms: int) -> None:
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        if (
            getattr(self, "_closed", False)
            or self._engine is None
            or self._state.state is not PodcastPlayerState.LOADING
        ):
            return
        source = self._enhanced_source
        try:
            if self._is_enhanced():
                self._engine.play() if self._pending_play_after_load else self._engine.pause()
            elif self._resume_ms:
                self._engine.seek(self._resume_ms, resume=self._pending_play_after_load)
            elif self._pending_play_after_load:
                self._engine.play()
            else:
                self._engine.pause()
            self._engine.set_rate(self._pending_rate)
        except (OSError, RuntimeError):
            logger.exception("The podcast audio engine rejected playback after loading")
            self._set_state(
                PodcastPlayerState.ERROR,
                message="The audio engine could not start playback.",
            )
            return
        if self._state.state is not PodcastPlayerState.LOADING or source != self._enhanced_source:
            return
        self._resume_ms = 0
        self._set_state(
            PodcastPlayerState.PLAYING
            if self._pending_play_after_load
            else PodcastPlayerState.PAUSED
        )
