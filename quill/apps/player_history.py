"""QUILL Player's Play History (Play > Play History..., Ctrl+H, Winamp's key).

Every item that starts playing goes on top of a short list (the last 50, an
item played again moving back up rather than appearing twice), kept in the
Player's prefs file (:mod:`quill.core.media.play_history`). The window is a
plain list: Enter reopens the item, where its place was kept as always, and
the two buttons remove one row or clear the lot. A file that has since moved
or been deleted is said, not silently skipped.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from quill.core.media import play_history

__all__ = ["PlayerHistoryMixin"]


class PlayerHistoryMixin:
    """Remember what played, and reopen it."""

    _announce: Any
    frame: Any

    def _history_rows(self) -> list[play_history.Played]:
        from quill.apps.player_transport import deck_pref

        return play_history.loads(deck_pref(play_history.HISTORY_KEY))

    def _save_history(self, rows: list[play_history.Played]) -> None:
        from quill.apps.player_transport import save_deck_pref

        save_deck_pref(play_history.HISTORY_KEY, play_history.dumps(rows))

    def _remember_played(self, title: str, location: str) -> None:
        """Called as an item starts: put it on top of the history."""
        if not location:
            return
        when = datetime.now().isoformat(timespec="minutes")
        try:
            self._save_history(play_history.record(self._history_rows(), title, location, when))
        except Exception:  # noqa: BLE001 - a history that cannot be written is no reason to stop
            return

    def _on_play_history(self, _event: Any = None) -> None:
        """Ctrl+H: the list; Enter reopens, Delete removes, Clear empties it."""
        import wx

        from quill.ui.media.play_history_dialog import PlayHistoryDialog

        rows = self._history_rows()
        if not rows:
            self._announce("The play history is empty. Items appear here as they play.")
            return
        dialog = PlayHistoryDialog(self.frame, [row.row() for row in rows], announce=self._announce)
        try:
            answer = self._show_modal_dialog(dialog, "Play History")  # type: ignore[attr-defined]
            removed = dialog.removed_rows()
            chosen = dialog.chosen_row()
        finally:
            dialog.Destroy()
        if removed:
            kept = [row for index, row in enumerate(rows) if index not in removed]
            self._save_history(kept)
        if answer != wx.ID_OK or chosen < 0 or chosen in removed:
            return
        self._reopen(rows[chosen])

    def _reopen(self, played: play_history.Played) -> None:
        location = played.location
        if "://" in location:
            if self._open_address(location):  # type: ignore[attr-defined]
                self._replace_playlist(  # type: ignore[attr-defined]
                    [(played.title, ("load", location))], whole_book=False
                )
            return
        path = Path(location)
        if not path.exists():
            self._announce(f"{played.title} is no longer at {path.parent}.")
            return
        self._load_book(path)  # type: ignore[attr-defined]
