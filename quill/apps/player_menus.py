"""QUILL Player's menu bar, built in one place.

Extracted from :mod:`quill.apps.player` under GATE-11 (extract, never
rebaseline) when the family's output-device row arrived and pushed that
module past its ceiling. The menu bar is the obvious seam: one question --
what is on the bar, and what does each row do -- and nothing else in the app
reads any of it.

A mixin rather than a function, for the same reason ``NoteCuesMixin`` is:
every row binds to the frame's own handlers, and a mixin keeps ``self``
meaning the app it has always meant.
"""

from __future__ import annotations

import wx

from quill.apps import player_lyrics, player_menus_listening
from quill.apps.player_preferences import open_preferences

__all__ = ["MediaPlayerMenuMixin"]


class MediaPlayerMenuMixin:
    """The menu bar for :class:`quill.apps.player.QuillMediaPlayerFrame`."""

    def _build_menu_bar(self) -> None:
        # The app's identity constants stay in quill.apps.player, which
        # imports THIS module -- so they are read at call time; a top-level
        # import back into it would be a cycle.
        from quill.apps.player import _BUILD, _REPO, _TITLE, _VERSION
        from quill.core.app_version import installed_version

        menu_bar = wx.MenuBar()

        # -- File (player.md section 5) ------------------------------------
        file_menu = wx.Menu()
        open_id, folder_id, location_id = (wx.NewIdRef() for _ in range(3))
        tray_id, exit_id = wx.NewIdRef(), wx.NewIdRef()
        daisy_id, library_id = wx.NewIdRef(), wx.NewIdRef()
        open_list_id, save_list_id, info_id = (wx.NewIdRef() for _ in range(3))
        file_menu.Append(open_id, "&Open File...\tCtrl+O")
        folder = file_menu.Append(folder_id, "Open &Folder as Book...\tShift+L")
        # Shift+L is Winamp's; Ctrl+Shift+O, this row's key before 1.0, still
        # opens it (rule 5: an alias, not a move).
        folder.AddExtraAccel(wx.AcceleratorEntry(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("O")))
        # Ctrl+L is Winamp's Open Location; the Book Library it used to open
        # moved to Alt+L, Winamp 5's Media Library key (player.md 4.1).
        file_menu.Append(location_id, "Open &Location...\tCtrl+L")
        file_menu.Append(daisy_id, "Open &DAISY Book...\tCtrl+Alt+D")
        file_menu.Append(library_id, "Boo&k Library...\tAlt+L")
        self._keep_menu_ids(self._add_audiobookshelf_item(file_menu))  # player_audiobookshelf
        file_menu.Append(open_list_id, "Open Pla&ylist...\tCtrl+Alt+O")
        file_menu.Append(save_list_id, "&Save Playlist...\tCtrl+S")
        file_menu.Append(info_id, "File &Info...\tAlt+3")
        from quill.apps.player_session import continue_session, forget_session

        continue_id, forget_id = wx.NewIdRef(), wx.NewIdRef()
        file_menu.Append(continue_id, "&Continue Listening\tCtrl+Shift+L")
        file_menu.Append(forget_id, "Forget Last Sessio&n\tCtrl+Alt+Shift+L")
        self.frame.Bind(wx.EVT_MENU, lambda _e: continue_session(self), id=continue_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: forget_session(self), id=forget_id)
        self._keep_menu_ids(continue_id, forget_id)
        bookmarks_menu = wx.Menu()
        export_bm_id, export_sync_id, import_sync_id = (wx.NewIdRef() for _ in range(3))
        bookmarks_menu.Append(export_bm_id, "Export &Bookmarks...\tCtrl+Alt+E")
        bookmarks_menu.Append(export_sync_id, "Export &Sync Bundle...\tCtrl+Alt+S")
        bookmarks_menu.Append(import_sync_id, "&Import Sync Bundle...\tCtrl+Alt+I")
        file_menu.AppendSubMenu(bookmarks_menu, "Book&marks && Sync")
        sync_menu = bookmarks_menu  # Import Bookmarks joins it, below
        file_menu.AppendSeparator()
        # Every QUILL app's settings in one file, for moving to a new computer: the
        # same rows and file as QuillVille's Tools menu and the other apps' File menus.
        from quill.ui.family_backup_commands import append_family_backup_rows

        append_family_backup_rows(
            self,
            file_menu,
            app_key="player",
            app_name=_TITLE,
            backup_label="Back &Up Family Settings...",
            restore_label="&Restore Family Settings...",
        )
        file_menu.AppendSeparator()
        # Ctrl+, is Preferences in every app in the family (qc.md X-01).
        prefs_id = wx.NewIdRef()
        file_menu.Append(prefs_id, "Pr&eferences...\tCtrl+,")
        self.frame.Bind(wx.EVT_MENU, lambda _e: open_preferences(self), id=prefs_id)
        self._keep_menu_ids(prefs_id)
        file_menu.Append(tray_id, "Minimize to &Tray\tCtrl+W")
        self._append_show_hide_key_item(file_menu, "player")
        file_menu.Append(exit_id, "E&xit\tCtrl+Q")
        menu_bar.Append(file_menu, "&File")
        self._keep_menu_ids(
            daisy_id, library_id, export_bm_id, export_sync_id, import_sync_id, location_id
        )
        self._keep_menu_ids(open_list_id, save_list_id, info_id)

        # The bar, in the order listeners reach for it (2026-12-23): File, then
        # View, as in Word and Notepad (rule 1); then Play, the most used; then
        # Bookmarks, the Playlist and Sound. Rows moved between menus keep their
        # keys -- people learn keys, not menus (rule 2) -- and the rare rows go
        # into a submenu rather than lengthening a menu (rule 9).

        # -- Play: the transport, with the Winamp keys on the rows ---------
        play_menu = wx.Menu()
        self._order_ids: dict[str, wx.WindowIDRef] = {}
        goto_id, back_id, prev_ch_id, next_ch_id = (wx.NewIdRef() for _ in range(4))
        for label, key, action, check in (
            ("&Play", "X", "play", ""),
            ("P&ause", "C", "pause", ""),
            ("&Stop", "V", "stop", ""),
            ("Stop After C&urrent", "Ctrl+V", "stop_after_current", "stop_after"),
            ("", "", "", ""),
            ("Previous Trac&k", "Z", "previous", ""),
            ("Ne&xt Track", "B", "next", ""),
            ("Previous C&hapter", "Ctrl+Alt+Left", "", ""),
            ("&Next Chapter", "Ctrl+Alt+Right", "", ""),
            ("", "", "", ""),
            ("&Go to Position...", "Ctrl+G", "", ""),
            # The place before Go to Position or a chapter jump, on the family's
            # Go Back key (FUX-01; player_jumps.py). Pressed again, it comes back.
            ("&Back to Where I Was", "Alt+Left", "", ""),
            ("&Jump to File...", "J", "jump_to_file", ""),
            ("", "", "", ""),
            # Winamp's keys: R is Repeat and S is Shuffle (winamp_classic_table.py).
            (self._repeat_label(), "R", "repeat", ""),
            ("Shu&ffle", "S", "shuffle", "shuffle"),
        ):
            if not label:
                play_menu.AppendSeparator()
                continue
            text = f"{label}\t{key}"
            row_id = {
                "Previous C&hapter": prev_ch_id,
                "&Next Chapter": next_ch_id,
                "&Go to Position...": goto_id,
                "&Back to Where I Was": back_id,
            }.get(label)
            if row_id is not None:  # bound with the other handlers, below
                play_menu.Append(row_id, text)
                continue
            row_id = wx.NewIdRef()
            if check:
                play_menu.AppendCheckItem(row_id, text)
                self._order_ids[check] = row_id
            else:
                play_menu.Append(row_id, text)
            if action == "repeat":
                self._order_ids["repeat"] = row_id
            self.frame.Bind(wx.EVT_MENU, lambda _e, a=action: self._run_winamp_action(a), id=row_id)
            self._keep_menu_ids(row_id)
        from quill.ui.media.checked_chapters_dialog import supported

        if supported():
            checked_id = wx.NewIdRef()
            play_menu.Append(checked_id, "Play Checke&d Chapters...\tCtrl+Alt+Shift+F5")
            self.frame.Bind(wx.EVT_MENU, lambda _e: self._open_checked_chapters(), id=checked_id)
            self._keep_menu_ids(checked_id)
        # Jump to Time (Ctrl+J, Winamp's key) opened the same window as Go to
        # Position, so it is that row's second key now rather than a second
        # row that does the same thing (rule 5: an alias, not a move).
        goto_item = play_menu.FindItemById(int(goto_id))
        if goto_item is not None:
            goto_item.AddExtraAccel(wx.AcceleratorEntry(wx.ACCEL_CTRL, ord("J")))
        # Sleep Timer, Time and Play Order, Play History (player_menus_listening).
        sleep_refs = player_menus_listening.append_play_rows(self, play_menu)
        play_menu.AppendSeparator()
        # The timed words of the playing file, from LRCLIB, only when asked
        # (quill.apps.player_lyrics). Ctrl+Alt+L is free here; Quill Radio,
        # which gives it to Resume Last Station on Launch, uses Ctrl+Alt+B.
        # The two AI recaps that shared its submenu are in the AI menu now
        # (quill.apps.player_ai), on the same keys (rule 5).
        lyrics_id = wx.NewIdRef()
        play_menu.Append(lyrics_id, "Ly&rics...\tCtrl+Alt+L")
        self.frame.Bind(wx.EVT_MENU, lambda _e: player_lyrics.open_lyrics(self), id=lyrics_id)
        self._keep_menu_ids(lyrics_id)
        player_menus_listening.append_share_row(self, play_menu)

        # -- Bookmarks (it was Navigation; the moves went to Play and View) ---
        bookmarks_nav = wx.Menu()
        add_bm_id, note_bm_id, edit_bm_id, copy_bm_id, focus_bm_id = (
            wx.NewIdRef() for _ in range(5)
        )
        next_bm_id, prev_bm_id = wx.NewIdRef(), wx.NewIdRef()
        bookmarks_nav.Append(add_bm_id, "Add &Bookmark\tCtrl+B")
        bookmarks_nav.Append(note_bm_id, "Add Bookmark with &Note...\tCtrl+Shift+B")
        # F2 and Shift+F2 are Next and Previous Bookmark in QUILL and QUILL
        # Lite too; nothing in the Player claimed them (FUX-14, 2026-11-23).
        bookmarks_nav.Append(next_bm_id, "Ne&xt Bookmark\tF2")
        bookmarks_nav.Append(prev_bm_id, "Pre&vious Bookmark\tShift+F2")
        bookmarks_nav.AppendSeparator()
        bookmarks_nav.Append(focus_bm_id, "Go to Book&marks List\tCtrl+Alt+M")
        bookmarks_nav.Append(edit_bm_id, "&Edit Bookmark Note...\tCtrl+Alt+N")
        bookmarks_nav.Append(copy_bm_id, "&Copy Bookmark to Clipboard\tCtrl+Shift+C")
        bookmarks_nav.AppendSeparator()
        self._keep_menu_ids(self._add_note_cue_menu_item(bookmarks_nav, wx))
        player_menus_listening.append_bookmark_rows(self, sync_menu, bookmarks_nav)

        # -- Sound ----------------------------------------------------------
        sound_menu = wx.Menu()
        louder_id, quieter_id, mute_id, effects_id, device_id = (wx.NewIdRef() for _ in range(5))
        sound_menu.Append(louder_id, "Volume &Up\tCtrl+Up")
        sound_menu.Append(quieter_id, "Volume &Down\tCtrl+Down")
        # Ctrl+M is Mute in QUILL Studio too (player.md 15, R2).
        sound_menu.Append(mute_id, "&Mute or Unmute\tCtrl+M")
        # The default volume (quill/core/media/default_volume.py): Ctrl+0 beside
        # Ctrl+Up and Ctrl+Down, free in all three players; Ctrl+Alt+Shift+Home
        # keeps the level (Quill Weather's "make this mine" key). No Deck key
        # answers either, so these rows are where they are heard.
        set_default_id, return_default_id = wx.NewIdRef(), wx.NewIdRef()
        sound_menu.Append(set_default_id, "Set Default V&olume\tCtrl+Alt+Shift+Home")
        sound_menu.Append(return_default_id, "&Return to Default Volume\tCtrl+0")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_set_default_volume(), id=set_default_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self._on_return_to_default_volume(), id=return_default_id
        )
        self._keep_menu_ids(set_default_id, return_default_id)
        # Speed, on QUILL Cast's and Quill Radio's keys and the family's Speed
        # Steps (player.md 7). Period and comma, Shift+Up and Shift+Down on the
        # Deck and Backspace there are in Help > Winamp Keys: punctuation and
        # bare editing keys are no menu accelerators.
        sound_menu.AppendSeparator()
        faster_id, slower_id, set_speed_id = (wx.NewIdRef() for _ in range(3))
        sound_menu.Append(faster_id, "&Faster\tCtrl+Shift+Up")
        sound_menu.Append(slower_id, "S&lower\tCtrl+Shift+Down")
        sound_menu.Append(set_speed_id, "Se&t Speed...\tCtrl+Alt+Shift+Up")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._speed_step(1), id=faster_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._speed_step(-1), id=slower_id)
        self.frame.Bind(wx.EVT_MENU, self._on_set_speed, id=set_speed_id)
        self._keep_menu_ids(faster_id, slower_id, set_speed_id)
        sound_menu.AppendSeparator()
        sound_menu.Append(effects_id, "&Equalizer and Effects\tAlt+G")
        # Which sound card the book plays out of. Ctrl+Shift+K is the chord
        # QUILL Cast already uses for the same command.
        sound_menu.Append(device_id, "Audio Output De&vice...\tCtrl+Shift+K")
        # Alt+Shift+M: the player's own sounds, as in every QUILL app.
        from quill.ui import app_sounds

        self._keep_menu_ids(app_sounds.append_menu_item(self, sound_menu))
        sound_menu.AppendSeparator()  # presets, balance and the EQ in words
        player_menus_listening.append_sound_rows(self, sound_menu)
        self._append_plugin_rows(sound_menu)  # Use Plugins, Plugin Chain, Get Plugins
        self._keep_menu_ids(louder_id, quieter_id, mute_id, effects_id, device_id)

        # -- Playlist (player.md 4.3): the everyday edits first --------------
        list_menu = wx.Menu()
        add_files_id, add_folder_id, remove_id = (wx.NewIdRef() for _ in range(3))
        up_id, down_id, shuffle_list_id, undo_id, clear_id = (wx.NewIdRef() for _ in range(5))
        position_id = wx.NewIdRef()
        mark_tracks_id = wx.NewIdRef()
        hidden_id = wx.NewIdRef()
        # Insert adds a directory in Winamp's playlist editor (and opens one
        # in its main window); there L adds files, and here Shift+Insert too.
        list_menu.Append(add_files_id, "&Add Files...\tShift+Insert")
        list_menu.Append(add_folder_id, "Add &Folder...\tInsert")
        list_menu.Append(mark_tracks_id, "&Mark Tracks...\tCtrl+Alt+Shift+T")
        list_menu.Append(remove_id, "&Remove from Playlist\tDelete")
        list_menu.Append(up_id, "Move &Up\tAlt+Up")
        list_menu.Append(down_id, "Move &Down\tAlt+Down")
        # Ctrl+J is Jump to Time here, so Move to Position takes the Shift+Alt form.
        list_menu.Append(position_id, "Move to &Position...\tCtrl+Alt+Shift+J")
        list_menu.Append(undo_id, "U&ndo\tCtrl+Z")
        list_menu.Append(clear_id, "&Clear Playlist\tCtrl+Shift+Delete")
        list_menu.AppendSeparator()
        relocation_ids = []
        for label, handler in (
            ("Relocate Missin&g Tracks...\tCtrl+Alt+Shift+O", self._on_relocate_tracks),
            ("Relocate Remembered Fi&les...\tCtrl+Alt+Shift+F", self._on_relocate_remembered),
        ):
            ref = wx.NewIdRef()
            list_menu.Append(ref, label)
            self.frame.Bind(wx.EVT_MENU, handler, id=ref)
            relocation_ids.append(ref)
        self._keep_menu_ids(*relocation_ids)
        list_menu.AppendSeparator()
        sort_menu = wx.Menu()
        sort_ids = []
        for number, (key, label) in enumerate(
            (
                ("title", "By &Title"),
                ("name", "By File &Name"),
                ("path", "By &Folder and File Name"),
            ),
            start=1,
        ):
            sort_id = wx.NewIdRef()
            sort_menu.Append(sort_id, f"{label}\tCtrl+Shift+{number}")
            self.frame.Bind(wx.EVT_MENU, lambda _e, k=key: self._on_playlist_sort(k), id=sort_id)
            sort_ids.append(sort_id)
        list_menu.AppendSubMenu(sort_menu, "&Sort")
        list_menu.Append(shuffle_list_id, "Randomise &Order\tCtrl+Shift+R")
        # How the list is shown: rarely changed, so one submenu (rule 9). The
        # same view keys as the Lineups window (quill/ui/lineups/menus.py).
        views_menu = wx.Menu()
        views_menu.Append(hidden_id, "Show or Hide &Hidden Items\tCtrl+Shift+H")
        view_ids = []
        for label, handler in (
            ("&Item Display Name...\tCtrl+Shift+F2", self._on_playlist_display_name),
            ("Sa&ve View...\tCtrl+Alt+Shift+S", self._on_playlist_save_view),
            ("S&witch View...\tCtrl+Alt+Shift+V", self._on_playlist_switch_view),
            ("R&eset View\tCtrl+Alt+Shift+N", self._on_playlist_reset_view),
        ):
            ref = wx.NewIdRef()
            views_menu.Append(ref, label)
            self.frame.Bind(wx.EVT_MENU, handler, id=ref)
            view_ids.append(ref)
        list_menu.AppendSubMenu(views_menu, "&Views")
        self._keep_menu_ids(*view_ids)
        self._keep_menu_ids(
            add_files_id,
            add_folder_id,
            remove_id,
            up_id,
            down_id,
            position_id,
            mark_tracks_id,
            hidden_id,
            *sort_ids,
        )
        self._keep_menu_ids(shuffle_list_id, undo_id, clear_id)

        # -- View: what the window shows, then where focus goes --------------
        view_menu = wx.Menu()
        compact_id, magical_id, ontop_id, mini_id = (wx.NewIdRef() for _ in range(4))
        playlist_id, time_id, tabs_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        focus_deck_id, read_status_id, review_field_id = (wx.NewIdRef() for _ in range(3))
        # The window opens minimal: the Deck and the transport. The
        # Playlist and the tabs are a key away and stay as you leave them
        # (quill.apps.player_layout).
        view_menu.AppendCheckItem(playlist_id, "Pla&ylist\tAlt+E").Check(
            bool(getattr(self, "_playlist_view", None) is None or self._playlist_view.IsShown())
        )
        view_menu.AppendCheckItem(
            tabs_id, "&Tabs (Chapters, Bookmarks and Audio)\tCtrl+Alt+T"
        ).Check(bool(getattr(self, "_notebook", None) is None or self._notebook.IsShown()))
        view_menu.Append(time_id, "&Elapsed or Remaining Time\tT")
        view_menu.Append(mini_id, "Mini &Player\tCtrl+Shift+M")
        view_menu.AppendSeparator()
        classic_id = wx.NewIdRef()
        view_menu.Append(classic_id, "Classic &Keyboard Mode\tCtrl+Alt+Shift+F6")
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_classic, id=classic_id)
        self._keep_menu_ids(classic_id)
        view_menu.AppendCheckItem(compact_id, "&Compact Mode\tCtrl+Alt+K")
        view_menu.AppendCheckItem(magical_id, "&Magical Mode\tCtrl+Shift+G")
        view_menu.AppendCheckItem(ontop_id, "Always &on Top\tCtrl+Shift+T")
        view_menu.AppendSeparator()
        # The Deck is the player now, so the key that went to the player
        # controls goes to it; the transport buttons follow it in Tab order.
        view_menu.Append(focus_deck_id, "Go to the &Deck\tCtrl+Alt+P")
        view_menu.Append(review_field_id, "Review Status &Field\tF6")
        view_menu.Append(read_status_id, "&Read Status Bar\tShift+F6")
        # The braille status line, on the display now (quill.apps.player_speech).
        braille_line_id = wx.NewIdRef()
        view_menu.Append(braille_line_id, "&Braille Status Line\tCtrl+F6")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._braille_status_now(), id=braille_line_id)
        self._keep_menu_ids(braille_line_id)
        self.frame.Bind(wx.EVT_MENU, self._on_open_mini_player, id=mini_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_compact, id=compact_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_magical, id=magical_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_ontop, id=ontop_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_toggle_tabs(), id=tabs_id)
        self._playlist_toggle_id = playlist_id
        self._tabs_toggle_id = tabs_id
        # Preferences drives the same three rows and keeps their check marks true.
        self._view_toggle_ids = {"compact": compact_id, "magical": magical_id, "on_top": ontop_id}
        self._keep_menu_ids(
            *sleep_refs,
            compact_id,
            magical_id,
            ontop_id,
            mini_id,
            playlist_id,
            tabs_id,
            time_id,
            read_status_id,
            review_field_id,
            note_bm_id,
            edit_bm_id,
            copy_bm_id,
            next_bm_id,
            prev_bm_id,
            goto_id,
            back_id,
            prev_ch_id,
            next_ch_id,
        )
        menu_bar.Append(view_menu, "&View")
        menu_bar.Append(play_menu, "&Play")
        # B: the Volume boost checkbox gave its letter up for this (GATE-15).
        menu_bar.Append(bookmarks_nav, "&Bookmarks")
        menu_bar.Append(list_menu, "Pla&ylist")
        menu_bar.Append(sound_menu, "&Sound")

        for item_id, handler in (
            (open_id, self._on_open_file),
            (folder_id, self._on_open_folder),
            (location_id, self._on_open_location),
            (daisy_id, self._on_open_daisy),
            (library_id, self._on_open_library),
            (open_list_id, self._on_open_playlist),
            (save_list_id, self._on_save_playlist),
            (info_id, self._on_file_info),
            (export_bm_id, self._on_export_bookmarks),
            (export_sync_id, self._on_export_sync),
            (import_sync_id, self._on_import_sync),
            (tray_id, lambda _e: self.toggle_window_to_tray()),
            (exit_id, lambda _e: self._exit_application()),
            (louder_id, lambda _e: self._winamp_volume(up=True)),
            (quieter_id, lambda _e: self._winamp_volume(up=False)),
            (mute_id, lambda _e: self._player.toggle_mute()),
            (effects_id, self._on_toggle_effects),
            (device_id, lambda _e: self._choose_output_device()),
            (add_files_id, self._on_playlist_add_files),
            (add_folder_id, self._on_playlist_add_folder),
            (mark_tracks_id, self._on_mark_tracks),
            (remove_id, self._on_playlist_remove),
            (up_id, self._on_playlist_move_up),
            (down_id, self._on_playlist_move_down),
            (position_id, self._on_playlist_move_position),
            (hidden_id, self._on_playlist_toggle_hidden),
            (shuffle_list_id, self._on_playlist_randomise),
            (undo_id, self._on_playlist_undo),
            (clear_id, self._on_playlist_clear),
            (goto_id, self._on_go_to_position),
            (back_id, self._on_back_to_where_i_was),
            (prev_ch_id, lambda _e: self._deck_chapter(-1)),
            (next_ch_id, lambda _e: self._deck_chapter(1)),
            (add_bm_id, self._on_add_bookmark),
            (note_bm_id, self._on_add_bookmark_note),
            (edit_bm_id, self._on_edit_bookmark),
            (copy_bm_id, self._on_copy_bookmark),
            (focus_bm_id, lambda _e: self._go_to_bookmarks_list()),
            (next_bm_id, lambda _e: self._step_bookmark(1)),
            (prev_bm_id, lambda _e: self._step_bookmark(-1)),
            (focus_deck_id, lambda _e: self._focus_deck()),
            (review_field_id, lambda _e: self._review_next_field()),
            (read_status_id, lambda _e: self._read_status_bar()),
            (playlist_id, self._on_toggle_playlist),
            (time_id, lambda _e: self._winamp_toggle_time()),
        ):
            self.frame.Bind(wx.EVT_MENU, handler, id=item_id)

        # Ask, Which AI, Choose Your AI and the accounts (codex.md Phase 3).
        # A&I, not &AI: Alt+A is Play/Pause's button in the main window.
        self._append_app_ai_menu(menu_bar, "A&I")

        help_menu = wx.Menu()
        updates_id, about_id, keys_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        help_menu.Append(updates_id, "Check for &Updates...\tCtrl+Alt+U")
        from quill.ui.menu_palette import append_palette_row

        append_palette_row(self, help_menu)  # qc.md X-01
        # The whole key map, made from the map itself so it cannot drift.
        help_menu.Append(keys_id, "Winamp &Keys...\tCtrl+F1")
        self.frame.Bind(wx.EVT_MENU, self._on_winamp_keys, id=keys_id)
        # The one-page card of the keys used most, beside the whole map (#2217).
        # C, not K: Winamp Keys has K.
        from quill.ui.key_card import append_key_card_row

        card = "Key &Card\tAlt+Shift+/"
        append_key_card_row(self, help_menu, card, standalone_folder="player", app_name=_TITLE)
        # Every app in the family answers the same question the same way:
        # one item, one key, one form that reaches a person who can reply.
        from quill.ui.support_menu import append_get_help_item

        append_get_help_item(
            self,
            help_menu,
            wx,
            source_app=_TITLE,
            app_version=installed_version(_VERSION, build=_BUILD),
            app_key="player",
        )
        from quill.ui.whats_new import append_changelog_item, append_whats_new_item

        append_whats_new_item(self, help_menu, "player", _TITLE)  # this version's notes
        append_changelog_item(self, help_menu, "player", _TITLE)  # every version's
        # Activity and Repeat Last Result (qc.md F-10, FUX-04): an exported
        # file's result is kept with Open Folder; these are the way back to it.
        activity_id, repeat_id = wx.NewIdRef(), wx.NewIdRef()
        help_menu.Append(activity_id, self._menu_label("Activit&y...", "app.activity"))
        help_menu.Append(
            repeat_id, self._menu_label("Re&peat Last Result", "app.repeat_last_result")
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_activity(), id=activity_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.repeat_last_result(), id=repeat_id)
        # Stable, Beta or Dev (plan 7.5): the shared window, after the letters
        # above are taken so it picks a free one.
        from quill.apps import release_channel_menu

        self._keep_menu_ids(release_channel_menu.append(self, help_menu, "player", updates_id))
        help_menu.Append(about_id, "&About QUILL Player\tCtrl+Alt+A")
        self.frame.Bind(
            wx.EVT_MENU,
            lambda _e: self.check_for_app_updates(
                repo_slug=_REPO,
                current_version=installed_version(_VERSION, build=_BUILD),
                app_key="player",
            ),
            id=updates_id,
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._show_about(), id=about_id)
        menu_bar.Append(help_menu, "&Help")

        self._windows.install(self.frame, menu_bar)
        self.frame.SetMenuBar(menu_bar)
        self._windows.register(self.frame, _TITLE)
        self._keep_menu_ids(
            open_id,
            folder_id,
            tray_id,
            exit_id,
            add_bm_id,
            focus_bm_id,
            focus_deck_id,
            updates_id,
            activity_id,
            repeat_id,
            about_id,
            keys_id,
        )
        self._sync_order_menu()
        # Preferences > Winamp Keys can move Undo and Add Bookmark to other keys.
        self._switch_menu_ids = {"undo": undo_id, "add_bookmark": add_bm_id}
        getattr(self, "_apply_winamp_switch_menus", lambda: None)()

    # -- the play order's rows show their state -----------------------------

    def _repeat_label(self) -> str:
        words = {"off": "off", "all": "all", "one": "this track"}
        queue = getattr(self, "_queue", None)
        mode = queue.repeat if queue is not None else self._order_prefs()[1]
        return f"R&epeat: {words.get(mode, 'off')}"

    def _sync_order_menu(self) -> None:
        """Shuffle and Stop After Current show their check; Repeat says its mode."""
        bar = self.frame.GetMenuBar() or getattr(self, "_classic_menu", None)
        ids = getattr(self, "_order_ids", {})
        if bar is None or not ids:
            return
        queue = self._play_queue()
        bar.Check(int(ids["shuffle"]), bool(queue.shuffle))
        bar.Check(int(ids["stop_after"]), bool(queue.stop_after_current))
        bar.SetLabel(int(ids["repeat"]), f"{self._repeat_label()}\tR")

    # -- About ------------------------------------------------------------
    #
    # Moved here with the bar it hangs off, under GATE-11: the Help menu's
    # own row, and nothing else in the app reads it.

    def _show_about(self) -> None:
        from quill.apps.player import _BUILD, _TITLE, _VERSION
        from quill.core.app_version import describe_version
        from quill.ui.about_notices import show_app_about

        show_app_about(
            self,
            f"{_TITLE} {describe_version(_VERSION, build=_BUILD)}\n\n"
            "The accessible QUILL player: music, audiobooks and audio with the Winamp "
            "keys, a playlist, chapter navigation, resume, bookmarks, and precise Go "
            "to Position -- offline, keyboard- and screen-reader-first.\n\n"
            "Support: support@community-access.org",
            app="player",
            app_name=_TITLE,
        )
