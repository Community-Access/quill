"""QUILL Cast's menu bar (1.1.0).

Split out of ``quill/apps/podcasts.py`` under GATE-11 -- the menu bar is a
single 250-line method that grew with every release, and it is the part of
that module least entangled with everything else in it: it reads the frame's
own commands and binds them, and touches nothing else.

Keeping it beside the frame rather than folding it into the shared shell is
deliberate. This is QUILL Cast's *product surface* -- which commands exist,
what they are called, and which key they answer to -- and it should be
readable in one place without the tree, the transport, and the lifecycle
around it.
"""

from __future__ import annotations

import wx

from quill.apps.podcasts_menu_episode import CastEpisodeMenuMixin
from quill.apps.podcasts_menu_playback import CastPlaybackMenuMixin
from quill.apps.podcasts_menu_tools import (
    CastToolsMenuMixin,
    separate_group,
)
from quill.apps.podcasts_menu_transcript import CastTranscriptMenuMixin
from quill.apps.podcasts_scribe import CastScribeMixin
from quill.core import app_version, http_client
from quill.ui.key_card import open_shell_key_card
from quill.ui.menu_lifetime import rebuilt_menu_bar
from quill.ui.podcasts import feature_rows
from quill.ui.whats_new import append_changelog_item, append_whats_new_item

#: QUILL Cast's identity. It lives beside the menu bar because that is where
#: every one of these is *displayed* -- About, Report a Bug, Check for Updates
#: -- and because the frame importing them from here avoids the circular
#: import the other direction would need.
APP_TITLE = "QUILL Cast"
APP_VERSION = "2.1.0"
APP_BUILD = 1  # this version's build (docs/release/RELEASE.md, "Build numbers")
APP_REPO = "Community-Access/quill"
# Every feed, episode and directory request names QUILL Cast and its release
# (check.md bug 1), the way Quill Radio and Quill Weather already do.
http_client.set_product_identity(
    APP_TITLE, app_version.installed_version(APP_VERSION, build=APP_BUILD)
)

_TITLE = APP_TITLE
_VERSION = APP_VERSION
_BUILD = APP_BUILD
_REPO = APP_REPO


