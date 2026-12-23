"""The Playlist list in QUILL Player's main window (player.md 3.1 and 4.3).

A report-view ``wx.ListCtrl`` with four columns -- number, title, length and
status -- straight after the Deck in the Tab order. Up and Down move through
it, as in Winamp's playlist editor; what each key *does* to the list is decided
by :mod:`quill.core.media.player_playlist` and wired in
:mod:`quill.apps.player_playlist`. This is only the view: it shows the rows it
is given and reports which are selected.

A row is rewritten in place rather than the list rebuilt, so focus and the
screen reader's place survive a refresh; only a change of length rebuilds.

Up Next (player.md 10.3) will be a second list after this one; nothing here is
specific to being the only list.
"""

from __future__ import annotations

from collections.abc import Sequence

import wx

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip
from quill.ui.spoken_name import set_spoken_name

__all__ = ["PlaylistView"]

#: (heading, width in DIPs).
_COLUMNS = (("#", 44), ("Title", 300), ("Length", 90), ("Status", 120))


class PlaylistView(wx.ListCtrl):
    """The Playlist: one row per item, the playing one marked in Status."""

    def __init__(self, parent: wx.Window) -> None:
        super().__init__(parent, style=wx.LC_REPORT | wx.BORDER_THEME, name="Playlist")
        for index, (heading, width) in enumerate(_COLUMNS):
            self.InsertColumn(index, heading, width=dip(parent, width))
        set_accessible_name(self, "Playlist")
        set_spoken_name(self, "Playlist")
        self.SetHelpText(
            "What plays, in order. Up and Down move through it and Enter plays "
            "the highlighted item. Delete takes it off the playlist (the file "
            "is never touched) and Undo (Ctrl+Z) puts it back; Alt+Up and Alt+Down "
            "move it; L or Shift+Insert adds files, and Shift+L or Insert a "
            "folder, as in Winamp. The Winamp letters work here too: X to play, "
            "B for the next track, R for repeat and S for shuffle. Escape "
            "goes back to the Deck, and Alt+E hides or shows the playlist."
        )

    def show_rows(self, rows: Sequence[tuple[str, str, str]]) -> None:
        """Show (title, length, status) rows, keeping focus where it was.

        Called every second by the status tick: unchanged rows return at once
        rather than reading every cell of a long list back from the control.
        """
        rows = [tuple(row) for row in rows]
        if rows == getattr(self, "_shown_rows", None) and self.GetItemCount() == len(rows):
            return
        self._shown_rows = rows
        if self.GetItemCount() != len(rows):
            self.DeleteAllItems()
            for index in range(len(rows)):
                self.InsertItem(index, str(index + 1))
        for index, (title, length, status) in enumerate(rows):
            for column, text in enumerate((str(index + 1), title, length, status)):
                if self.GetItemText(index, column) != text:
                    self.SetItem(index, column, text)

    def selected_rows(self) -> list[int]:
        """Every selected row, top to bottom; the focused row when none is."""
        rows: list[int] = []
        row = self.GetFirstSelected()
        while row != -1:
            rows.append(row)
            row = self.GetNextSelected(row)
        if not rows and self.GetFocusedItem() >= 0:
            rows.append(self.GetFocusedItem())
        return rows

    def select_rows(self, rows: Sequence[int]) -> None:
        """Select exactly *rows* and put focus on the first, so it is read."""
        for row in range(self.GetItemCount()):
            wanted = row in rows
            if bool(self.IsSelected(row)) != wanted:
                self.Select(row, wanted)
        if rows:
            self.Focus(rows[0])
            self.EnsureVisible(rows[0])

    def select_all(self) -> None:
        """Ctrl+A: every row (Microsoft's key, rule 1), in one call and
        leaving the focused row where it was."""
        self.SetItemState(-1, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
