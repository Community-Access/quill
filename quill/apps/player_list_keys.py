"""The keys of QUILL Player's two lists, grab mode, and their row menu (player.md 10.5, 10.6).

The moves themselves, cut and paste, and the one history over both lists are
:mod:`quill.apps.player_list_edit`; this is how a listener reaches them.

**Only while a list has focus.** The bare letters (Q, Shift+Q, M, Shift+M) and
the Alt and Ctrl+Shift arrows are acted on only in the Playlist or Up Next.
Pressed anywhere else they are refused in words -- "That key works in the
Playlist and Up Next" -- never acted on behind the listener's back (rule 4);
Ctrl+X, Ctrl+V and Ctrl+Y keep their own meanings outside the lists, and a
text field or drop-down keeps all of them.

**Grab mode** (Shift+M) holds the focused item: Up and Down walk it one place,
Page Up and Page Down ten, Home and End to the ends, each step saying where it
now is ("after Arrival"). Enter drops it, one change for Ctrl+Z; Escape puts it
back where it was; Tab puts it back and leaves. Letters do nothing while it is
held, so a stray key cannot start a track or move something else.

Split from :mod:`quill.apps.player` under GATE-11; the frame is ``self``.
"""

from __future__ import annotations

from typing import Any

from quill.core.media.list_moves import Grab
from quill.core.media.up_next import block_to

__all__ = ["PlayerListKeysMixin"]

PLAYLIST = "playlist"
UP_NEXT = "up_next"

_ELSEWHERE = "That key works in the Playlist and Up Next. Alt+E goes to the Playlist."