class CastMenuBarMixin(
    CastEpisodeMenuMixin,
    CastPlaybackMenuMixin,
    CastTranscriptMenuMixin,
    CastToolsMenuMixin,
    CastScribeMixin,
):
    """Builds QUILL Cast's menu bar. Mixed into ``PodcastsAppFrame``.

    The bar, since R-MENUS (Jeff, 2026-12-15): Podcasts, Edit, View, Episode,
    Playback, Transcript, Downloads, Tools, AI, (Quillins), Window, Help --
    Microsoft's order for the menus Microsoft has, with Cast's own between View
    and Tools (``tests/unit/ui/test_menu_shape_against_microsoft.py``). Each
    of Episode, Playback, Transcript and Tools is built by its own module.
    """

    @rebuilt_menu_bar
    def _build_menu_bar(self) -> None:
        from quill.core.podcasts.interface_profiles import upgrade_saved

        upgrade_saved(getattr(self, "_podcast_library", None))
        self._cast_building_bar = True  # every row is made; the layout pass hides some
        menu_bar = wx.MenuBar()

        subs_menu = wx.Menu()
        manager_id, add_id, import_id, export_id, settings_id = (
            wx.NewIdRef(),
            wx.NewIdRef(),
            wx.NewIdRef(),
            wx.NewIdRef(),
            wx.NewIdRef(),
        )
        refresh_id = wx.NewIdRef()
        subs_menu.Append(refresh_id, "Refres&h Feed\tF5")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_library_refresh_feed(), id=refresh_id)
        subs_menu.Append(manager_id, "Refresh All N&ow\tCtrl+F5")
        self._area_row(subs_menu, "directory", add_id, "&Add Podcast...\tCtrl+N")
        browse_id = wx.NewIdRef()
        # No access letter: every letter of the title is taken here, and an
        # appended "(&G)" read as a stray letter. Its route is its chord.
        browse_label = self._menu_label("Browse Podcasts...", "podcasts.browse")
        self._area_row(subs_menu, "directory", browse_id, browse_label)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self._podcast_open_add_dialog("browse"), id=browse_id
        )
        self._keep_menu_ids(browse_id)
        # Open Episode Link sits with Add and Browse: all three bring something in.
        from quill.ui.podcasts.episode_link_window import append_open_episode_link

        if feature_rows.area_on(self, "directory"):
            append_open_episode_link(self, subs_menu)
        self._advanced_row(subs_menu, "import_opml", import_id, "&Import OPML...\tCtrl+Alt+I")
        self._advanced_row(subs_menu, "export_opml", export_id, "&Export OPML...\tCtrl+Alt+E")
        folder_id = wx.NewIdRef()
        self._area_row(
            subs_menu,
            "folders",
            folder_id,
            self._menu_label("New &Folder...", "podcasts.new_folder"),
        )
        move_id, copy_id = wx.NewIdRef(), wx.NewIdRef()
        self._area_row(subs_menu, "folders", move_id, "&Move to Folder...\tCtrl+Shift+V")
        self._area_row(subs_menu, "folders", copy_id, "&Copy to Folder...\tCtrl+Shift+Y")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_library_move_to_folder(), id=move_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_library_copy_to_folder(), id=copy_id)
        self._keep_menu_ids(refresh_id, move_id, copy_id)
        # Alt+Shift+P: Ctrl+Alt+L is the Chapter List's, used while listening (rule 3).
        local_id, acb_id = wx.NewIdRef(), wx.NewIdRef()
        self._area_row(subs_menu, "personal_audio", local_id, "Add &Personal Audio...\tAlt+Shift+P")
        self._area_row(subs_menu, "acb_media", acb_id, "Follo&w ACB Media Podcasts\tCtrl+Alt+B")
        # LibriVox books, a podcast each, a collection at a time: Quill Radio
        # has the same command on the same key (ui/podcasts/audiobook_collections_command).
        from quill.ui.podcasts.followed_collection_commands import add_collection_items

        add_collection_items(self, subs_menu, wx)
        subs_menu.AppendSeparator()
        subs_menu.Append(settings_id, "&Settings for This Podcast...\tCtrl+Alt+,")
        # The second directory's key. Somewhere you go, not something you meet:
        # iTunes needs nothing and stays the default (core/podcasts/podcast_index).
        directory_id = wx.NewIdRef()
        self._advanced_row(
            subs_menu,
            "directory_credentials",
            directory_id,
            "Po&dcast Index Credentials...\tCtrl+Alt+Shift+I",
        )
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.open_podcast_directory_credentials(), id=directory_id
        )
        # Feed Check (ear.md R2). An everyday row, not an advanced one: the
        # question it answers -- which of my podcasts is broken -- is one a
        # listener asks in their first month, and the only previous answer was to
        # re-subscribe to each one and watch.
        feed_check_id = wx.NewIdRef()
        self._area_row(subs_menu, "feed_check", feed_check_id, "Feed Chec&k...\tCtrl+Shift+C")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_cast_feed_check(), id=feed_check_id)
        self._keep_menu_ids(feed_check_id)
        # Feed Repair: the podcasts whose feeds stopped working, and where Cast
        # found them. Beside Feed Check, which is where somebody wondering about
        # a broken feed already looks. Not Ctrl+Alt+Shift+R: that is Quill
        # Radio's system-wide show/hide key, so it would never reach Cast.
        feed_repairs_id = wx.NewIdRef()
        self._area_row(
            subs_menu,
            "feed_check",
            feed_repairs_id,
            "Re&view Feed Repairs...	Ctrl+Alt+Shift+O",
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_cast_feed_repairs(), id=feed_repairs_id)
        self._keep_menu_ids(feed_repairs_id)
        # Advanced groups, each behind its own separator only when one of its
        # rows is shown, so Simple mode never gets two separators in a row: how
        # a row looks, then your data with Clear All last of all.
        rows_start = subs_menu.GetMenuItemCount()
        quick_actions_id = wx.NewIdRef()
        self._advanced_row(
            subs_menu, "quick_actions", quick_actions_id, "&Quick Actions...\tCtrl+Alt+Q"
        )
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.open_podcast_quick_actions(), id=quick_actions_id
        )
        # What a row says, and in what order. An episode list is read out
        # column by column, so this is where somebody decides the sentence
        # they will hear on every row. Next to Quick Actions because the two
        # answer the same kind of question about a row: what it offers, and
        # what it says.
        from quill.ui.podcasts.list_columns_command import open_list_columns

        columns_id = wx.NewIdRef()
        self._advanced_row(
            subs_menu, "choose_columns", columns_id, "Choose Col&umns...\tCtrl+Alt+Shift+C"
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: open_list_columns(self), id=columns_id)
        separate_group(subs_menu, rows_start)
        data_start = subs_menu.GetMenuItemCount()
        export_data_id, delete_data_id = wx.NewIdRef(), wx.NewIdRef()
        self._advanced_row(
            subs_menu, "export_data", export_data_id, "E&xport My Data...\tCtrl+Alt+Shift+E"
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_export_data(), id=export_data_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_delete_all_data(), id=delete_data_id)
        # Beside Export My Data because that is where somebody looks for them,
        # and *not* the same thing: the export is a readable JSON snapshot,
        # these are an archive that goes back in (list.md 5.6). Cast's library
        # -- subscriptions, folders, playlists, positions, notes, statistics --
        # is the more painful of the two apps' to lose.
        backup_id, restore_id = wx.NewIdRef(), wx.NewIdRef()
        self._advanced_row(
            subs_menu,
            "backup",
            backup_id,
            self._menu_label("&Back Up My Podcasts...", "app.backup"),
        )
        self._advanced_row(
            subs_menu,
            "restore",
            restore_id,
            self._menu_label("&Restore from a Backup...", "app.restore"),
        )
        # The one row that cannot be undone goes last of all.
        self._advanced_row(
            subs_menu,
            "delete_all_data",
            delete_data_id,
            "Clear All Podcast Data from &This Computer...\tCtrl+Alt+Shift+D",
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.back_up_cast_data(), id=backup_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.restore_cast_data(), id=restore_id)
        separate_group(subs_menu, data_start)
        self._append_spotify_submenu(subs_menu)  # moved from Help (R-MENUS)
        subs_menu.AppendSeparator()
        # Every QUILL app's settings in one file, for moving to a new computer: the
        # same rows and file as QuillVille's Tools menu and the other apps' File
        # menus (Podcasts is Cast's File menu). Not advanced rows: somebody
        # moving computers in Simple mode needs them most.
        from quill.ui.family_backup_commands import append_family_backup_rows

        if feature_rows.feature_on(self, "backups"):  # the switch, not a profile
            append_family_backup_rows(
                self,
                subs_menu,
                app_key="cast",
                app_name="QUILL Cast",
                backup_label="Back Up Family Settings...",
                restore_label="Restore Family Settin&gs...",
            )
        prefs_id = wx.NewIdRef()
        subs_menu.Append(prefs_id, "Prefere&nces...\tCtrl+,")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._open_preferences(), id=prefs_id)
        subs_menu.AppendSeparator()
        tray_id, exit_id = wx.NewIdRef(), wx.NewIdRef()
        self._area_row(subs_menu, "tray", tray_id, "Send to Tra&y\tCtrl+W")
        subs_menu.Append(exit_id, "Exit\tCtrl+Q")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_check_all_feeds(), id=manager_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._podcast_open_add_dialog(), id=add_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._podcast_open_import_opml(), id=import_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._podcast_export_opml(), id=export_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.open_show_settings_for_selection(), id=settings_id
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._on_library_new_folder(), id=folder_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.add_local_podcast(), id=local_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.subscribe_acb_media_podcasts(), id=acb_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._send_to_tray(), id=tray_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.frame.Close(), id=exit_id)
        # Podcasts, not Subscriptions: the Follow framing (2026-09-30) makes the
        # old name wrong, and a menu named after the thing in it is the one a
        # newcomer opens first.
        menu_bar.Append(subs_menu, "&Podcasts")
        self._build_view_menu(menu_bar)
        self._build_episode_menu(menu_bar)  # podcasts_menu_episode.py
        self._build_playback_menu(menu_bar)  # podcasts_menu_playback.py
        self._build_transcript_menu(menu_bar)  # podcasts_menu_transcript.py

        downloads_menu = wx.Menu()
        pause_all_id, resume_all_id = wx.NewIdRef(), wx.NewIdRef()
        self._area_row(
            downloads_menu, "downloads", pause_all_id, "&Pause All Downloads\tCtrl+Alt+Shift+U"
        )
        self._area_row(
            downloads_menu, "downloads", resume_all_id, "&Resume All Downloads\tCtrl+Alt+Shift+V"
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_pause_all_downloads(), id=pause_all_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.podcast_resume_all_downloads(), id=resume_all_id
        )
        order_id = wx.NewIdRef()
        self._area_row(downloads_menu, "downloads", order_id, "Download &Queue Order...")
        from quill.ui.podcasts.download_order import open_download_order

        self.frame.Bind(wx.EVT_MENU, lambda _e: open_download_order(self), id=order_id)
        self._keep_menu_ids(order_id)
        downloads_menu.AppendSeparator()
        # Downloads itself is View > Downloads (Ctrl+D), as Continue Listening and
        # Play Queue are View rows; the ids once bound here for all three had no
        # menu row, so nothing could fire them (todo 50).
        free_space_id, housekeeping_id = wx.NewIdRef(), wx.NewIdRef()
        self._advanced_row(
            downloads_menu, "free_space", free_space_id, "&Free Up Space\tCtrl+Alt+F"
        )
        self._advanced_row(
            downloads_menu, "housekeeping", housekeeping_id, "Run &Housekeeping Now\tCtrl+Alt+H"
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_free_up_space(), id=free_space_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_run_maintenance(), id=housekeeping_id)
        if self._cast_area_visible("downloads") or self._cast_shows_row("free_space"):
            menu_bar.Append(downloads_menu, "&Downloads")
        else:
            downloads_menu.Destroy()
        self._build_tools_menu(menu_bar)  # podcasts_menu_tools.py
        # AI before Window, as in QUILL; it was Help > AI Features until R-MENUS.
        # Built even when it is off, then taken away: building it registers the
        # commands, and the palette can only say "off in Customize Features" of
        # a command it has.
        self._append_cast_ai_menu(menu_bar)
        if not self._cast_area_visible("ai_features"):
            menu_bar.Remove(menu_bar.GetMenuCount() - 1).Destroy()

        # No Community menu here (Jeff, 2026-09-30): the pre-release assistant it
        # carried was removed from the whole family.

        # Quillins only in Advanced mode (Jeff, 2026-09-30): an extensions menu is
        # the definition of a thing you go looking for once you know it exists.
        if self._cast_shows_row("quillins"):
            if self._cast_area_enabled("quillins"):
                menu_bar.Append(self._build_quillins_menu(), "&Quillins")

        # &Window, between Quillins and Help, the same place Radio and Weather
        # put it. See podcasts_view_menu.install_cast_window_menu.
        self.install_cast_window_menu(menu_bar)

        help_menu = wx.Menu()
        palette_id, redeem_id, updates_id, about_id = (
            wx.NewIdRef(),
            wx.NewIdRef(),
            wx.NewIdRef(),
            wx.NewIdRef(),
        )
        # Every row has its own letter since R-MENUS took AI, Global Hotkeys,
        # Quiet Hours, Bookmarks, setup and Spotify elsewhere: P and U are the
        # shared Recent Problems' and Repeat Last Result's, so Palette and User
        # Guide take E and D (GATE-14).
        palette_label = self._menu_label("Command Pal&ette...", "app.command_palette")
        self._area_row(help_menu, "palette", palette_id, palette_label)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_command_palette(), id=palette_id)
        # The Keyboard Shortcuts editor opens the same already-accessible dialog
        # QUILL uses (KeymapEditorMixin), scoped to this app's own commands. In
        # both menu modes: every key is the listener's (qc.md section 8).
        shortcuts_id = wx.NewIdRef()
        help_menu.Append(shortcuts_id, "&Keyboard Shortcuts...\tCtrl+Alt+Shift+W")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_keymap_editor(), id=shortcuts_id)
        # The sheet is the other half of the editor above it, and the half
        # somebody learning the app needs: the editor changes a key you can
        # already name, the sheet is how you find out which keys exist
        # (list.md 5.1). Generated from this menu bar, so it cannot go stale.
        # Go To, one key for every place in the app (list.md 5.2), follows it
        # because both answer "how do I get to things"; the popup itself
        # teaches the direct keys, so it trains you out of itself.
        sheet_id, go_to_id, media_tools_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        help_menu.Append(
            sheet_id, self._menu_label("Keyboard Shortcuts S&heet...", "app.shortcut_sheet")
        )
        self._area_row(help_menu, "palette", go_to_id, self._menu_label("G&o To...", "app.go_to"))
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_cast_go_to(), id=go_to_id)
        self._advanced_row(
            help_menu,
            "media_tools",
            media_tools_id,
            self._menu_label("&Media Tools", "app.media_tools"),
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.podcast_keyboard_cheat_sheet(), id=sheet_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.podcast_media_tools_status(), id=media_tools_id
        )
        help_menu.AppendSeparator()
        bug_id = wx.NewIdRef()
        help_menu.Append(bug_id, "Get Help from &Support...\tCtrl+Alt+F2")
        self.frame.Bind(
            wx.EVT_MENU,
            lambda _e: self.report_app_bug(
                source_app="QUILL Cast",
                app_version=app_version.installed_version(_VERSION, build=_BUILD),
            ),
            id=bug_id,
        )
        # Undo, Recent Problems, Activity and Notifications: shared surfaces over
        # shared files, wired once for both apps. Quiet Hours and the setup rows
        # are on Tools here, and Bookmarks on Episode (podcasts_menu_tools.py,
        # podcasts_menu_episode.py), so they are not appended twice.
        from quill.ui.support_menu import wire_support_surfaces

        wire_support_surfaces(
            self, menu_bar, help_menu, wx, setup=False, bookmarks=False, app_key="cast"
        )
        if not feature_rows.area_on(self, "notifications"):
            # The shared rows come as one group, so the one this switch owns is
            # taken back out; the label refresh then has no row to look for.
            help_menu.Delete(int(self._notices_menu_id))
            self._notices_menu_id = None
        ffmpeg_id = wx.NewIdRef()
        self._advanced_row(help_menu, "get_ffmpeg", ffmpeg_id, "&Get FFmpeg...\tCtrl+Alt+Shift+F")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.download_ffmpeg_component(), id=ffmpeg_id)
        help_menu.AppendSeparator()
        guide_id, notes_id, prd_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        # Tutorials leads the documents: it is the door somebody new reaches
        # for, and the three below it are what you open once you know what to
        # look up. Ctrl+Alt+F1 is the family key -- the same chord opens the
        # lessons in Quill Radio, Quill Weather and QUILL.
        tutorials_id = wx.NewIdRef()
        tutorials_label = self._menu_label("&Tutorials...", "podcasts.tutorials")
        self._area_row(help_menu, "tutorials", tutorials_id, tutorials_label)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_cast_tutorials(), id=tutorials_id)
        help_menu.Append(guide_id, "User Gui&de\tCtrl+Alt+D")
        # Help > Key Card (#2217), named "Quick Key Card" here alone: every
        # letter of "Key Card" is already a row's on this menu (GATE-14), and
        # the row went letterless until wv.md Q18 (2026-12-22) renamed it for
        # the free I. "Key Card" stays in the name, so the guide, the card's
        # own heading and every sibling's row still name the same thing; the
        # siblings keep "&Key Card" because K is free on their Help menus.
        card_id = wx.NewIdRef()
        help_menu.Append(card_id, self._menu_label("Qu&ick Key Card", "app.key_card"))
        self.frame.Bind(
            wx.EVT_MENU,
            lambda _e: open_shell_key_card(self, "cast", "QUILL Cast"),
            id=card_id,
        )
        help_menu.Append(notes_id, "&Release Notes\tCtrl+Alt+R")
        # This version's notes and every version's, on the keys every standalone
        # QuillVille app gives them.
        self._cast_whats_new_id = append_whats_new_item(self, help_menu, "cast", "QUILL Cast")
        # No access key: every letter of "Changelog" is taken on Cast's Help
        # menu (H by Keyboard Shortcuts Sheet), and a duplicate would advertise
        # a key that may not work (GATE-14). Alt+Shift+F12 still reaches it.
        self._cast_changelog_id = append_changelog_item(
            self, help_menu, "cast", "QUILL Cast", label="Changelog	Alt+Shift+F12"
        )
        self._advanced_row(help_menu, "prd", prd_id, "Product Re&quirements...\tCtrl+Alt+Y")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._open_podcasts_doc("userguide"), id=guide_id)
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self._open_podcasts_doc("release-notes-2.1.0"), id=notes_id
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._open_podcasts_doc("prd"), id=prd_id)
        help_menu.AppendSeparator()
        self._advanced_row(
            help_menu, "unlock_code", redeem_id, "Redeem Unlock Code...\tCtrl+Alt+Shift+Y"
        )
        help_menu.Append(updates_id, "&Check for Updates...\tCtrl+Alt+U")
        from quill.ui.updates.shell import append_release_channel_item

        channel_id = append_release_channel_item(self, help_menu, "cast", updates_id)  # Alt+H, L
        help_menu.AppendSeparator()
        help_menu.Append(about_id, "&About QUILL Cast\tCtrl+Alt+O")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_redeem_unlock_code_dialog(), id=redeem_id)
        self.frame.Bind(
            wx.EVT_MENU,
            lambda _e: self._check_cast_updates(),
            id=updates_id,
        )
        self.frame.Bind(wx.EVT_MENU, lambda _e: self._show_about(), id=about_id)
        menu_bar.Append(help_menu, "&Help")

        # Keep IDs until this bar and its frame bindings have been retired.
        self._keep_menu_ids(
            directory_id,
            quick_actions_id,
            columns_id,
            export_data_id,
            backup_id,
            restore_id,
            delete_data_id,
            free_space_id,
            housekeeping_id,
            manager_id,
            add_id,
            import_id,
            export_id,
            settings_id,
            prefs_id,
            folder_id,
            local_id,
            acb_id,
            tray_id,
            exit_id,
            pause_all_id,
            resume_all_id,
            palette_id,
            bug_id,
            ffmpeg_id,
            tutorials_id,
            guide_id,
            card_id,
            notes_id,
            prd_id,
            redeem_id,
            updates_id,
            channel_id,
            about_id,
            shortcuts_id,
            sheet_id,
            media_tools_id,
            go_to_id,
        )
        from quill.apps.podcasts_menu_layout import apply_layout, build_new_rows

        build_new_rows(self, menu_bar)
        self._cast_building_bar = False
        apply_layout(self, menu_bar)  # which menu each row is on (menu_layout.py)
        feature_rows.tidy_bar(menu_bar)  # a group switched off leaves no separator
        self.frame.SetMenuBar(menu_bar)
        self._refresh_sort_mode_menu()

    def _refresh_sort_mode_menu(self) -> None:
        """Keep the Sort Podcasts radio group true to the live mode -- a
        manual Move Up/Down switches to custom without touching the menu."""
        ids = getattr(self, "_sort_mode_menu_ids", None)
        menu_bar = self.frame.GetMenuBar() if ids else None
        if not ids or menu_bar is None:
            return
        item_id = ids.get(self._podcast_library.settings.show_sort_mode)
        if item_id is not None:
            if menu_bar.FindItemById(int(item_id)) is not None:
                menu_bar.Check(int(item_id), True)

    def _append_spotify_submenu(self, podcasts_menu: wx.Menu) -> None:
        """Podcasts > Spotify: Connect and Browse, moved from Help (R-MENUS).

        Spotify (future.spotify) is experimental: the submenu is built only
        while the feature is on and Safe Mode is off. No access letter: every
        letter of "Spotify" is spent on this menu (GATE-14).
        """
        if (
            not self.features.is_enabled("future.spotify")
            or self._safe_mode
            or not self._cast_area_visible("spotify")
        ):
            return
        podcasts_menu.AppendSeparator()
        spotify = wx.Menu()
        connect_id, browse_id = wx.NewIdRef(), wx.NewIdRef()
        spotify.Append(connect_id, "&Connect to Spotify...\tCtrl+Alt+S")
        spotify.Append(browse_id, "&Browse Spotify Podcasts...\tCtrl+Alt+V")
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_spotify_connect(), id=connect_id)
        self.frame.Bind(wx.EVT_MENU, lambda _e: self.open_spotify_browse(), id=browse_id)
        self._keep_menu_ids(connect_id, browse_id)
        podcasts_menu.AppendSubMenu(spotify, "Spotify")
