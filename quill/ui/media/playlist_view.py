"""The Playlist list in QUILL Player's main window (player.md 3.1 and 4.3).

A report-view ``wx.ListCtrl`` with four columns -- number, title, length and
status -- straight after the Deck in the Tab order. Up and Down move through
it, as in Winamp's playlist editor; what each key *does* to the list is decided
by :mod:`quill.core.media.player_playlist` and wired in
:mod:`quill.apps.player_playlist`. This is only the view: it shows the rows it
is given and reports which are selected.

A row is rewritten in place rather than the list rebuilt, so focus and the
screen reader's place survive a refresh; only a change of length rebuilds.

Up Next (player.md 10.3, :mod:`quill.ui.media.up_next_view`) is the second
list, after this one, and the same view: nothing here is specific to being the
only list.
"""

from __future__ import annotations

from collections.abc import Sequence

import wx

from quill.ui.accessible_names import set_accessible_name
from quill.ui.dpi import dip
from quill.ui.spoken_name import set_spoken_name

__all__ = ["PlaylistView"]

#: (heading, width in DIPs).
_COLUMNS = (("#", 44), ("Title", 300), ("Length", 90), ("Status", 140))


class PlaylistView(wx.ListCtrl):
    """The Playlist: one row per item, the playing one marked in Status."""

    def __init__(self, parent: wx.Window, *, name: str = "Playlist") -> None:
        super().__init__(parent, style=wx.LC_REPORT | wx.BORDER_THEME, name=name)
        for index, (heading, width) in enumerate(_COLUMNS):
            self.InsertColumn(index, heading, width=dip(parent, width))
        self.rename(name)
        if name == "Playlist":
            self.SetHelpText(
                "What plays, in order. Up and Down move through it and Enter plays "
                "the highlighted item. Q queues it in Up Next and Shift+Q plays it "
                "next. Delete takes it off the playlist (the file is never "
                "touched) and Ctrl+Z puts it back; Alt+Up and Alt+Down move it, "
                "M moves it to a place you type and Shift+M picks it up to move "
                "by ear; Insert adds files and Shift+Insert a folder. The Winamp "
                "letters work here too, X to play and B for the next track. "
                "Space selects or clears the focused row. Slash says the selection. "
                "Escape goes back to the Deck, and Alt+E hides or shows the playlist."
            )

    def rename(self, name: str) -> None:
        """The name the screen reader says for the list (Up Next's carries its count)."""
        if getattr(self, "_spoken_as", None) == name:
            return  # renamed only when it changes: the status tick runs every second
        self._spoken_as = name
        set_accessible_name(self, name)
        set_spoken_name(self, name)

    def show_rows(self, rows: Sequence[tuple[str, str, str]]) -> None:
        """Show (title, length, status) rows, keeping focus where it was."""
        # Grow or shrink at the end rather than rebuilding: a rebuilt list has no
        # focused row, and the reader would lose its place on every add, remove
        # or track change (the accessibility review, 2026-12-15).
        while self.GetItemCount() > len(rows):
            self.DeleteItem(self.GetItemCount() - 1)
        while self.GetItemCount() < len(rows):
            self.InsertItem(self.GetItemCount(), str(self.GetItemCount() + 1))
        for index, (title, length, status) in enumerate(rows):
            for column, text in enumerate((str(index + 1), title, length, status)):
                if self.GetItemText(index, column) != text:
                    self.SetItem(index, column, text)

    def marked_rows(self) -> list[int]:
        """Only rows actually marked, even when another row has focus."""
        rows: list[int] = []
        row = self.GetFirstSelected()
        while row != -1:
            rows.append(row)
            row = self.GetNextSelected(row)
        return rows

    def selected_rows(self) -> list[int]:
        """Commands can also act on the focused row when nothing is marked."""
        rows = self.marked_rows()
        if not rows and self.GetFocusedItem() >= 0:
            rows.append(self.GetFocusedItem())
        return rows

    def select_rows(self, rows: Sequence[int]) -> None:
        """Select exactly *rows* and put focus on the first, so it is read."""
        # Focus first, then select it, then let the others go: unselecting the
        # old focused row first would be read as "not selected".
        if rows:
            self.Focus(rows[0])
            self.EnsureVisible(rows[0])
        for row in rows:
            if not self.IsSelected(row):
                self.Select(row, True)
        wanted = set(rows)
        for row in range(self.GetItemCount()):
            if row not in wanted and self.IsSelected(row):
                self.Select(row, False)

    def select_all(self) -> None:
        """Ctrl+A: every row (Microsoft's key, rule 1), in one call and
        leaving the focused row where it was."""
        self.SetItemState(-1, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
