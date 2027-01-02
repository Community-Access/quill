"""Social frame menu."""

from __future__ import annotations

import wx

from quill.apps.social import __build__, __title__, __version__
from quill.apps.social.ui.navigation_tree import NAV_TREE
from quill.apps.social.ui.scribe import ITEM_ROW, TOOLS_ROWS
from quill.core.app_version import installed_version
from quill.ui.dpi import dip
from quill.ui.spoken_name import set_spoken_name
from quill.ui.whats_new import open_changelog, open_whats_new


class SocialMenuMixin:
    # -- menu -----------------------------------------------------------------

    def _build_menu(self) -> None:
        bar = wx.MenuBar()

        # Every row names its command id; the key it shows is read from the
        # keymap (keymap.DEFAULT_BINDINGS, rebindable in keymap.json), so the
        # menu, the window's key hook and the keyboard guide always agree.
        # Ctrl+F is Favourite (PRD 10.1), and the key hook answers before any
        # menu accelerator, which is why Find Text is on Ctrl+Shift+F.
        menus = (
            ("&File", (
                ("Add &Account...", "add_account"),
                None,
                ("Back &Up Family Settings...", "family_backup"),
                ("&Restore Family Settings...", "family_restore"),
                None,
                ("&Preferences...", "preferences"),
                None,
                ("E&xit\tAlt+F4", "exit"),
            )),
            ("&Compose", (
                ("&New Post", "compose"),
                ("&Reply", "reply"),
                ("&Quote", "quote"),
            )),
            ("&Item", (
                ("&Boost / Repost", "repost"),
                ("&Favourite", "favourite"),
                ("Boo&kmark", "bookmark"),
                ("Flag for follow-&up", "flag"),
                ("Open co&nversation", "open_conversation"),
                ("&Open links", "open_links"),
                ("Mark &read", "mark_read"),
                ("Ne&xt unread", "next_unread"),
                ("Pre&vious unread", "previous_unread"),
                None,
                ("&Accessibility check", "accessibility_check"),
                ("Send to &QUILL", "send_to_quill"),
                ("&Play media", "play_media"),
                ITEM_ROW,  # Scribe for Documents (PRD 8.8, ui/scribe.py)
            )),
            ("Fee&ds", (
                ("&Add Feed...", "add_feed"),
                ("New &Folder...", "new_folder"),
                ("Feed &settings...", "configure_feed"),
                ("&Mark all read", "mark_all_read"),
                ("&Undo mark all read", "undo_mark"),
                None,
                ("New smar&t folder...", "new_smart_folder"),
                ("Edit smart folde&r...", "edit_smart_folder"),
                ("De&lete smart folder", "delete_smart_folder"),
                None,
                ("&Import OPML...", "import_opml"),
                ("&Export OPML...", "export_opml"),
                ("Unsu&bscribe from feed", "unsubscribe"),
            )),
            ("&Listen", (
                ("&Listen to this view", "listen_start"),
                ("&Play / Pause", "listen_toggle"),
                ("&Next article", "listen_next"),
                ("Pre&vious article", "listen_prev"),
                ("&Stop listening", "listen_stop"),
            )),
            ("&Studio", (
                ("&Drafts...", "drafts"),
                ("&Agenda / Calendar...", "agenda"),
                ("&Queue schedule...", "queue_schedule"),
                ("A&pprovals...", "approvals"),
            )),
            ("&Tools", (
                ("&Command Center", "command_center"),
                ("&Where Am I", "where_am_i"),
                ("&Search", "search"),
                ("&Find Text...", "find_text"),
                ("Find &Next", "find_next"),
                ("Find &Previous", "find_prev"),
                ("&Refresh", "refresh"),
                ("Catch &Up", "catchup"),
                None,
                ("&Insights / Analytics", "analytics"),
                ("Safety Cen&ter", "safety_center"),
                ("Notification po&licies", "notification_policies"),
                ("Plu&gins", "plugins"),
                ("&Outbox", "outbox"),
                ("Summari&ze this feed (AI)", "summarize_feed"),
                None,
                *TOOLS_ROWS,  # Scribe for Documents, the family's shared rows
            )),
            # "Help" used to be the only item here and it opened the keyboard
            # guide, while the user guide the installer ships sat in docs\ with
            # nothing to open it. Both are reachable now.
            ("&Help", (
                ("&User Guide", "user_guide"),
                ("&Keyboard Reference", "keyboard_reference"),
                ("&Product Requirements", "product_requirements"),
                ("&What's New", "whats_new"),
                ("&Changelog", "changelog"),
                None,
                ("Check for Upda&tes...", "check_updates"),
                ("Keyboard &Guide (shortcuts)", "help"),
                ("&About", "about"),
            )),
        )  # fmt: skip
        handlers = self._command_handlers()
        handlers["exit"] = self.Close
        for title, rows in menus:
            menu = wx.Menu()
            for row in rows:
                if row is None:
                    menu.AppendSeparator()
                    continue
                label, command_id = row
                item_id = self._menu_item(
                    menu, self._menu_label(label, command_id), handlers[command_id]
                )
                if command_id == "check_updates":
                    self._release_check_menu_id = item_id
            if title == "&Help":
                self._append_app_ai_menu(bar, "&AI")
                from quill.ui.support_menu import append_get_help_item
                from quill.ui.updates.shell import append_release_channel_item

                append_get_help_item(
                    self,
                    menu,
                    wx,
                    source_app=__title__,
                    app_version=installed_version(__version__, build=__build__),
                    app_key="social",
                )
                append_release_channel_item(self, menu, "social", self._release_check_menu_id)
            bar.Append(menu, title)

        from quill.ui.menu_lifetime import replace_menu_bar

        replace_menu_bar(self, bar)  # and destroy the old bar

    def _menu_label(self, title: str, command_id: str) -> str:
        """*title* with the key the keymap binds to *command_id*, if any."""
        if "\t" in title:
            return title
        chord = self.keymap.chord_for(command_id)
        return f"{title}\t{chord}" if chord else title

    def _menu_item(self, menu, label, handler) -> int:
        item = menu.Append(wx.ID_ANY, label)
        self.Bind(wx.EVT_MENU, lambda _e: handler(), item)
        return int(item.GetId())

    def _family_backup_handlers(self) -> tuple:
        from quill.ui.family_backup_commands import family_backup_handlers

        return family_backup_handlers(
            self, app_key="social", app_name=__title__, announce=self._announce
        )

    def _command_handlers(self) -> dict:
        """Command id -> what it runs: the menu and the key hook share this."""
        back_up_family, restore_family = self._family_backup_handlers()
        return {
            "family_backup": back_up_family,
            "family_restore": restore_family,
            **{key: getattr(self, handler) for key, _, handler in self._AI_ROWS if key},
            "compose": self.cmd_compose,
            "reply": self.cmd_reply,
            "quote": self.cmd_quote,
            "repost": self.cmd_repost,
            "favourite": self.cmd_favourite,
            "bookmark": self.cmd_bookmark,
            "flag": self.cmd_flag,
            "open_conversation": self.cmd_open_conversation,
            "open_links": self.cmd_open_links,
            "mark_read": self.cmd_mark_read,
            "next_unread": lambda: self._move_unread(1),
            "previous_unread": lambda: self._move_unread(-1),
            "accessibility_check": self.cmd_accessibility_check,
            "send_to_quill": self.cmd_send_to_quill,
            "play_media": self.cmd_play_media,
            "add_account": lambda: self._on_add_account(None),
            "preferences": lambda: self._on_preferences(None),
            "add_feed": self.cmd_add_feed,
            "new_folder": self.cmd_new_folder,
            "configure_feed": self.cmd_configure_feed,
            "mark_all_read": self.cmd_mark_all_read,
            "undo_mark": self.cmd_undo_mark,
            "new_smart_folder": self.cmd_new_smart_folder,
            "edit_smart_folder": self.cmd_edit_smart_folder,
            "delete_smart_folder": self.cmd_delete_smart_folder,
            "import_opml": self.cmd_import_opml,
            "export_opml": self.cmd_export_opml,
            "unsubscribe": self.cmd_unsubscribe,
            "listen_start": self.cmd_listen_start,
            "listen_toggle": self.cmd_listen_toggle,
            "listen_next": self.cmd_listen_next,
            "listen_prev": self.cmd_listen_prev,
            "listen_stop": self.cmd_listen_stop,
            "drafts": self.cmd_drafts,
            "agenda": self.cmd_agenda,
            "queue_schedule": self.cmd_queue_schedule,
            "approvals": self.cmd_approvals,
            "command_center": self.cmd_command_center,
            "where_am_i": self.cmd_where_am_i,
            "search": self.cmd_focus_search,
            "find_text": self.cmd_find_text,
            "find_next": self.cmd_find_next,
            "find_prev": self.cmd_find_prev,
            "refresh": self.cmd_refresh,
            "catchup": self.cmd_catchup,
            "analytics": self.cmd_analytics,
            "safety_center": self.cmd_safety_center,
            "notification_policies": self.cmd_notification_policies,
            "plugins": self.cmd_plugins,
            "outbox": self.cmd_outbox,
            "summarize_feed": self.cmd_summarize_feed,
            "user_guide": lambda: self.cmd_open_doc("USER_GUIDE"),
            "keyboard_reference": lambda: self.cmd_open_doc("KEYMAP_SPEC"),
            "product_requirements": lambda: self.cmd_open_doc("QUILL_Social_PRD_Working_Draft"),
            # This version's own page, by the family's one rule, and every
            # version's changes beside it (quill.ui.whats_new).
            "whats_new": lambda: open_whats_new("social", __title__, self._announce, host=self),
            "changelog": lambda: open_changelog("social", __title__, self._announce),
            "check_updates": lambda: self.check_product_updates("social"),
            "help": self.cmd_help,
            "about": lambda: self._on_about(None),
            **self._scribe_handlers(),
        }

    # -- ui -------------------------------------------------------------------

    def _build_ui(self) -> None:
        splitter = wx.SplitterWindow(self, style=wx.SP_LIVE_UPDATE | wx.SP_3D)
        splitter.SetMinimumPaneSize(180)

        # Left: navigation tree.
        left = wx.Panel(splitter)
        lsz = wx.BoxSizer(wx.VERTICAL)
        lsz.Add(wx.StaticText(left, label="Navigation"), 0, wx.ALL, 4)
        self.nav = wx.TreeCtrl(
            left,
            style=wx.TR_HAS_BUTTONS
            | wx.TR_HIDE_ROOT
            | wx.TR_SINGLE
            | wx.TR_LINES_AT_ROOT
            | wx.TR_FULL_ROW_HIGHLIGHT,
        )
        self.nav.SetHelpText("Choose a source to change the timeline.")
        self.nav.SetName("Navigation")
        lsz.Add(self.nav, 1, wx.EXPAND | wx.ALL, 4)
        left.SetSizer(lsz)

        # Right: search + list + details.
        right = wx.SplitterWindow(splitter, style=wx.SP_LIVE_UPDATE | wx.SP_3D)
        right.SetMinimumPaneSize(120)

        top = wx.Panel(right)
        tsz = wx.BoxSizer(wx.VERTICAL)
        srow = wx.BoxSizer(wx.HORIZONTAL)
        srow.Add(wx.StaticText(top, label="Search:"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 4)
        self.search = wx.TextCtrl(top, style=wx.TE_PROCESS_ENTER)
        self.search.SetHelpText("Type words to find in posts.")
        self.search.SetName("Search posts")
        srow.Add(self.search, 1)
        tsz.Add(srow, 0, wx.EXPAND | wx.ALL, 4)

        self.list = wx.ListCtrl(top, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.LC_NO_HEADER)
        self.list.SetHelpText("Use Up and Down to select a post.")
        self.list.SetName("Timeline")
        set_spoken_name(self.list, "Timeline")  # SetName alone is never spoken on Windows
        self.list.InsertColumn(0, "Post", width=dip(self.list, 760))
        tsz.Add(self.list, 1, wx.EXPAND | wx.ALL, 4)
        top.SetSizer(tsz)

        bottom = wx.Panel(right)
        bsz = wx.BoxSizer(wx.VERTICAL)
        bsz.Add(wx.StaticText(bottom, label="Details"), 0, wx.ALL, 4)
        self.details = wx.TextCtrl(bottom, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.details.SetHelpText("Read the full text of the selected post.")
        self.details.SetName("Post details")
        bsz.Add(self.details, 1, wx.EXPAND | wx.ALL, 4)
        bottom.SetSizer(bsz)

        right.SplitHorizontally(top, bottom, -220)
        splitter.SplitVertically(left, right, 240)

        self.nav.Bind(wx.EVT_TREE_SEL_CHANGED, self._on_nav_changed)
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_item_selected)
        self.list.Bind(wx.EVT_LIST_ITEM_FOCUSED, self._on_item_selected)
        self.search.Bind(wx.EVT_TEXT_ENTER, lambda _e: self._run_search())

    def _populate_nav(self) -> None:
        self.nav.DeleteAllItems()
        root = self.nav.AddRoot("root")
        self._nav_nodes = {}
        first_child = None
        for label, scope, children in NAV_TREE:
            parent = self.nav.AppendItem(root, label)
            self.nav.SetItemData(parent, (scope, label))
            for clabel, cscope in children:
                node = self.nav.AppendItem(parent, clabel)
                self.nav.SetItemData(node, (cscope, clabel))
                self._nav_nodes[cscope] = node
                if first_child is None:
                    first_child = node
            self.nav.Expand(parent)
        self._populate_feeds_nav(root)
        self._populate_smart_nav(root)
        if first_child:
            self.nav.SelectItem(first_child)
