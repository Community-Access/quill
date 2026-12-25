"""What follows the playing track, for the plugin helper: gapless and crossfade.

While plugins are on, the helper is the audio engine, and it joins one track to
the next by itself -- with no gap, or mixed over the crossfade length, ahead of
the plugin chain (:mod:`quill.core.media.plugin_host.following`). It cannot
know what follows: that is Player's order, and everything that may stop at the
end of a track. So in a track's last seconds the helper's route asks
:meth:`PlayerPluginFollowingMixin._plugin_next_track`, which answers by the
same rules the end of a track is settled by
(:meth:`quill.ui.media.winamp_queue.WinampQueueMixin._after_track_finished`),
without changing anything:

* nothing follows when the sleep timer is set to the end of this track, when
  the stop marker is on it, with Stop After This Track, or at the end of the
  list with repeat off;
* Repeat This Track follows itself;
* a stream, or a file that is no longer there, is left to the plain way of
  starting a track, so what is said about it is unchanged.

When the helper is heard to reach the new track, the route calls
:meth:`_plugin_track_advanced`, and Player's own end-of-track steps run then:
the title, the Playlist, the play history, "Next: ...", and the place saved
for the file that ended. Nothing here speaks.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.media.plugin_host.router import NextTrack

__all__ = ["PlayerPluginFollowingMixin"]


class PlayerPluginFollowingMixin:
    """Mixed into :class:`quill.apps.player_plugins.PlayerPluginsMixin`."""

    _player: Any
    _playlist: list
    _playlist_index: int

    def _plugin_next_track(self) -> NextTrack | None:
        """The file that plays when this one ends by itself, or None; changes nothing."""
        from quill.core.media.playlist_availability import is_remote, payload_path
        from quill.core.radio.play_queue import NO_ROW, REPEAT_OFF, REPEAT_ONE

        tracks = list(getattr(self, "_playlist", []))
        current = self._playlist_index
        if getattr(self, "_sleep_eot", False):
            return None  # the sleep timer stops at this track's end
        if getattr(self, "_stop_marker_row", -1) == current:
            return None
        queue = self._play_queue()  # type: ignore[attr-defined]
        if queue.stop_after_current:
            return None
        if len(tracks) <= 1 and queue.repeat == REPEAT_OFF:
            return None  # one file: it just ends
        row = current if queue.repeat == REPEAT_ONE else queue.next_row(current)
        if row == NO_ROW or not 0 <= row < len(tracks):
            return None
        payload = tracks[row][1]
        if payload[0] not in ("load", "track"):
            return None  # a place inside this same file, not another file
        path = payload_path(payload)
        if not path or is_remote(path) or not Path(path).is_file():
            return None
        start = int(payload[1][1]) if payload[0] == "track" else 0
        return NextTrack(path, max(0, start), self._plugin_crossfade_ms())

    def _plugin_crossfade_ms(self) -> int:
        """Player's crossfade length when the two tracks may overlap now, else 0 (gapless)."""
        player = self._player
        if not self._crossfade_on():  # type: ignore[attr-defined]
            return 0
        if getattr(player, "_muted", False) or player.fading():
            return 0  # mute and a Shift+V fade own the level: no mix under them
        return int(self._crossfade_ms())  # type: ignore[attr-defined]

    def _plugin_track_advanced(self) -> None:
        """The helper is heard playing the next track: Player moves on to it now."""
        self._after_track_finished()  # type: ignore[attr-defined]
