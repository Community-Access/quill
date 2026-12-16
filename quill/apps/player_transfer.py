"""Selection, paste and drag commands shared by the two Player lists."""

from __future__ import annotations

from typing import Any

from quill.core.media.up_next import place_words


class PlayerTransferMixin:
    _list_drag: tuple[bytes, str, tuple[Any, ...]] | None = None

    def _say_selection(self, side: str) -> None:
        view = self._view_of(side)
        titles = self._titles_of(side)
        rows = [i for i in view.marked_rows() if 0 <= i < len(titles)]
        if not rows:
            self._announce("Nothing selected.")
            return
        names = ", ".join(titles[i] for i in rows[:5])
        tail = f", and {len(rows) - 5} more" if len(rows) > 5 else ""
        self._announce(f"{len(rows)} selected: {names}{tail}")

    def _toggle_focused_row(self, side: str) -> None:
        view = self._view_of(side)
        index = view.GetFocusedItem()
        if not 0 <= index < len(self._items_of(side)):
            self._announce(self._nothing_selected(side))
            return
        # The native selection event already speaks the change.
        view.Select(index, not view.IsSelected(index))

    def _begin_drag(self, side: str, ticket: bytes, row: int) -> bool:
        if self._grab is not None:
            self._grab_hint(self._grab[1])
            return False
        items = self._items_of(side)
        if not 0 <= row < len(items):
            return False
        rows = self._rows_of(side)
        if row not in rows:
            rows = [row]
            self._view_of(side).select_rows(rows)
        self._list_drag = ticket, side, tuple(items[i] for i in rows)
        return True

    def _drop_rows(self, ticket: bytes, side: str, at: int) -> bool:
        from quill.apps.player_list_edit import _identity

        drag = self._list_drag
        if not drag or drag[0] != ticket:
            return False
        self._list_drag = None
        _, source, chosen = drag
        keys = {_identity(source, item) for item in chosen}
        rows = [
            i for i, item in enumerate(self._items_of(source)) if _identity(source, item) in keys
        ]
        if len(rows) != len(chosen):
            self._announce("The list changed. Select the items and drag again.")
            return False
        if source == side:
            self._move_to_target(side, rows, at - sum(row < at for row in rows))
        else:
            self._move_across(source, rows, at=at)
        return True

    def _paste_copied_files(self, side: str, *, after: bool) -> None:
        import wx

        paths: list[str] = []
        clipboard = wx.TheClipboard
        if clipboard is not None and clipboard.Open():
            try:
                data = wx.FileDataObject()
                if clipboard.IsSupported(wx.DataFormat(wx.DF_FILENAME)) and clipboard.GetData(data):
                    paths = list(data.GetFilenames())
            finally:
                clipboard.Close()
        if not paths:
            self._announce("Nothing to paste")
            return
        anchor = self._view_of(side).GetFocusedItem()
        at = anchor + int(after) if anchor >= 0 else len(self._items_of(side))
        self._insert_files(side, paths, at)

    def _insert_files(self, side: str, paths: list[str], at: int, *, details: str = "") -> bool:
        """Paste or drop before slot at. Never modify the source files."""
        from quill.apps.player_up_next import _entries_for
        from quill.core.media.player_playlist import up_next_item

        incoming = _entries_for(paths, on_cues=self._register_cues)
        items = self._items_of(side)
        at = min(max(0, at), len(items))
        if side == "up_next":
            known = {entry.path for entry in items}
            added = []
            for entry in incoming:
                if entry.path not in known:
                    added.append(entry)
                    known.add(entry.path)
        else:
            added = [up_next_item(entry) for entry in incoming]
        if not added:
            self._announce("Already queued." if incoming else "No playable files to add.")
            return False
        target = items[:at] + added + items[at:]
        rows = list(range(at, at + len(added)))
        titles = [e.title if side == "up_next" else e[0] for e in target]
        count = len(added)
        action = "Queued" if side == "up_next" else "Added"
        what = f"{count} {'item' if count == 1 else 'items'}"
        self._reorder_list(
            side,
            target,
            rows,
            f"addition of {what}",
            f"{action} {what}, {place_words(titles, rows)}" + details,
        )
        return True
