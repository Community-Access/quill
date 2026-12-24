"""The play order behind Winamp's R, S and Ctrl+V in QUILL Player, and what
plays when a track ends.

Split from :mod:`quill.ui.media.winamp_mixin` (which mixes it in) when the
Player's 2.0 Deck work took that module to its size cap. The order itself is
the shared :class:`~quill.core.radio.play_queue.PlayQueue`; this is the
Player's use of it over its Playlist. Every sentence goes through the host's
``_say`` (what is spoken, kind by kind) or ``_announce``.
"""

from __future__ import annotations

from typing import Any

__all__ = ["MediaWinampQueueMixin"]


class MediaWinampQueueMixin:
    """Shuffle, repeat, stop after this track, and the track that follows."""

    _announce: Any
    _player: Any
    _playlist: list
    _playlist_index: int

    # -- the play order (R repeat, S shuffle, Ctrl+V), over the Playlist ----

    #: The shared play order, built on first use (:meth:`_play_queue`).
    _queue: Any = None

    def _order_prefs(self) -> tuple[bool, str]:
        """(shuffle, repeat) to start with; the Player reads them from its prefs."""
        return False, "off"

    def _save_order_prefs(self) -> None:
        """Remember shuffle and repeat; the Player writes them to its prefs."""

    def _play_queue(self) -> Any:
        from quill.core.radio.play_queue import PlayQueue

        if self._queue is None:
            shuffle, repeat = self._order_prefs()
            self._queue = PlayQueue(shuffle=shuffle, repeat=repeat)
        rows = range(len(self._playlist))
        if sorted(self._queue.order) != list(rows):
            self._queue.follow(rows)
        return self._queue

    def _winamp_toggle_shuffle(self) -> None:
        """S: shuffle on or off, as in Winamp. Shuffle is a permutation, so Z goes back."""
        queue = self._play_queue()
        on = queue.toggle_shuffle(range(len(self._playlist)))
        self._save_order_prefs()
        self._winamp_host_call("_sync_order_menu")
        self._announce("Shuffle on" if on else "Shuffle off")

    def _winamp_cycle_repeat(self) -> None:
        """R: repeat off, all, then this track, as in Winamp."""
        words = {"off": "Repeat off", "all": "Repeat all", "one": "Repeat this track"}
        mode = self._play_queue().cycle_repeat()
        self._save_order_prefs()
        self._winamp_host_call("_sync_order_menu")
        self._announce(words.get(mode, "Repeat off"))

    def _winamp_toggle_stop_after_current(self) -> None:
        """Ctrl+V: a one-shot that stops when this track ends, then clears itself."""
        on = self._play_queue().toggle_stop_after_current()
        self._winamp_host_call("_sync_order_menu")
        self._announce("Stop after this track" if on else "Stop after this track off")

    def _after_track_finished(self) -> None:
        """A track ended on its own: what plays next, by the shared order rules.

        Before the order is asked, the Player's sleep timer (End of this track)
        and its stop marker may take over; after a stop of any kind, F12 (or
        X) continues with the track that would have come next.
        """
        from quill.core.media.readouts import with_track_of
        from quill.core.radio.play_queue import NO_ROW

        tracks = list(self._playlist)
        finished = self._playlist_index
        for hook in ("_sleep_at_track_end", "_stop_at_marker"):
            stop = getattr(self, hook, None)
            if callable(stop) and (stop() if hook == "_sleep_at_track_end" else stop(finished)):
                return
        queue = self._play_queue()
        stopping = queue.stop_after_current
        if len(tracks) <= 1 and not stopping and queue.repeat == "off":
            return  # one file: the panel has already said it ended
        row = queue.row_after_finishing(finished)
        if stopping:
            self._winamp_host_call("_sync_order_menu")  # the one-shot cleared itself
        if row == NO_ROW:
            if stopping:
                following = queue.next_row(finished) if len(tracks) > 1 else NO_ROW
                self._continue_row = -1 if following == NO_ROW else int(following)
                more = " F12 continues." if self._continue_row >= 0 else ""
                self._announce(f"Stopped after this track.{more}")
            elif len(tracks) > 1:
                self._announce("End of playlist." if not self._is_whole_book() else "End of book.")
            return
        again = row == finished
        self._playlist_index = row
        title, payload = tracks[row]
        # Repeat on one track goes round silently; "Next" would be untrue.
        if self._play_payload(payload, title, autoplay=True) and not again:
            self._say("track", f"Next: {with_track_of(title, row, len(tracks))}.")  # type: ignore[attr-defined]
        refresh = getattr(self, "_refresh_playlist", None)
        if callable(refresh):
            refresh()

    #: The row F12 (or X) plays after a stop, or -1 (quill.apps.player_listening).
    _continue_row: int = -1

    def _is_whole_book(self) -> bool:
        return bool(getattr(self, "_whole_book", False))
