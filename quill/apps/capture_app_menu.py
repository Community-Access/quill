"""Filter apps, the app row's menu and the recorded order, in QUILL Capture.

The owner, 2026-12-14: keep the one list where Space makes a row "Recorded";
add a filter before it, a menu on each row, and let the recorded apps be put
in order -- and "the user should hear how the item is positioned and how it
relates to other apps".

* **Filter apps** filters as you type. When typing pauses, the number of
  matching apps is spoken. Down Arrow goes into the list; Escape clears the
  box when it has text. Typing *recorded* shows only the recorded apps,
  *playing* only those making sound.
* **The row's menu** (Applications key, Shift+F10 or right-click): Include,
  Exclude, the four moves, Say the recording order, Start this app muted,
  Level, Track and Stereo position.
* **Order**: Alt+Up, Alt+Down, Alt+Home and Alt+End move a recorded app and
  say where it is now and what it sits between ("Zoom, position 2 of 4,
  after Chrome, before NVDA"); Ctrl+I says the whole order. The order is the
  order sources are listed in the recording, Recording details and the
  stereo position window. The row text keeps "position 2 of 4", so arrowing
  shows it without anything being announced.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.capture_app_list import (
    describe_neighbours,
    describe_order,
    describe_position,
    move_recorded,
    percent_to_db,
    visible_rows,
)

__all__ = ["CaptureAppMenu"]

#: Levels the row's menu offers; any other is typed on Mix and Rehearse.
_LEVELS = (25, 50, 75, 100, 125, 150, 200)
#: Tracks the row's menu offers; 9 to 16 are typed on Mix and Rehearse.
_TRACKS = tuple(range(1, 9))
#: Alt+key on a recorded row: where it moves.
_MOVE_KEYS = {wx.WXK_UP: "up", wx.WXK_DOWN: "down", wx.WXK_HOME: "top", wx.WXK_END: "bottom"}


class CaptureAppMenu:
    """Mixed into CaptureFrame beside CaptureAppAudio."""

    # -- Filter apps --------------------------------------------------------------

    def _build_app_filter(self, page: wx.Window) -> None:
        self._find_timer = wx.Timer(page)
        page.Bind(wx.EVT_TIMER, lambda _e: self._say_matches(), self._find_timer)
        self.app_find = wx.TextCtrl(self._caption("Filter apps"))  # type: ignore[attr-defined]
        self.app_find.SetHelpText(
            "Type part of an app's name to show only the apps that match; the number "
            "that match is spoken when you pause. Type recorded to show only the apps "
            "that will be recorded, or playing for those making sound. Down Arrow goes "
            "to the list; Escape clears the filter."
        )
        self._labelled(self.app_find)  # type: ignore[attr-defined]
        self.app_find.Bind(wx.EVT_TEXT, self._find_changed)
        self.app_find.Bind(wx.EVT_CHAR_HOOK, self._find_key)

    def _find_changed(self, _event: wx.Event) -> None:
        self._fill_app_audio()  # type: ignore[attr-defined]
        self._find_timer.StartOnce(700)

    def _say_matches(self) -> None:
        if not self.app_find.GetValue().strip():
            return
        count = len(self._app_view)  # type: ignore[attr-defined]
        self._announce(  # type: ignore[attr-defined]
            "No apps match." if not count else f"{count} app{'s' if count != 1 else ''}."
        )

    def _find_key(self, event: wx.KeyEvent) -> None:
        code = event.GetKeyCode()
        if (
            code == wx.WXK_DOWN and not event.HasAnyModifiers() and self.app_audio.IsEnabled()  # type: ignore[attr-defined]
        ):
            self.app_audio.SetFocus()  # type: ignore[attr-defined]
            return
        if code == wx.WXK_ESCAPE and not event.HasAnyModifiers() and self.app_find.GetValue():
            self.app_find.Clear()  # EVT_TEXT refills the list
            self._find_timer.Stop()
            return
        event.Skip()

    # -- the recorded order -----------------------------------------------------

    def _app_order_key(self, event: wx.KeyEvent) -> bool:
        """Alt+arrows move a recorded app; Ctrl+I says the order. True if handled."""
        code, modifiers = event.GetKeyCode(), event.GetModifiers()
        if modifiers == wx.MOD_ALT and code in _MOVE_KEYS:
            self._move_app(_MOVE_KEYS[code])
            return True
        if modifiers == wx.MOD_CONTROL and code == ord("I"):
            self._say_order()
            return True
        return False

    def _move_app(self, where: str) -> None:
        index = self._focused_app()  # type: ignore[attr-defined]
        if index is None:
            return
        if getattr(self, "_session", None) is not None or not self._can_choose_app():  # type: ignore[attr-defined]
            self._announce("Change the order before recording.")  # type: ignore[attr-defined]
            return
        if not self._app_rows[index].included:  # type: ignore[attr-defined]
            self._announce("Press Space to record this app first; then it has a place.")  # type: ignore[attr-defined]
            return
        rows, moved = move_recorded(self._app_rows, index, where)  # type: ignore[attr-defined]
        if moved == index:  # already first or last: nothing moved, so say it all
            self._announce(describe_position(self._app_rows, moved))  # type: ignore[attr-defined]
            return
        self._app_rows = rows
        self._rewrite_in_place(index, moved)
        # The reader reads the moved row as the selection lands on it; say only
        # what the row cannot: its neighbours.
        self._announce(describe_neighbours(self._app_rows, moved))  # type: ignore[attr-defined]

    def _rewrite_in_place(self, old: int, new: int) -> None:
        """Rewrite the shown rows' text where they are and move the selection,
        rather than rebuilding the focused list (which a reader re-announces)."""
        view = visible_rows(
            self._app_rows,  # type: ignore[attr-defined]
            self.app_filter.GetSelection(),  # type: ignore[attr-defined]
            self.app_find.GetValue(),
        )
        if len(view) != len(self._app_view) or new not in view:  # type: ignore[attr-defined]
            self._fill_app_audio(new)  # type: ignore[attr-defined]
            return
        self._app_view = view
        for position, index in enumerate(view):
            for column, text in enumerate(self._cells(index)):  # type: ignore[attr-defined]
                self.app_audio.SetItem(position, column, text)  # type: ignore[attr-defined]
        target = view.index(new)
        current = self.app_audio.GetFirstSelected()  # type: ignore[attr-defined]
        if current != target:
            if current >= 0:
                self.app_audio.Select(current, False)  # type: ignore[attr-defined]
            self.app_audio.Select(target)  # type: ignore[attr-defined]
        self.app_audio.Focus(target)  # type: ignore[attr-defined]
        self._show_app_level()  # type: ignore[attr-defined]
        self._show_selection()  # type: ignore[attr-defined]

    def _say_order(self) -> None:
        request = self._request()  # type: ignore[attr-defined]
        also = []
        if request.mode != "video":
            if request.reader_audio is not None:
                also.append(request.reader_audio.label)
            if request.microphone:
                also.append("microphone")
        self._announce(describe_order(self._app_rows, also))  # type: ignore[attr-defined]

    # -- the row's menu -----------------------------------------------------------

    def _app_context_menu(self, event: wx.ContextMenuEvent) -> None:
        index = self._focused_app()  # type: ignore[attr-defined]
        if index is None:  # the list holds only its "nothing here" line
            self._announce("No source to act on. " + self.app_audio.GetItemText(0))  # type: ignore[attr-defined]
            return
        row = self._app_rows[index]  # type: ignore[attr-defined]
        recording = getattr(self, "_session", None) is not None
        idle = not recording and self._can_choose_app()  # type: ignore[attr-defined]
        menu = wx.Menu()
        rows: list[tuple[Any, ...]] = []

        def add(label: str, action: Any, enabled: bool = True, *, check: Any = None) -> None:
            kind = wx.ITEM_NORMAL if check is None else wx.ITEM_CHECK
            item = menu.Append(wx.ID_ANY, label, kind=kind)
            if check is not None:
                item.Check(bool(check))
            item.Enable(enabled)
            menu.Bind(wx.EVT_MENU, lambda _e: action(), item)
            rows.append((label, item))

        if recording:
            muted = row.source.source_id in getattr(self, "_muted_apps", set())
            add(
                "Un&mute in this recording\tSpace" if muted else "&Mute in this recording\tSpace",
                self._toggle_app,  # type: ignore[attr-defined]
                row.included,
            )
        else:
            add("&Include (record)\tSpace", self._toggle_app, idle and not row.included)  # type: ignore[attr-defined]
            add("E&xclude (do not record)\tSpace", self._toggle_app, idle and row.included)  # type: ignore[attr-defined]
        menu.AppendSeparator()
        movable = idle and row.included
        add("Move &up\tAlt+Up", lambda: self._move_app("up"), movable)
        add("Move &down\tAlt+Down", lambda: self._move_app("down"), movable)
        add("Move to &top\tAlt+Home", lambda: self._move_app("top"), movable)
        add("Move to &bottom\tAlt+End", lambda: self._move_app("bottom"), movable)
        add("Say the recording &order\tCtrl+I", self._say_order)
        menu.AppendSeparator()
        add(
            "&Start this app muted",
            lambda: self._set_start_muted(  # type: ignore[attr-defined]
                index,
                row.source.source_id not in self._capture_muted,  # type: ignore[attr-defined]
            ),
            movable,
            check=row.source.source_id in self._capture_muted,  # type: ignore[attr-defined]
        )
        menu.AppendSubMenu(self._level_menu(index, movable), "&Level")
        tracks = self._track_menu(index, movable)
        menu.AppendSubMenu(tracks, "T&rack")
        add(
            "Stereo &position…",
            lambda: self._mix_rehearsal.stereo_position(),  # type: ignore[attr-defined]
            movable,
        )
        add(
            "&Effects…",
            lambda: self._edit_mix_effects(row.source.source_id),  # type: ignore[attr-defined]
            movable,
        )
        position = event.GetPosition()
        if position == wx.DefaultPosition:  # Applications key or Shift+F10: at the row
            rect = self.app_audio.GetItemRect(max(0, self.app_audio.GetFirstSelected()))  # type: ignore[attr-defined]
            position = rect.GetBottomLeft()
        else:
            position = self.app_audio.ScreenToClient(position)  # type: ignore[attr-defined]
        try:
            self.app_audio.PopupMenu(menu, position)  # type: ignore[attr-defined]
        finally:
            menu.Destroy()

    def _level_menu(self, index: int, enabled: bool) -> wx.Menu:
        menu = wx.Menu()
        current = self._app_rows[index].source.level_db  # type: ignore[attr-defined]
        for percent in _LEVELS:
            item = menu.AppendRadioItem(
                wx.ID_ANY, f"&{_LEVELS.index(percent) + 1} {percent} percent"
            )
            item.Check(percent_to_db(percent) == current)
            item.Enable(enabled)
            menu.Bind(wx.EVT_MENU, lambda _e, p=percent: self._set_app_level(index, p), item)
        other = menu.Append(wx.ID_ANY, "&Other level…")
        other.Enable(enabled)
        menu.Bind(wx.EVT_MENU, lambda _e: self._reveal_mix(index, "level"), other)
        return menu

    def _track_menu(self, index: int, enabled: bool) -> wx.Menu:
        menu = wx.Menu()
        current = self._app_rows[index].source.track  # type: ignore[attr-defined]
        for number in _TRACKS:
            item = menu.AppendRadioItem(wx.ID_ANY, f"Track &{number}")
            item.Check(number == current)
            item.Enable(enabled)
            menu.Bind(wx.EVT_MENU, lambda _e, n=number: self._set_app_track(index, n), item)
        other = menu.Append(wx.ID_ANY, "&Other track…")
        other.Enable(enabled)
        menu.Bind(wx.EVT_MENU, lambda _e: self._reveal_mix(index, "track"), other)
        return menu

    def _set_app_level(self, index: int, percent: int) -> None:
        source_id = self._app_rows[index].source.source_id  # type: ignore[attr-defined]
        self._set_source_level(source_id, percent)  # type: ignore[attr-defined]

    def _set_app_track(self, index: int, number: int) -> None:
        source_id = self._app_rows[index].source.source_id  # type: ignore[attr-defined]
        self._set_source_track(source_id, number)  # type: ignore[attr-defined]

    def _reveal_mix(self, index: int, what: str) -> None:
        """Other level or track: Mix and Rehearse, on this source's row and control."""
        self._refresh_mix_list(self._app_rows[index].source.source_id)  # type: ignore[attr-defined]
        control = self.mix_level if what == "level" else self.mix_track  # type: ignore[attr-defined]
        self._reveal(control)  # type: ignore[attr-defined]
