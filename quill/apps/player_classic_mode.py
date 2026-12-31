"""Opt-in keyboard-only Deck with independent, on-demand classic windows.

The PlayerPanel is also the playback engine; it stays alive. No stop, reload,
recreation of menus or playback change is necessary when switching the view.
"""

from __future__ import annotations

from typing import Any

from quill.apps.player_classic_actions import PlayerClassicActionsMixin
from quill.apps.player_classic_menu import PlayerClassicMenuMixin
from quill.core.media.player_classic_commands import (
    DECK,
    EQ,
    LIBRARY,
    PLAYLIST,
    RECOVERY,
    key_command,
)


def event_key(event: Any, wx: Any) -> str:
    code = event.GetKeyCode()
    names = {
        getattr(wx, "WXK_" + name, -1): label
        for name, label in (
            ("TAB", "Tab"),
            ("ESCAPE", "Escape"),
            ("DELETE", "Delete"),
            ("INSERT", "Insert"),
            ("BACK", "Backspace"),
            ("UP", "Up"),
            ("DOWN", "Down"),
            ("LEFT", "Left"),
            ("RIGHT", "Right"),
            ("HOME", "Home"),
            ("END", "End"),
            ("PAGEUP", "PgUp"),
            ("PAGEDOWN", "PgDn"),
            ("RETURN", "Enter"),
            ("SPACE", "Space"),
        )
    }
    names.update({getattr(wx, f"WXK_F{i}", -1): f"F{i}" for i in range(1, 25)})
    names.update({44: "Comma", 96: "Backquote", 126: "Backquote"})
    token = names.get(code, chr(code).upper() if 32 <= code <= 126 else "")
    if not token:
        return ""
    return "+".join([
        *(["Ctrl"] if event.ControlDown() else []),
        *(["Alt"] if event.AltDown() else []),
        *(["Shift"] if event.ShiftDown() else []),
        token,
    ])


