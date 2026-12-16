"""The Up Next list in QUILL Player's main window (player.md 10.3).

The second list, straight after the Playlist in the Tab order and always
present, so the Tab order never changes under the listener. It is the
Playlist's own view (:class:`~quill.ui.media.playlist_view.PlaylistView`) with
two differences a listener hears:

* its name says how many items it holds -- "Up Next, 3 items" -- and is
  renamed on every change, so arriving on it answers "how much is queued?"
  before a key is pressed;
* empty, it holds one row that says what to do: "Nothing queued. Press Q on a
  playlist item, or Shift+Q to play it next." That row is not an item:
  :meth:`selected_rows` never reports it, so Delete on it does nothing.

Files dropped on it from Explorer are queued at the end (10.4); the drop is
handed to the Player through *on_drop_files*, which says what it did.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import wx

from quill.core.media.up_next import EMPTY_ROW
from quill.ui.media.playlist_view import PlaylistView

__all__ = ["UpNextView"]

_HELP = (
    "Up Next: what plays after the current item, before the Playlist carries "
    "on, top to bottom. Its name says how many it holds. Q on a Playlist item "
    "queues it here and Shift+Q puts it at the top; files dropped here from "
    "Explorer are queued too. Here, Q takes an item off and Shift+Q moves it "
    "to the top, and Ctrl+Shift+Left moves it to the Playlist. Enter plays "
    "the highlighted item now. Alt+Up and "
    "Alt+Down move it, Alt+Home and Alt+End to the top or bottom, M to a place "
    "you type and Shift+M picks it up to move by ear. Delete takes it off Up "
    "Next (the Playlist keeps it), and Ctrl+Z puts back any change. Escape "
    "goes back to the Deck."
)


class _FileDrop(wx.FileDropTarget):
    def __init__(self, on_drop: Callable[[list[str]], None]) -> None:
        super().__init__()
        self._on_drop = on_drop

    def OnDropFiles(self, _x: int, _y: int, filenames: Sequence[str]) -> bool:  # noqa: N802 - wx API
        self._on_drop(list(filenames))
        return True


class UpNextView(PlaylistView):
    """Up Next: the queue, named with its count, with one row that says so when empty."""

    def __init__(
        self, parent: wx.Window, *, on_drop_files: Callable[[list[str]], None] | None = None
    ) -> None:
        super().__init__(parent, name="Up Next")
        self._empty = True
        self.SetHelpText(_HELP)
        if on_drop_files is not None:
            self.SetDropTarget(_FileDrop(on_drop_files))

    @property
    def is_empty(self) -> bool:
        return self._empty

    def show_queue(self, name: str, rows: Sequence[tuple[str, str, str]]) -> None:
        """Show the queue's rows, or the one row that says it is empty, and its name."""
        self.rename(name)
        self._empty = not rows
        if self._empty:
            # The sentence is the first column's, which is the row's own name to
            # Narrator and to JAWS reading the first column; focused, not selected.
            if self.GetItemCount() != 1 or self.GetItemText(0) != EMPTY_ROW:
                self.DeleteAllItems()
                self.InsertItem(0, EMPTY_ROW)
                self.Focus(0)
            return
        if self.GetItemCount() and self.GetItemText(0) == EMPTY_ROW:
            self.DeleteAllItems()
        self.show_rows(rows)

    def selected_rows(self) -> list[int]:
        return [] if self._empty else super().selected_rows()
