"""Moving things in QUILL Player's two lists, the Playlist and Up Next (player.md 10.5).

The same keys work in both lists, and every move says one line: the item's new
place and its new neighbour ("2 of 9, after Arrival"), never its title, which
the screen reader reads from the row that keeps focus (GATE-13). Focus and the
selection follow the moved item, so Alt+Down five times stays on the same song.

=========================  ===================================================
Alt+Up / Alt+Down          one place (the family's move keys)
Alt+Page Up / Page Down    ten places
Alt+Home / Alt+End         to the top or the bottom
M                          Move To...: a place or part of a title
Shift+M                    grab mode: Up and Down walk it, Enter drops it,
                           Escape puts it back, and letters do nothing
Ctrl+X, Ctrl+V             cut, then paste after the focused row; Ctrl+Shift+V
                           pastes before it, and Escape cancels the cut
Ctrl+Shift+Right / Left    move to Up Next / move to the Playlist
Delete                     off the list (never the file)
Ctrl+Z / Ctrl+Y            undo / redo any change to either list
=========================  ===================================================

**Why Ctrl+Shift+Right and Left move between the lists.** The plan first put it
on Ctrl+Shift+Up and Down, but those are the family's speed keys (QUILL Cast,
Quill Radio, and the Player since 493f9dff6; player.md 15, R3). Alt+Shift+Up
and Down are already "move up" and "move down" in Quill Radio, QUILL Cast's
row menus and Lineups, so giving them a second meaning here would break R3 the
other way. Ctrl+Shift+Left and Right are bound by no app in the family's menus,
and the arrows say the direction: Right on to what plays next, Left back to
the Playlist.

**Why Ctrl+V means Paste in a list** (rule 1: Microsoft's key wins in a list).
Winamp's Ctrl+V, Stop After Current, still works on the Deck and from the Play
menu; in the two lists Ctrl+V pastes what was cut, else files copied in
Explorer, else says "Nothing to paste". Ctrl+Shift+V (Type a Voice Command
elsewhere) is Paste Before in a list for the same reason. Cut and the two
Pastes are on each list's row menu rather than the menu bar, because the bar
already gives Ctrl+V and Ctrl+Shift+V to their Deck meanings and no key may be
on the bar twice.

The history is one for both lists (:class:`~quill.core.media.list_moves.ChangeHistory`
over the Playlist, the playing row and Up Next together), so a move from one
list to the other is one change and one Ctrl+Z.

The keys, grab mode and the row menu are :mod:`quill.apps.player_list_keys`.
Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from typing import Any

from quill.core.media.up_next import block_to, paste_block, place_words

__all__ = ["PlayerListEditMixin"]

PLAYLIST = "playlist"
UP_NEXT = "up_next"


class PlayerListEditMixin:
    """The moves, cut and paste and undo, for both of the Player's lists.

    The keys that drive them, grab mode and the row menu are
    :class:`quill.apps.player_list_keys.PlayerListKeysMixin`'s.
    """

    frame: Any
    _player: Any
    _playlist: list
    _playlist_index: int
    _active_list: str = PLAYLIST
    #: (list, the items cut there) while a cut waits for its paste.
    _cut: tuple[str, set[Any]] | None = None

    # -- which list -----------------------------------------------------------

    def _on_list_focus(self, event: Any) -> None:
        """Remember which list was last used, for the menu rows (nothing is said)."""
        self._active_list = UP_NEXT if event.GetEventObject() is self._up_next_view else PLAYLIST
        event.Skip()

    def _focused_list(self) -> str | None:
        if self._playlist_has_focus():
            return PLAYLIST
        if self._up_next_has_focus():
            return UP_NEXT
        return None

    def _winamp_in_playlist(self) -> bool:
        """Both lists take the Playlist's keys: Escape, Ctrl+A, Delete, Alt+arrows."""
        return self._focused_list() is not None

    def _list_side(self) -> str:
        return self._focused_list() or self._active_list

    def _view_of(self, side: str) -> Any:
        return self._up_next_view if side == UP_NEXT else self._playlist_view

    def _items_of(self, side: str) -> list[Any]:
        return list(self._up_next.entries) if side == UP_NEXT else list(self._playlist)

    def _titles_of(self, side: str) -> list[str]:
        return self._up_next.titles() if side == UP_NEXT else [item[0] for item in self._playlist]

    def _rows_of(self, side: str) -> list[int]:
        view = self._view_of(side)
        return view.selected_rows() if view is not None else []

    def _nothing_selected(self, side: str) -> str:
        if side == UP_NEXT and getattr(self._up_next_view, "is_empty", False):
            return "Up Next is empty."
        return self._nothing_in(side)

    @staticmethod
    def _nothing_in(side: str) -> str:
        return (
            "Nothing is selected in Up Next."
            if side == UP_NEXT
            else ("Nothing is selected in the playlist.")
        )

    # -- one history over both lists ---------------------------------------------

    def _lists_state(self) -> tuple[tuple[Any, ...], int, tuple[Any, ...]]:
        return (tuple(self._playlist), self._playlist_index, self._up_next.entries)

    def _set_lists(
        self,
        playlist: list[Any],
        up_next: list[Any],
        *,
        what: str,
        said: str,
        select: tuple[str, list[int]] | None = None,
        record: bool = True,
    ) -> None:
        """Adopt both lists at once: one history step, the play order kept, both shown."""
        from quill.core.media.player_playlist import follow_order

        if record:
            self._history.record(self._lists_state(), what)
        playing = (
            self._playlist[self._playlist_index]
            if 0 <= self._playlist_index < len(self._playlist)
            else None
        )
        queue = self._play_queue()
        queue.order = follow_order(self._playlist, playlist, queue.order)
        self._playlist = list(playlist)
        self._playlist_index = next((r for r, i in enumerate(playlist) if i is playing), -1)
        queue.follow(range(len(self._playlist)))
        if record:
            self._whole_book = False  # an edited list is the listener's, not a book's
        self._up_next.restore(up_next)
        self._forget_lost_cut()
        self._save_up_next()
        self._refresh_playlist()
        self._refresh_up_next()
        if select is not None and select[1]:
            view = self._view_of(select[0])
            if not getattr(view, "is_empty", False):
                view.select_rows(select[1])
        if said:
            self._announce(said)

    def _reorder_list(
        self, side: str, items: list[Any], rows: list[int], what: str, said: str
    ) -> None:
        """One list rearranged: the other list as it is."""
        playlist = items if side == PLAYLIST else list(self._playlist)
        up_next = items if side == UP_NEXT else list(self._up_next.entries)
        self._set_lists(playlist, up_next, what=what, said=said, select=(side, rows))

    def _on_list_undo(self, _event: Any = None) -> None:
        """Ctrl+Z: put back the last change to either list, and say which it was."""
        self._walk_history(self._history.undo, "Nothing to undo.")

    def _on_list_redo(self, _event: Any = None) -> None:
        """Ctrl+Y: do again what Ctrl+Z took back."""
        self._walk_history(self._history.redo, "Nothing to redo.")

    def _walk_history(self, step: Any, nothing: str) -> None:
        self._end_grab_silently()
        moved = step(self._lists_state())
        if moved is None:
            self._announce(nothing)
            return
        (playlist, current, up_next), said = moved
        self._cut = None
        side = self._list_side()
        rows, items = self._rows_of(side), self._items_of(side)
        selected = {_identity(side, items[i]) for i in rows if 0 <= i < len(items)}
        self._set_lists(list(playlist), list(up_next), what="", said="", record=False)
        # Keep the current playing row even if playback advanced since the edit.
        if self._playlist_index < 0 and 0 <= current < len(self._playlist):
            self._playlist_index = current
            self._refresh_playlist()
        items = self._items_of(side)
        if items:
            follow = [i for i, item in enumerate(items) if _identity(side, item) in selected]
            self._view_of(side).select_rows(follow or [min(rows[0], len(items) - 1) if rows else 0])
        self._announce(said)

    # -- moves within a list ------------------------------------------------------

    def _move_by(self, delta: int) -> None:
        """Alt+Up/Down (1) and Alt+Page Up/Down (10)."""
        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        if side == UP_NEXT:
            before = self._lists_state()
            result = self._up_next.move(rows, delta)
            self._up_next_result(before, result, say=self._say_move)
            return
        from quill.core.media.player_playlist import move_rows

        moved = move_rows(self._playlist, rows, delta)
        if moved is None:
            self._say_move("Already at the top" if delta < 0 else "Already at the bottom")
            return
        self._playlist_move(rows, moved, say=self._say_move)

    _move_key_down = False
    _move_words = ""

    def _say_move(self, words: str) -> None:
        """A menu click speaks immediately. Held arrows speak only on release."""
        if self._move_key_down:
            self._move_words = words
        else:
            self._announce(words)

    def _finish_move(self) -> None:
        self._move_key_down = False
        words, self._move_words = self._move_words, ""
        if words:
            self._announce(words)

    def _on_move_release(self, event: Any) -> None:
        import wx

        if event.GetKeyCode() in (wx.WXK_UP, wx.WXK_DOWN, wx.WXK_ALT):
            self._finish_move()
        event.Skip()

    def _playlist_move(
        self, rows: list[int], moved: tuple[list[Any], list[int]], say: Any = None
    ) -> None:
        items, new_rows = moved
        names = self._playlist[rows[0]][0] if len(rows) == 1 else f"{len(rows)} items"
        said = place_words([i[0] for i in items], new_rows)
        self._reorder_list(PLAYLIST, items, new_rows, f"move of {names}", "")
        (say or self._announce)(said)

    def _move_to_end(self, *, top: bool) -> None:
        """Alt+Home / Alt+End."""
        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        self._move_to_target(side, rows, 0 if top else len(self._items_of(side)))

    def _move_to_target(self, side: str, rows: list[int], target: int) -> None:
        if side == UP_NEXT:
            self._up_next_result(self._lists_state(), self._up_next.move_to(rows, target))
            return
        items, new_rows = block_to(self._playlist, rows, target)
        if new_rows == sorted(rows):
            self._announce("Already at the top" if target <= 0 else "Already at the bottom")
            return
        self._playlist_move(sorted(rows), (items, new_rows))

    def _on_move_to(self, _event: Any = None) -> None:
        """M: Move To..., by place or by title, the fastest way across a long list."""
        import wx

        from quill.core.media.list_moves import find_places
        from quill.ui.media.move_to_dialog import MoveToDialog

        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        titles = self._titles_of(side)
        what = titles[rows[0]] if len(rows) == 1 else f"{len(rows)} items"
        dialog = MoveToDialog(
            self.frame,
            what=what,
            find=lambda text: find_places(text, titles, rows),
            announce=self._announce,
        )
        try:
            if self._show_modal_dialog(dialog, "Move To") != wx.ID_OK:
                return
            place = dialog.chosen()
        finally:
            dialog.Destroy()
        if place is not None:
            self._move_to_target(side, rows, place.target)

    # -- cut and paste --------------------------------------------------------------

    def _is_cut(self, side: str, item: Any) -> bool:
        cut = self._cut
        return cut is not None and cut[0] == side and _identity(side, item) in cut[1]

    def _cut_rows(self) -> tuple[str, list[int]] | None:
        if self._cut is None:
            return None
        side, items = self._cut
        rows = [r for r, item in enumerate(self._items_of(side)) if _identity(side, item) in items]
        return (side, rows) if rows else None

    def _forget_lost_cut(self) -> None:
        if self._cut is not None and self._cut_rows() is None:
            self._cut = None

    def _on_cut(self) -> None:
        """Ctrl+X: mark the rows "Cut"; they stay where they are until the paste."""
        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        items = self._items_of(side)
        self._cut = (side, {_identity(side, items[row]) for row in rows})
        self._refresh_playlist()
        self._refresh_up_next()
        what = "Cut" if len(rows) == 1 else f"Cut {len(rows)} items"
        self._announce(
            f"{what}. Ctrl+V pastes after the row you choose, Ctrl+Shift+V before it, "
            "and Escape cancels."
        )

    def _cancel_cut(self) -> bool:
        if self._cut is None:
            return False
        self._cut = None
        self._refresh_playlist()
        self._refresh_up_next()
        self._announce("Cut cancelled")
        return True

    def _on_paste(self, *, after: bool) -> None:
        """Ctrl+V after the focused row, Ctrl+Shift+V before it."""
        side = self._list_side()
        cut = self._cut_rows()
        if cut is None:
            self._paste_copied_files(side, after=after)
            return
        rows = self._rows_of(side)
        anchor = self._view_of(side).GetFocusedItem()
        if anchor < 0:
            anchor = rows[0] if rows else (len(self._items_of(side)) - 1 if after else 0)
        from_side, cut_rows = cut
        if from_side == side:
            if side == UP_NEXT:
                before = self._lists_state()
                result = self._up_next.paste(cut_rows, anchor, after=after)
                if result.changed:
                    self._cut = None
                self._up_next_result(before, result)
                return
            pasted = paste_block(self._playlist, cut_rows, anchor, after=after)
            if pasted is None:
                self._announce("Paste on a row that was not cut.")
                return
            self._cut = None
            self._playlist_move(cut_rows, pasted)
            return
        self._cut = None
        at = max(0, anchor + (1 if after else 0)) if self._items_of(side) else 0
        self._move_across(from_side, cut_rows, at=at)

    def _paste_copied_files(self, side: str, *, after: bool) -> None:
        """Ctrl+V with nothing cut: files copied in Explorer, else "Nothing to paste"."""
        import wx

        paths: list[str] = []
        clipboard = wx.TheClipboard
        if clipboard.Open():
            try:
                data = wx.FileDataObject()
                if clipboard.IsSupported(wx.DataFormat(wx.DF_FILENAME)) and clipboard.GetData(data):
                    paths = list(data.GetFilenames())
            finally:
                clipboard.Close()
        if not paths:
            self._announce("Nothing to paste")
            return
        if side == UP_NEXT:
            self._announce(self._queue_paths(paths, play_next=False))
            return
        from pathlib import Path

        from quill.apps.player_playlist import PLAYABLE_SUFFIXES

        files = [Path(p) for p in paths if Path(p).suffix.lower() in PLAYABLE_SUFFIXES]
        self._add_paths(files, "paste")

    # -- between the lists ----------------------------------------------------------

    def _on_move_to_up_next(self, _event: Any = None) -> None:
        """Ctrl+Shift+Right in the Playlist: out of it, onto the end of Up Next."""
        if self._list_side() != PLAYLIST:
            self._announce("That is in Up Next already. Ctrl+Shift+Left moves it to the Playlist.")
            return
        rows = self._rows_of(PLAYLIST)
        if not rows:
            self._announce(self._nothing_selected(PLAYLIST))
            return
        self._move_across(PLAYLIST, rows, at=len(self._up_next))

    def _on_move_to_playlist(self, _event: Any = None) -> None:
        """Ctrl+Shift+Left in Up Next: off it, into the Playlist after the playing row."""
        if self._list_side() != UP_NEXT:
            self._announce("That is in the Playlist already. Ctrl+Shift+Right moves it to Up Next.")
            return
        rows = self._rows_of(UP_NEXT)
        if not rows:
            self._announce(self._nothing_selected(UP_NEXT))
            return
        at = self._playlist_index + 1 if self._playlist_index >= 0 else len(self._playlist)
        self._move_across(UP_NEXT, rows, at=at)

    def _move_across(self, from_side: str, rows: list[int], *, at: int) -> None:
        """Move *rows* to the other list, starting at *at* there: one change, one undo."""
        from quill.core.media.player_playlist import up_next_entry, up_next_item

        items = self._items_of(from_side)
        chosen = [items[row] for row in sorted(set(rows)) if 0 <= row < len(items)]
        if not chosen:
            return
        selected = set(rows)
        kept = [item for row, item in enumerate(items) if row not in selected]
        if from_side == PLAYLIST:
            moving = [up_next_entry(item) for item in chosen]
            queued = {entry.path for entry in self._up_next.entries}
            moving = [entry for entry in moving if entry.path not in queued]
            target = list(self._up_next.entries)
            names, where = [item[0] for item in chosen], "Up Next"
        else:
            in_playlist = {_path(item) for item in self._playlist}
            moving = [up_next_item(entry) for entry in chosen if entry.path not in in_playlist]
            target = list(self._playlist)
            names, where = [entry.title for entry in chosen], "the Playlist"
        at = max(0, min(len(target), at))
        new_target = target[:at] + moving + target[at:]
        new_rows = list(range(at, at + len(moving)))
        name = names[0] if len(names) == 1 else f"{len(names)} items"
        said = f"Moved {name} to {where}"  # focus stays behind, so it is named
        if moving:
            titles = [_title(item) for item in new_target]
            said += ", " + place_words(titles, new_rows)
        playlist, up_next = (kept, new_target) if from_side == PLAYLIST else (new_target, kept)
        land = min(sorted(rows)[0], len(kept) - 1)
        self._set_lists(
            playlist,
            up_next,
            what=f"move of {name} to {where}",
            said=said,
            select=(from_side, [land] if kept else []),
        )

    # -- removing -------------------------------------------------------------------

    def _on_list_remove(self, _event: Any = None) -> None:
        """Delete: off the focused list. The file is never touched."""
        if self._list_side() == UP_NEXT:
            rows = self._rows_of(UP_NEXT)
            if not rows:
                self._announce(self._nothing_selected(UP_NEXT))
                return
            self._up_next_result(self._lists_state(), self._up_next.remove(rows))
            return
        self._on_playlist_remove()

    def _on_list_select_all(self) -> None:
        """Ctrl+A, Microsoft's key (rule 1), in whichever list has focus."""
        side = self._list_side()
        if side == UP_NEXT and self._up_next_view.is_empty:
            self._announce("Up Next is empty.")
            return
        self._view_of(side).select_all()
        self._announce(f"{len(self._items_of(side))} selected")


def _identity(side: str, item: Any) -> str | int:
    """Queue entries have unique paths and immutable progress. Playlist duplicates are distinct."""
    return item.path if side == UP_NEXT else id(item)


def _path(item: Any) -> str:
    from quill.core.media.player_playlist import item_path

    return item_path(item)


def _title(item: Any) -> str:
    return str(item.title) if hasattr(item, "title") else str(item[0])
