"""QUILL Player's menu bar, built in one place.

Extracted from :mod:`quill.apps.player` under GATE-11 (extract, never
rebaseline) when the family's output-device row arrived and pushed that
module past its ceiling. The menu bar is the obvious seam: one question --
what is on the bar, and what does each row do -- and nothing else in the app
reads any of it.

A mixin rather than a function, for the same reason ``MediaListenMixin`` and
``NoteCuesMixin`` are: every row binds to the frame's own handlers, and a
mixin keeps ``self`` meaning the app it has always meant.
"""

from __future__ import annotations

import wx

from quill.apps import player_lyrics
from quill.apps.player_preferences import open_preferences
from quill.apps.player_scribe import PlayerScribeMixin

__all__ = ["MediaPlayerMenuMixin"]


class MediaPlayerMenuMixin(PlayerScribeMixin):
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
        # Shift+L is Winamp's; Ctrl+Shift+O, this row's key before 2.0, still
        # opens it (rule 5: an alias, not a move).
        folder.AddExtraAccel(wx.AcceleratorEntry(wx.ACCEL_CTRL | wx.ACCEL_SHIFT, ord("O")))
        # Ctrl+L is Winamp's Open Location; the Book Library it used to open
        # moved to Alt+L, Winamp 5's Media Library key (player.md 4.1).
        file_menu.Append(location_id, "Open &Location...\tCtrl+L")
        file_menu.Append(daisy_id, "Open &DAISY Book...\tCtrl+Alt+D")
        file_menu.Append(library_id, "Boo&k Library...\tAlt+L")
        self._library_menu(file_menu)
        file_menu.Append(open_list_id, "Open Pla&ylist...\tCtrl+Alt+O")
        file_menu.Append(save_list_id, "&Save Playlist...\tCtrl+S")
        # Up Next as a file both ways (player.md 10.7): the Playlist's own
        # Ctrl+Alt+O with Shift added, and its partner on S, both free here.
        load_up_next_id, save_up_next_id = wx.NewIdRef(), wx.NewIdRef()
        file_menu.Append(load_up_next_id, "Lo&ad Playlist into Up Next...\tCtrl+Alt+Shift+O")
        file_menu.Append(save_up_next_id, "Save Up &Next as Playlist...\tCtrl+Alt+Shift+S")
        self.frame.Bind(wx.EVT_MENU, self._on_load_into_up_next, id=load_up_next_id)
        self.frame.Bind(wx.EVT_MENU, self._on_save_up_next, id=save_up_next_id)
        self._keep_menu_ids(load_up_next_id, save_up_next_id)
        file_menu.Append(info_id, "File &Info...\tAlt+3")
        edit_tags_id = wx.NewIdRef()
        file_menu.Append(edit_tags_id, "Edit Selected Ta&gs...\tCtrl+Shift+E")
        self.frame.Bind(wx.EVT_MENU, self._on_edit_selected_tags, id=edit_tags_id)
        self._keep_menu_ids(edit_tags_id)
        self._clip_menu(file_menu)
        # Scribe for Documents (PRD 8.3): a document as a book to listen to,
        # and the family's shared rows, on the keys they have in every app.
        listen_id = wx.NewIdRef()
        file_menu.Append(
            listen_id, "Listen to a Doc&ument with Scribe for Documents...\tAlt+Shift+F6"
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.scribe_listen(), id=listen_id)
        from quill.ui.scribe_app_host import append_scribe_submenu

        self._keep_menu_ids(
            listen_id, *append_scribe_submenu(self, file_menu, wx, title="Scri&be for Documents")
        )
        bookmarks_menu = wx.Menu()
        export_bm_id, export_sync_id, import_sync_id = (wx.NewIdRef() for _ in range(3))
        bookmarks_menu.Append(export_bm_id, "Export &Bookmarks...\tCtrl+Alt+E")
        bookmarks_menu.Append(export_sync_id, "Export &Sync Bundle...\tCtrl+Alt+S")
        bookmarks_menu.Append(import_sync_id, "&Import Sync Bundle...\tCtrl+Alt+I")
        file_menu.AppendSubMenu(bookmarks_menu, "Book&marks && Sync")
        file_menu.AppendSeparator()
        # Ctrl+, is Preferences in every app in the family (qc.md X-01).
        prefs_id = wx.NewIdRef()
        prefs = file_menu.Append(prefs_id, "Pr&eferences...\tCtrl+,")
        prefs.AddExtraAccel(wx.AcceleratorEntry(wx.ACCEL_CTRL, ord("P")))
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

        # -- Play: the transport, with the Winamp keys on the rows ---------
        play_menu = wx.Menu()
        self._order_ids: dict[str, wx.WindowIDRef] = {}
        for label, key, action, check in (
            ("&Play", "X", "play", ""),
            ("P&ause", "C", "pause", ""),
            ("&Stop", "V", "stop", ""),
            ("Stop &with Fade", "Shift+V", "stop_fade", ""),
            ("Stop After C&urrent", "Ctrl+V", "stop_after_current", "stop_after"),
            ("Previous Trac&k", "Z", "previous", ""),
            ("Ne&xt Track", "B", "next", ""),
            ("&Jump to File...", "J", "jump_to_file", ""),
            ("Jump to T&ime...", "Ctrl+J", "jump_to_time", ""),
            ("Shu&ffle", "R", "shuffle", "shuffle"),
            (self._repeat_label(), "S", "repeat", ""),
        ):
            row_id = wx.NewIdRef()
            text = f"{label}\t{key}"
            if check:
                play_menu.AppendCheckItem(row_id, text)
                self._order_ids[check] = row_id
            else:
                play_menu.Append(row_id, text)
            if action == "repeat":
                self._order_ids["repeat"] = row_id
            self.frame.Bind(wx.EVT_MENU, lambda _e, a=action: self._run_winamp_action(a), id=row_id)
            self._keep_menu_ids(row_id)
        sleep_menu = wx.Menu()
        sleep_refs = []
        self._sleep_minutes_by_id: dict[int, int] = {}
        for minutes, label in (
            (0, "&Off"),
            (15, "&15 minutes"),
            (30, "&30 minutes"),
            (60, "6&0 minutes"),
            (-1, "End of &Chapter"),
        ):
            sid = wx.NewIdRef()
            sleep_refs.append(sid)
            item = sleep_menu.AppendRadioItem(sid, label)
            if minutes == 0:
                item.Check(True)
            self._sleep_minutes_by_id[int(sid)] = minutes
            self.frame.Bind(wx.EVT_MENU, self._on_set_sleep, id=sid)
        play_menu.AppendSubMenu(sleep_menu, "Sleep &Timer")
        play_menu.AppendSeparator()
        self._keep_menu_ids(self._add_note_cue_menu_item(play_menu, wx))
        voice_id, listen_id = wx.NewIdRef(), wx.NewIdRef()
        # The two recaps keep their labels and keys (rule 5); they have command
        # ids and run on the AI in use (quill.apps.player_ai).
        self._append_player_recap_rows(play_menu)
        play_menu.AppendSeparator()
        self._listen_menu_item = play_menu.AppendCheckItem(
            listen_id, "&Listen for a Command\tCtrl+Shift+L"
        )
        play_menu.Append(voice_id, "Type a &Voice Command...\tCtrl+Shift+V")
        # The timed words of the playing file, from LRCLIB, only when asked
        # (quill.apps.player_lyrics). Ctrl+Alt+L is free here; Quill Radio,
        # which gives it to Resume Last Station on Launch, uses Ctrl+Alt+B.
        lyrics_id = wx.NewIdRef()
        play_menu.Append(lyrics_id, "L&yrics...\tCtrl+Alt+L")
        self.frame.Bind(wx.EVT_MENU, lambda _e: player_lyrics.open_lyrics(self), id=lyrics_id)
        self.frame.Bind(wx.EVT_MENU, self._on_listen_command, id=listen_id)
        self.frame.Bind(wx.EVT_MENU, self._on_voice_command, id=voice_id)
        self._keep_menu_ids(voice_id, listen_id, lyrics_id)
        menu_bar.Append(play_menu, "&Play")

        # -- Sound ----------------------------------------------------------
        sound_menu = wx.Menu()
        louder_id, quieter_id, mute_id, effects_id, device_id = (wx.NewIdRef() for _ in range(5))
        sound_menu.Append(louder_id, "Volume &Up\tCtrl+Up")
        sound_menu.Append(quieter_id, "Volume &Down\tCtrl+Down")
        # Ctrl+M is Mute in QUILL Studio too (player.md 15, R2).
        sound_menu.Append(mute_id, "&Mute or Unmute\tCtrl+M")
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
        self._sound_menu(sound_menu)
        self._effect_commands(sound_menu)
        self._music_menus(sound_menu)
        sound_menu.AppendSeparator()
        sound_menu.Append(effects_id, "&Equalizer and Effects\tAlt+G")
        # Which sound card the book plays out of. Ctrl+Shift+K is the chord
        # QUILL Cast already uses for the same command.
        sound_menu.Append(device_id, "Audio Output De&vice...\tCtrl+Shift+K")
        # Alt+Shift+M: the player's own sounds, as in every QUILL app.
        from quill.ui import app_sounds

        self._keep_menu_ids(app_sounds.append_menu_item(self, sound_menu))
        menu_bar.Append(sound_menu, "&Sound")
        self._keep_menu_ids(louder_id, quieter_id, mute_id, effects_id, device_id)

        # -- Playlist (player.md 4.3 and 10) ----------------------------------
        # Every row acts on whichever list was last used, the Playlist or Up
        # Next (player_list_edit.py). Cut and the two Pastes are on each list's
        # row menu instead: Ctrl+V and Ctrl+Shift+V are already on this bar.
        list_menu = wx.Menu()
        add_files_id, add_folder_id, remove_id = (wx.NewIdRef() for _ in range(3))
        up_id, down_id, shuffle_list_id, undo_id, clear_id = (wx.NewIdRef() for _ in range(5))
        queue_id, next_id, redo_id, clear_next_id = (wx.NewIdRef() for _ in range(4))
        list_menu.Append(add_files_id, "&Add Files...\tInsert")
        list_menu.Append(add_folder_id, "Add &Folder...\tShift+Insert")
        list_menu.Append(remove_id, "&Remove\tDelete")
        list_menu.AppendSeparator()
        list_menu.Append(queue_id, "&Queue\tQ")
        list_menu.Append(next_id, "&Play Next\tShift+Q")
        list_menu.AppendSeparator()
        list_menu.Append(up_id, "Move &Up\tAlt+Up")
        list_menu.Append(down_id, "Move &Down\tAlt+Down")
        move_menu = wx.Menu()
        move_rows = (
            ("&Up 10 Places\tAlt+PgUp", lambda: self._move_by(-10)),
            ("&Down 10 Places\tAlt+PgDn", lambda: self._move_by(10)),
            ("To the &Top\tAlt+Home", lambda: self._move_to_end(top=True)),
            ("To the &Bottom\tAlt+End", lambda: self._move_to_end(top=False)),
            ("&Move To...\tM", self._on_move_to),
            ("&Pick Up to Move\tShift+M", self._on_grab),
            # Ctrl+Shift+Up and Down are speed (R3); see player_list_edit.py.
            ("To Up &Next\tCtrl+Shift+Right", self._on_move_to_up_next),
            ("To the Pl&aylist\tCtrl+Shift+Left", self._on_move_to_playlist),
        )
        move_ids = []
        for label, handler in move_rows:
            move_id = wx.NewIdRef()
            move_menu.Append(move_id, label)
            self.frame.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), id=move_id)
            move_ids.append(move_id)
        list_menu.AppendSubMenu(move_menu, "Mo&ve")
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
        list_menu.AppendSeparator()
        list_menu.Append(undo_id, "U&ndo\tCtrl+Z")
        list_menu.Append(redo_id, "R&edo\tCtrl+Y")
        list_menu.AppendSeparator()
        list_menu.Append(clear_id, "&Clear Playlist\tCtrl+Shift+Delete")
        list_menu.Append(clear_next_id, "Clear Up Ne&xt\tAlt+Shift+Delete")
        menu_bar.Append(list_menu, "Pla&ylist")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._queue_selection(play_next=False), id=queue_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._queue_selection(play_next=True), id=next_id)
        self.frame.Bind(wx.EVT_MENU, self._on_list_redo, id=redo_id)
        self.frame.Bind(wx.EVT_MENU, self._on_clear_up_next, id=clear_next_id)
        self._keep_menu_ids(add_files_id, add_folder_id, remove_id, up_id, down_id, *sort_ids)
        self._keep_menu_ids(shuffle_list_id, undo_id, clear_id, *move_ids)
        self._keep_menu_ids(queue_id, next_id, redo_id, clear_next_id)

        # -- Navigation -----------------------------------------------------
        nav_menu = wx.Menu()
        (
            add_bm_id,
            note_bm_id,
            edit_bm_id,
            copy_bm_id,
            focus_bm_id,
            focus_deck_id,
            read_status_id,
            review_field_id,
        ) = (wx.NewIdRef() for _ in range(8))
        next_bm_id, prev_bm_id = wx.NewIdRef(), wx.NewIdRef()
        goto_id, back_id, prev_ch_id, next_ch_id = (wx.NewIdRef() for _ in range(4))
        nav_menu.Append(goto_id, "&Go to Position...\tCtrl+G")
        # The place before Go to Position or a chapter jump, on the family's Go
        # Back key (FUX-01; player_jumps.py). Pressed again, it comes back.
        nav_menu.Append(back_id, "Bac&k to Where I Was\tAlt+Left")
        # QUILL Cast's chapter keys (player.md 3.2).
        nav_menu.Append(prev_ch_id, "Previous C&hapter\tCtrl+Alt+Left")
        nav_menu.Append(next_ch_id, "Nex&t Chapter\tCtrl+Alt+Right")
        nav_menu.AppendSeparator()
        self._navigation_rows(nav_menu)
        self._chapter_menu(nav_menu)
        nav_menu.AppendSeparator()
        nav_menu.Append(add_bm_id, "Add &Bookmark\tCtrl+B")
        nav_menu.Append(note_bm_id, "Add Bookmark with &Note...\tCtrl+Shift+B")
        nav_menu.Append(edit_bm_id, "&Edit Bookmark Note...\tCtrl+Alt+N")
        nav_menu.Append(copy_bm_id, "&Copy Bookmark to Clipboard\tCtrl+Shift+C")
        nav_menu.Append(focus_bm_id, "Go to Book&marks List\tCtrl+Alt+M")
        # F2 and Shift+F2 are Next and Previous Bookmark in QUILL and QUILL
        # Lite too; nothing in the Player claimed them (FUX-14, 2026-11-23).
        nav_menu.Append(next_bm_id, "Ne&xt Bookmark\tF2")
        nav_menu.Append(prev_bm_id, "Pre&vious Bookmark\tShift+F2")
        nav_menu.AppendSeparator()
        # The Deck is the player now, so the key that went to the player
        # controls goes to it; the transport buttons follow it in Tab order.
        nav_menu.Append(focus_deck_id, "Go to the &Deck\tCtrl+Alt+P")
        # Ctrl+Shift+Q, the queue's key in QUILL Cast and Quill Studio (rule 2).
        # Not Alt+U, the plan's first idea: the Deck's Mute button holds U.
        up_next_id = wx.NewIdRef()
        nav_menu.Append(up_next_id, "Go to &Up Next\tCtrl+Shift+Q")
        self.frame.Bind(wx.EVT_MENU, self._on_go_to_up_next, id=up_next_id)
        self._keep_menu_ids(up_next_id)
        nav_menu.Append(review_field_id, "Review Status &Field\tF6")
        nav_menu.Append(read_status_id, "&Read Status Bar\tShift+F6")
        menu_bar.Append(nav_menu, "&Navigation")

        # -- View -------------------------------------------------------------
        view_menu = wx.Menu()
        compact_id, magical_id, ontop_id, mini_id = (wx.NewIdRef() for _ in range(4))
        playlist_id, time_id = wx.NewIdRef(), wx.NewIdRef()
        view_menu.AppendCheckItem(playlist_id, "Pla&ylist\tAlt+E").Check(
            bool(getattr(self, "_playlist_view", None) is None or self._playlist_view.IsShown())
        )
        view_menu.Append(time_id, "&Elapsed or Remaining Time\tT")
        view_menu.Append(mini_id, "Mini &Player\tCtrl+Shift+M")
        view_menu.AppendCheckItem(compact_id, "&Compact Mode\tCtrl+Alt+K")
        view_menu.AppendCheckItem(magical_id, "&Magical Mode\tCtrl+Shift+G")
        view_menu.AppendCheckItem(ontop_id, "Always on &Top\tCtrl+Alt+Shift+T")
        self.frame.Bind(wx.EVT_MENU, self._on_open_mini_player, id=mini_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_compact, id=compact_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_magical, id=magical_id)
        self.frame.Bind(wx.EVT_MENU, self._on_toggle_ontop, id=ontop_id)
        menu_bar.Append(view_menu, "&View")
        self._plugins_menu_index = menu_bar.GetMenuCount()
        menu_bar.Append(self._build_plugins_menu(), "Plugins (&J)")
        self._playlist_toggle_id = playlist_id
        # Preferences drives the same three rows and keeps their check marks true.
        self._view_toggle_ids = {"compact": compact_id, "magical": magical_id, "on_top": ontop_id}
        self._keep_menu_ids(
            *sleep_refs,
            compact_id,
            magical_id,
            ontop_id,
            mini_id,
            playlist_id,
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
            (remove_id, self._on_list_remove),
            (up_id, self._on_playlist_move_up),
            (down_id, self._on_playlist_move_down),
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
            (focus_bm_id, lambda _e: self._show_page(1)),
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
        from quill.ui.media.player_commands import open_palette
        from quill.ui.menu_palette import append_palette_row

        append_palette_row(self, help_menu, opener=open_palette)  # qc.md X-01
        # The whole key map, made from the map itself so it cannot drift.
        help_menu.Append(keys_id, "Winamp &Keys...\tCtrl+F1")
        self.frame.Bind(wx.EVT_MENU, self._on_winamp_keys, id=keys_id)
        # Every app in the family answers the same question the same way:
        # one item, one key, one form that reaches a person who can reply.
        from quill.ui.support_menu import append_get_help_item

        append_get_help_item(self, help_menu, wx, source_app=_TITLE, app_version=_VERSION)
        from quill.ui.whats_new import append_whats_new_item

        append_whats_new_item(self, help_menu, "player", _TITLE)  # the changelog
        # Activity and Repeat Last Result (qc.md F-10, FUX-04): an exported
        # file's result is kept with Open Folder; these are the way back to it.
        activity_id, repeat_id = wx.NewIdRef(), wx.NewIdRef()
        help_menu.Append(activity_id, self._menu_label("Activit&y...", "app.activity"))
        help_menu.Append(
            repeat_id, self._menu_label("Re&peat Last Result", "app.repeat_last_result")
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_activity(), id=activity_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.repeat_last_result(), id=repeat_id)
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

    # -- the play order's rows show their state -----------------------------

    def _repeat_label(self) -> str:
        words = {"off": "off", "all": "all", "one": "this track"}
        queue = getattr(self, "_queue", None)
        mode = queue.repeat if queue is not None else self._order_prefs()[1]
        return f"R&epeat: {words.get(mode, 'off')}"

    def _sync_order_menu(self) -> None:
        """Shuffle and Stop After Current show their check; Repeat says its mode."""
        bar = self.frame.GetMenuBar()
        ids = getattr(self, "_order_ids", {})
        if bar is None or not ids:
            return
        queue = self._play_queue()
        bar.Check(int(ids["shuffle"]), bool(queue.shuffle))
        bar.Check(int(ids["stop_after"]), bool(queue.stop_after_current))
        bar.SetLabel(int(ids["repeat"]), f"{self._repeat_label()}\tS")

    # -- About ------------------------------------------------------------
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