class PlayerClassicModeMixin(PlayerClassicActionsMixin, PlayerClassicMenuMixin):
    """Presentation-only mode; normal default and normal-mode keys are unchanged."""

    _classic_active = False

    def _on_toggle_classic(self, _event=None):
        if self._classic_active:
            self._leave_classic()
        else:
            self._enter_classic()

    def _enter_classic(self):
        import wx

        self._classic_focus_before = wx.Window.FindFocus()
        self._classic_windows = {}
        if not getattr(self, "_classic_destroy_bound", False):
            self.frame.Bind(wx.EVT_WINDOW_DESTROY, self._release_detached_classic_menu)
            self._classic_destroy_bound = True
        self._classic_visibility = [
            (ctrl, ctrl.IsShown())
            for ctrl in self._main_panel.GetChildren()
            if ctrl is not self._deck
        ]
        status = self.frame.GetStatusBar()
        self._classic_status = bool(status and status.IsShown())
        self._classic_active = True
        for ctrl, shown in self._classic_visibility:
            if shown:
                ctrl.Hide()
        if status:
            status.Hide()
        self._detach_classic_menu()
        self._main_panel.Layout()
        self.frame.Layout()
        self._focus_deck()
        self._announce(f"Classic Keyboard Mode. F1 for keys. {RECOVERY} restores normal view.")

    def _leave_classic(self):
        if not self._classic_active:
            return
        for context in tuple(self._classic_windows):
            self._close_classic_window(context, focus=False)
        self._classic_active = False
        self._materialize_deferred_presentation()
        self._attach_classic_menu()
        for ctrl, shown in self._classic_visibility:
            ctrl.Show(shown)
        status = self.frame.GetStatusBar()
        if status:
            status.Show(self._classic_status)
        self._apply_winamp_switch_menus()
        self._sync_order_menu()
        self._sync_pane_checks()
        self._main_panel.Layout()
        self.frame.Layout()
        from quill.apps import player_first_task

        player_first_task._sync(self)
        focus = self._classic_focus_before
        if focus is not None and focus.IsShownOnScreen():
            focus.SetFocus()
        else:
            self._focus_deck()
        self._announce("Classic Keyboard Mode off. Normal layout restored.")

    def _classic_context(self) -> str:
        import wx

        focused = wx.Window.FindFocus()
        for context, (window, _control) in self._classic_windows.items():
            try:
                if focused is not None and (focused is window or window.IsDescendant(focused)):
                    return context
            except RuntimeError:
                continue
        return DECK

    def _focus_deck(self):
        if self._classic_active:
            self._remember_classic_focus()
            self.frame.Show()
            self.frame.Iconize(False)
            self.frame.Raise()
        super()._focus_deck()

    def _on_winamp_char_hook(self, event):
        if not self._classic_active:
            super()._on_winamp_char_hook(event)
            return
        import wx

        context = self._classic_context()
        key = event_key(event, wx)
        command = key_command(key, context)
        if context == LIBRARY and command is None:
            event.Skip()  # ordinary typing, Tab and list navigation belong to Library
            return
        if command:
            self._run_classic_mode(command.action, context)
            return
        if key in ("Tab", "Shift+Tab") and context == DECK or key == "Shift+Tab" and context == EQ:
            return
        # Native arrows in list, normal Winamp playback resolver elsewhere.
        super()._on_winamp_char_hook(event)
        if event.GetSkipped() and key:
            item = self._classic_menu_item(key, context)
            if item is not None:
                event.Skip(False)
                self._classic_dispatch_item(item, context)

    def _run_classic_mode(self, action: str, context: str):
        direct = {
            "restore": self._leave_classic,
            "deck": self._focus_deck,
            "playlist": lambda: self._toggle_classic_window(PLAYLIST),
            "equalizer": lambda: self._toggle_classic_window(EQ),
            "library": self._classic_open_library,
            "chapters": self._classic_chapters,
            "cycle": lambda: self._cycle_classic(context, 1),
            "cycle_back": lambda: self._cycle_classic(context, -1),
            "close_aux": lambda: self._close_classic_window(context),
            "menu": lambda: self._classic_popup_menu(context),
            "help": lambda: self._classic_help(context),
            "help_all": lambda: self._classic_help(context, all_contexts=True),
            "preferences": lambda: self._classic_open_preferences(context),
            "minimize": self._classic_minimize,
            "ontop": self._classic_ontop,
            "open_playlist": lambda: self._on_open_playlist(None),
            "save_playlist": lambda: self._on_save_playlist(None),
            "clear_playlist": self._on_playlist_clear,
            "first": lambda: self._play_playlist_end(first=True),
            "last": lambda: self._play_playlist_end(first=False),
            "undo": self._on_playlist_undo,
            "bookmark": lambda: self._on_add_bookmark(None),
            "select_all": self._on_playlist_select_all,
            "invert": self._invert_playlist_selection,
            "add_files": self._on_playlist_add_files,
            "add_folder": self._on_playlist_add_folder,
            "add_location": self._classic_add_location,
            "remove": self._on_playlist_remove,
            "crop": self._classic_crop,
            "remove_missing": self._classic_remove_missing,
            "reverse": self._classic_reverse,
            "top": lambda: self._select_playlist_rows(self._playlist_visible[:1]),
            "up": self._on_playlist_move_up,
            "down": self._on_playlist_move_down,
            "row_info": self._on_row_file_info,
            "eq_presets": self._classic_eq_presets,
            "eq_auto": self._classic_toggle_auto_presets,
        }
        if action in direct:
            direct[action]()
            if action == "eq_auto":
                self._classic_eq_update()
        elif action.startswith("eq_"):
            self._run_classic_action(action)
            self._classic_eq_update()

    def _on_toggle_playlist(self, event=None):
        if self._classic_active:
            self._toggle_classic_window(PLAYLIST)
        else:
            super()._on_toggle_playlist(event)

    def _on_toggle_effects(self, event=None):
        if self._classic_active:
            self._toggle_classic_window(EQ)
        else:
            super()._on_toggle_effects(event)

    def _on_toggle_tabs(self):
        if self._classic_active:
            self._classic_chapters()
        else:
            super()._on_toggle_tabs()

    def _go_to_bookmarks_list(self):
        if self._classic_active:
            self._classic_bookmarks()
        else:
            super()._go_to_bookmarks_list()

    def _set_playlist_shown(self, shown):
        if self._classic_active:
            if shown and PLAYLIST not in self._classic_windows:
                self._toggle_classic_window(PLAYLIST)
            elif not shown and PLAYLIST in self._classic_windows:
                self._close_classic_window(PLAYLIST)
        else:
            super()._set_playlist_shown(shown)

    def _show_tabs_for(self, page):
        if self._classic_active:
            self._announce("This full-page command is available after restoring the normal layout.")
        else:
            super()._show_tabs_for(page)

    def _on_toggle_compact(self, event):
        if self._classic_active:
            self._announce("Compact Mode is available after restoring the normal layout.")
        else:
            super()._on_toggle_compact(event)

    def _classic_open_preferences(self, context):
        self._remember_classic_focus()
        self._classic_preferences()
        if self._classic_active and context in self._classic_windows:
            self._focus_classic_window(context)

    def _on_open_library(self, event=None):
        if self._classic_active:
            self._classic_open_library()
        else:
            super()._on_open_library(event)

    def _classic_open_library(self):
        """Create the actual book catalog as a persistent independent Classic window."""
        import wx

        from quill.apps.player_playlist_view import create_library_dialog
        from quill.ui.dialog_contract import show_modeless_surface

        if LIBRARY in self._classic_windows:
            if self._classic_context() == LIBRARY:
                self._close_classic_window(LIBRARY)
            else:
                self._focus_classic_window(LIBRARY)
            return

        def play(book):
            # The user's explicit Play action is the only path to playback.
            self._close_classic_window(LIBRARY)
            self._open_librivox_book(book)

        dialog = create_library_dialog(
            self, modeless_play=play, modeless_close=lambda: self._close_classic_window(LIBRARY)
        )
        dialog._quill_classic_help = lambda: self._classic_help(LIBRARY, parent=dialog)
        self._classic_windows[LIBRARY] = (dialog, dialog._query)
        show_modeless_surface(dialog, "Book Library", announce=self._announce)
        dialog.Bind(wx.EVT_CHAR_HOOK, self._on_winamp_char_hook)
        dialog._query.SetFocus()

    def _classic_dispose(self):
        if not self._classic_active:
            return
        for context in tuple(self._classic_windows):
            self._close_classic_window(context, focus=False)
        self._classic_active = False
        self._attach_classic_menu()  # The normal close leaves the frame as the sole owner.

    def _classic_minimize(self):
        for window, _ in self._classic_windows.values():
            window.Iconize(True)
        self.frame.Iconize(True)

    def toggle_window_to_tray(self):
        if self._classic_active:
            for context in tuple(self._classic_windows):
                self._close_classic_window(context, focus=False)
        super().toggle_window_to_tray()

    def _go_to_playing_track(self):
        if self._classic_active and PLAYLIST not in self._classic_windows:
            self._toggle_classic_window(PLAYLIST)
        super()._go_to_playing_track()

    def _classic_ontop(self):
        import wx

        event = wx.CommandEvent(wx.EVT_MENU.typeId)
        event.SetInt(int(not bool(self.frame.GetWindowStyleFlag() & wx.STAY_ON_TOP)))
        self._on_toggle_ontop(event)

    def _toggle_classic_window(self, context):
        import wx

        from quill.ui.media.playlist_view import PlaylistView

        if context in self._classic_windows:
            if self._classic_context() == context:
                self._close_classic_window(context)
            else:
                self._focus_classic_window(context)
            return
        if context == PLAYLIST:
            window = wx.Frame(
                self.frame, title="Classic Playlist", size=self.frame.FromDIP((600, 310))
            )
        else:
            window = wx.Frame(
                self.frame, title="Classic Equalizer", size=self.frame.FromDIP((600, 310))
            )
        window.Bind(wx.EVT_CHAR_HOOK, self._on_winamp_char_hook)
        window.Bind(wx.EVT_CLOSE, lambda _e: self._close_classic_window(context))
        root = wx.BoxSizer(wx.VERTICAL)
        if context == PLAYLIST:
            control = PlaylistView(window)
            control.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda e: self._play_display_row(e.GetIndex()))
            control.Bind(wx.EVT_CONTEXT_MENU, self._on_playlist_context_menu)
            self._classic_main_playlist = self._playlist_view
            selected = self._selected_rows() or getattr(self, "_classic_deferred_selection", [])
            self._playlist_view = control
            self._refresh_playlist()
            if selected:
                self._select_playlist_rows(selected)
            elif self._playlist_visible:
                control.Focus(0)
                control.Select(0)
        else:
            root.Add(wx.StaticText(window, label="Equalizer readout:"), 0, wx.ALL, 5)
            control = wx.ListBox(window, name="Equalizer readout")
            control.SetHelpText(
                "F1 lists band keys; S opens presets. Tab lowers boost; Escape closes."
            )
            from quill.ui.accessible_names import set_accessible_name

            set_accessible_name(control, "Equalizer readout")
        root.Add(control, 1, wx.EXPAND | wx.ALL, 5)
        window.SetSizer(root)
        self._classic_windows[context] = (window, control)
        if context == EQ:
            self._classic_eq_update()
        self._focus_classic_window(context)

    def _remember_classic_focus(self):
        import wx

        source = self._classic_context()
        focused = wx.Window.FindFocus()
        if source in self._classic_windows and focused is not None:
            window, _control = self._classic_windows[source]
            try:
                if window.IsDescendant(focused) and focused.AcceptsFocusFromKeyboard():
                    self._classic_windows[source] = (window, focused)
            except RuntimeError:
                pass

    def _focus_classic_window(self, context):
        if context == DECK:
            self._focus_deck()
            return
        self._remember_classic_focus()
        window, control = self._classic_windows[context]
        window.Show()
        window.Iconize(False)
        window.Raise()
        control.SetFocus()

    def _close_classic_window(self, context, *, focus=True):
        if context == DECK:
            if focus:
                self._focus_deck()
            return
        entry = self._classic_windows.pop(context, None)
        if entry is not None:
            window, _control = entry
            if context == LIBRARY:
                window.retire()
            if context == PLAYLIST:
                selected = self._selected_rows()
                self._playlist_view = self._classic_main_playlist
                self._classic_main_playlist = None
                self._refresh_playlist()
                self._select_playlist_rows(selected)
                if self._playlist_view is not None:
                    self._playlist_view.Hide()
            window.Destroy()
        if focus:
            self._focus_deck()

    def _cycle_classic(self, context, delta):
        contexts = [DECK, *self._classic_windows]
        idx = contexts.index(context) if context in contexts else 0
        self._focus_classic_window(contexts[(idx + delta) % len(contexts)])

    def _play_payload(self, payload, title, *, autoplay):
        # Identical titles may be distinct tracks. The ordinary title subscriber
        # does not fire when its text stays the same.
        before = self._now_playing.GetValue()
        ok = super()._play_payload(payload, title, autoplay=autoplay)
        if ok and self._classic_sound_context() and before == title:
            try:
                self._sound_item_changed()
            except Exception:  # noqa: BLE001 - sound-memory failure must never break playback
                pass
        return ok

    def _classic_eq_update(self):
        if EQ in self._classic_windows:
            control = self._classic_windows[EQ][1]
            summary = self._dsp_panel.summary() + (
                " Automatic remembered sound on."
                if self._sound_auto_allowed()
                else " Automatic remembered sound off."
            )
            if control.GetCount():
                if control.GetString(0) != summary:
                    control.SetString(0, summary)
            else:
                control.Append(summary)
                control.SetSelection(0)

    def _classic_eq_presets(self):
        import wx

        from quill.ui.dialog_contract import show_modal_dialog

        preset = self._dsp_panel._preset
        parent = self._classic_windows.get(EQ, (self.frame, None))[0]
        dialog = wx.SingleChoiceDialog(
            parent, "Choose equalizer preset", "Equalizer Presets", preset.GetStrings()
        )
        try:
            dialog.SetSelection(max(0, preset.GetSelection()))
            if show_modal_dialog(dialog, "Equalizer Presets") == wx.ID_OK:
                preset.SetSelection(dialog.GetSelection())
                self._dsp_panel._on_preset(None)
                self._classic_eq_update()
        finally:
            dialog.Destroy()

    def _classic_chapters(self):
        handler = getattr(self, "_open_checked_chapters", None)
        if not callable(handler):
            self._announce("Checked Chapters is not available in this build.")
            return
        handler()

    def _classic_bookmarks(self):
        import wx

        from quill.apps.player_navigation_pages import ensure_bookmark_list
        from quill.ui.dialog_contract import show_modal_dialog

        ensure_bookmark_list(self)
        self._refresh_bookmarks()
        source = self._bookmarks_list
        choices = source.GetStrings()
        if not choices:
            self._announce("No bookmarks are available.")
            return
        dialog = wx.SingleChoiceDialog(self.frame, "Choose bookmark", "Classic Bookmarks", choices)
        try:
            if show_modal_dialog(dialog, "Classic Bookmarks") == wx.ID_OK:
                if choices != source.GetStrings():
                    self._announce("Bookmarks changed; open them again.")
                    return
                source.SetSelection(dialog.GetSelection())
                self._on_bookmark_activate(None)
        finally:
            dialog.Destroy()

    def _classic_startup_enabled(self):
        from quill.apps.player_transport import deck_pref

        return deck_pref("classic_startup") == "on"

    def _classic_prewarm(self):
        """Only light imports on the GUI idle queue; do not construct widgets."""
        if not self._classic_active:
            return
        from quill.core import settings_finder  # noqa: F401
        from quill.core.media import player_classic_commands  # noqa: F401
        from quill.ui.media import player_classic_guide  # noqa: F401

    def _materialize_deferred_presentation(self):
        if not self._classic_start_requested:
            return
        from quill.apps import player_first_task
        from quill.apps.player_navigation_pages import ensure_bookmark_list, ensure_chapter_tree

        ensure_chapter_tree(self)
        ensure_bookmark_list(self)
        self._refresh_chapters()
        self._refresh_bookmarks()
        root = self._main_panel.GetSizer()
        if getattr(self, "_playlist_view", None) is None:
            self._create_main_playlist(self._main_panel, root)
            from quill.apps.player_layout import PLAYLIST_SHOWN_KEY, pane_shown

            self._playlist_view.Show(pane_shown(PLAYLIST_SHOWN_KEY))
            self._refresh_playlist()
            self._select_playlist_rows(getattr(self, "_classic_deferred_selection", []))
        if getattr(self, "_first_task_line", None) is None:
            player_first_task.build(self, self._main_panel, root)
        if getattr(self, "_ai_text", None) is None:
            self._build_ai_line(self._main_panel, root)
        self._classic_start_requested = False