class PlayerListKeysMixin:
    """The list keys, grab mode and the row menu for the Playlist and Up Next."""

    frame: Any
    _playlist: list
    #: (list, the grab) while an item is held.
    _grab: tuple[str, Grab[Any]] | None = None
    _grab_hinted: bool = False

    # -- grab mode (player.md 10.6) -------------------------------------------------

    def _on_grab(self, _event: Any = None) -> None:
        """Shift+M: pick the focused row up, to walk it through the list by ear."""
        side = self._list_side()
        rows = self._rows_of(side)
        if not rows:
            self._announce(self._nothing_selected(side))
            return
        grab = Grab.pick(self._items_of(side), rows[0], self._titles_for(side))
        if grab is None:
            return
        self._grab = (side, grab)
        self._grab_hinted = False
        self._view_of(side).select_rows([rows[0]])
        self._announce(grab.picked_words())

    def _titles_for(self, side: str) -> Any:
        if side == UP_NEXT:
            return lambda items: [entry.title for entry in items]
        return lambda items: [item[0] for item in items]

    def _grab_hint(self, grab: Grab[Any]) -> None:
        """A refused key while an item is held: said once, so a listener who
        forgot is told what mode this is (and the rest stay quiet)."""
        if not self._grab_hinted:
            self._grab_hinted = True
            self._announce(
                f"Holding {grab.title}. Up and Down move it, Enter drops it, Escape puts it back."
            )

    def _held_items(self, side: str, grab: Grab[Any]) -> list[Any] | None:
        """The held list as it is now, with ``grab.at`` on the held item; None
        when it has gone (a track ending can take the top of Up Next)."""
        items = self._items_of(side)
        from quill.apps.player_list_edit import _identity

        held = _identity(side, grab.before[grab.origin])
        if not (0 <= grab.at < len(items) and _identity(side, items[grab.at]) == held):
            found = next(
                (row for row, item in enumerate(items) if _identity(side, item) == held), -1
            )
            if found < 0:
                return None
            grab.at = found
        return items

    def _grab_key(self, code: int) -> bool:
        """A key while an item is held; True when it was the grab's."""
        import wx

        if self._grab is None:
            return False
        side, grab = self._grab
        if wx.WXK_F1 <= code <= wx.WXK_F24 or code in (
            wx.WXK_WINDOWS_MENU,
            wx.WXK_SHIFT,
            wx.WXK_CONTROL,
            wx.WXK_ALT,
        ):
            return False  # F1 still answers, and the row menu still opens
        items = self._held_items(side, grab)
        if items is None:
            self._grab = None
            return False
        steps = {wx.WXK_UP: -1, wx.WXK_DOWN: 1, wx.WXK_PAGEUP: -10, wx.WXK_PAGEDOWN: 10}
        if code in steps:
            moved = grab.step(items, steps[code])
            self._grab_show(side, moved, grab.edge_words(steps[code]))
        elif code in (wx.WXK_HOME, wx.WXK_END):
            target = 0 if code == wx.WXK_HOME else len(items) - 1
            self._grab_show(
                side, grab.jump(items, target), grab.edge_words(-1 if target == 0 else 1)
            )
        elif code in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self._grab = None
            if grab.at != grab.origin:
                restored, _rows = block_to(items, [grab.at], grab.origin)
                self._history.record(self._state_with(side, restored), f"move of {grab.title}")
            self._save_library_playlist()
            self._announce(grab.drop_words(len(items)))
        elif code == wx.WXK_ESCAPE:
            self._put_back(say=True)
        elif code == wx.WXK_TAB:
            self._put_back(say=True)  # leaving the list puts it back first
            return False
        else:
            self._grab_hint(grab)  # letters and the rest do nothing while it is held
        return True

    def _state_with(self, side: str, items: list[Any]) -> Any:
        """The two lists' state with *side* as *items*: what the drop's undo restores."""
        if side == UP_NEXT:
            return (tuple(self._playlist), self._playlist_index, tuple(items))
        playing = (
            self._playlist[self._playlist_index]
            if 0 <= self._playlist_index < len(self._playlist)
            else None
        )
        current = next((row for row, item in enumerate(items) if item is playing), -1)
        return (tuple(items), current, self._up_next.entries)

    def _grab_show(self, side: str, moved: tuple[list[Any], str] | None, edge: str) -> None:
        if moved is None:
            self._announce(edge)  # an edge is said at once, never held back
            return
        items, said = moved
        grab = self._grab[1] if self._grab is not None else None
        rows = [grab.at] if grab is not None else []
        playlist = items if side == PLAYLIST else list(self._playlist)
        up_next = items if side == UP_NEXT else list(self._up_next.entries)
        self._set_lists(playlist, up_next, what="", said="", select=(side, rows), record=False)
        self._say_move(said)  # a held arrow says its first and last place only

    def _put_back(self, *, say: bool) -> None:
        """End the grab with the item back where it was picked up. Only the held
        list changes: anything that happened to the other one meanwhile stays."""
        if self._grab is None:
            return
        side, grab = self._grab
        self._grab = None
        items = self._held_items(side, grab)
        if items is None:
            return
        if grab.at != grab.origin:
            restored, _rows = block_to(items, [grab.at], grab.origin)
            playlist = restored if side == PLAYLIST else list(self._playlist)
            up_next = restored if side == UP_NEXT else list(self._up_next.entries)
            row = min(grab.origin, len(restored) - 1)
            self._set_lists(playlist, up_next, what="", said="", select=(side, [row]), record=False)
        if say:
            self._announce(grab.put_back_words())

    def _end_grab_silently(self) -> None:
        self._put_back(say=False)

    def _on_list_blur(self, event: Any) -> None:
        """Focus left the list holding an item (a click, Ctrl+Shift+Q, Alt+E):
        it goes back where it was, and that is said."""
        self._finish_move()
        event.Skip()
        if self._grab is not None and event.GetEventObject() is self._view_of(self._grab[0]):
            self._put_back(say=True)

    # -- the keys (player.md 10.5): only while a list has focus -------------------

    def _on_player_char_hook(self, event: Any) -> None:
        if not self._list_keys(event):
            self._on_winamp_char_hook(event)

    def _list_keys(self, event: Any) -> bool:
        """The list keys; True when one was handled. Outside the lists the bare
        letters and Alt chords are refused in words, never acted on (rule 4)."""
        import wx

        code = event.GetKeyCode()
        ctrl, shift, alt = bool(event.ControlDown()), bool(event.ShiftDown()), bool(event.AltDown())
        if self._clip_keys(event, code, ctrl, shift, alt):
            return True
        if self._chapter_keys(code, ctrl, shift, alt):
            return True
        if code == ord("E") and ctrl and shift and not alt:
            self._on_edit_selected_tags()
            return True
        if code == ord("I") and ctrl and shift and not alt:
            self._track_facts()
            return True
        if code == wx.WXK_F1 and not (ctrl or shift or alt):
            self._player_help()
            return True
        side = self._focused_list()
        if self._grab is not None:
            if side == self._grab[0]:
                if not (ctrl or alt):
                    if self._grab_key(code):
                        return True
                elif not (wx.WXK_F1 <= code <= wx.WXK_F24):
                    # Alt+arrows, Ctrl+X and the rest would move the held item
                    # behind the grab's back: refused while it is held.
                    self._grab_hint(self._grab[1])
                    return True
            else:
                self._put_back(say=True)
        if side is not None and not (ctrl or shift or alt):
            if code == wx.WXK_SPACE:
                self._toggle_focused_row(side)
                return True
            if code == ord("/") or getattr(event, "GetUnicodeKey", lambda: 0)() == ord("/"):
                self._say_selection(side)
                return True
        if side is not None and alt and not (ctrl or shift) and code in (wx.WXK_UP, wx.WXK_DOWN):
            self._move_key_down = True
            self._move_by(-1 if code == wx.WXK_UP else 1)
            return True
        if self._move_key_down:
            self._finish_move()
        letter = chr(code).upper() if 65 <= code <= 122 else ""
        actions: dict[tuple[str, bool, bool, bool], Any] = {
            ("Q", False, False, False): lambda: self._queue_selection(play_next=False),
            ("Q", False, True, False): lambda: self._queue_selection(play_next=True),
            ("M", False, False, False): self._on_move_to,
            ("M", False, True, False): self._on_grab,
            ("X", True, False, False): self._on_cut,
            ("V", True, False, False): lambda: self._on_paste(after=True),
            ("V", True, True, False): lambda: self._on_paste(after=False),
            ("Y", True, False, False): self._on_list_redo,
            ("PAGEUP", False, False, True): lambda: self._move_by(-10),
            ("PAGEDOWN", False, False, True): lambda: self._move_by(10),
            ("HOME", False, False, True): lambda: self._move_to_end(top=True),
            ("END", False, False, True): lambda: self._move_to_end(top=False),
            ("RIGHT", True, True, False): self._on_move_to_up_next,
            ("LEFT", True, True, False): self._on_move_to_playlist,
        }
        named = {
            wx.WXK_PAGEUP: "PAGEUP",
            wx.WXK_PAGEDOWN: "PAGEDOWN",
            wx.WXK_HOME: "HOME",
            wx.WXK_END: "END",
            wx.WXK_RIGHT: "RIGHT",
            wx.WXK_LEFT: "LEFT",
        }
        action = actions.get((named.get(code, letter), ctrl, shift, alt))
        if side is None:
            if action is None or self._winamp_focus_is_text_entry():
                return False
            if ctrl and named.get(code, letter) in ("X", "V", "Y"):
                return False  # Ctrl+X, Ctrl+V and Ctrl+Y keep their meanings elsewhere
            if alt and isinstance(wx.Window.FindFocus(), (wx.Choice, wx.ComboBox)):
                return False
            self._announce(_ELSEWHERE)
            return True
        if code == wx.WXK_ESCAPE and not (ctrl or shift or alt) and self._cancel_cut():
            return True
        if action is None:
            return False
        action()
        return True

    # -- the row menu (Applications key, Shift+F10) ---------------------------------

    def _on_list_context_menu(self, event: Any = None) -> None:
        import wx

        side = (
            UP_NEXT
            if event is not None and event.GetEventObject() is self._up_next_view
            else (self._list_side())
        )
        rows = self._rows_of(side)
        if not rows:
            self._announce("Up Next is empty." if side == UP_NEXT else "The playlist is empty.")
            return
        row = rows[0]
        if side == UP_NEXT:
            entries: tuple[tuple[str, Any], ...] = (
                ("&Play Now\tEnter", lambda: self._play_up_next_row(row)),
                ("Play &Next\tShift+Q", lambda: self._queue_selection(play_next=True)),
                ("&Remove from Up Next\tDelete", self._on_list_remove),
                ("Move to the Play&list\tCtrl+Shift+Left", self._on_move_to_playlist),
            )
        else:
            entries = (
                ("&Play\tEnter", lambda: self._play_row(row)),
                ("&Queue\tQ", lambda: self._queue_selection(play_next=False)),
                ("Play &Next\tShift+Q", lambda: self._queue_selection(play_next=True)),
                ("File &Info...\tAlt+3", self._on_row_file_info),
                ("Show in &Folder", lambda: self._show_row_in_folder(row)),
                ("&Remove from Playlist\tDelete", self._on_list_remove),
                ("Move to &Up Next\tCtrl+Shift+Right", self._on_move_to_up_next),
            )
        entries += (
            ("&Effects for This Item...", lambda: self._row_effects(side, row)),
            ("&Speed for This Item...", lambda: self._set_row_speed(side, row)),
            ("Cu&t\tCtrl+X", self._on_cut),
            ("Paste &After\tCtrl+V", lambda: self._on_paste(after=True)),
            ("Paste &Before\tCtrl+Shift+V", lambda: self._on_paste(after=False)),
            ("&Move To...\tM", self._on_move_to),
            ("Pic&k Up to Move\tShift+M", self._on_grab),
        )
        menu = wx.Menu()
        for label, handler in entries:
            item = menu.Append(wx.ID_ANY, label)
            menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), item)
        view = self._view_of(side)
        # At the row, not the mouse: the Applications key has no pointer.
        view.PopupMenu(menu, view.GetItemRect(row).GetBottomLeft())
        menu.Destroy()
