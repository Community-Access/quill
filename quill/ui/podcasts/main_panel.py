"""Cast's main window: Now Playing, Find, Places, the content pane, notes, buttons, status bar.

One window (qc.md section 4). Top to bottom, in the order a screen reader
meets them: the Now Playing line (a reviewable field, never announced on its
own); Find (Ctrl+F from anywhere; typing flattens the content pane into
matches); the **Places** list and, beside it, the **content pane** whose kind
follows the place -- the episode list, the podcast list, the notices, or the
folder tree -- under a heading that names the place and its count; the show
notes of the selected episode; the button row, each button naming its object
in its label; and the status bar, F6 away.

Two things in here are worth knowing before changing them.

**Every control gets a real label, created before it.** On wxMSW the accessible
name of a plain control comes from the ``wx.StaticText`` constructed immediately
before it in z-order; ``SetName`` sets wxWindow's own name and the screen reader
never sees it. ``quill/tools/check_control_labels.py`` is the gate that catches it.

**One EVT_CHAR_HOOK, not several.** Alt+F4-to-tray, F6 into the status bar,
and Alt+Shift+Up/Down on a place (Windows routes Alt+arrow to the menu system
before a list sees it) share one handler. Playback letters belong to the
separate Now Playing window, leaving list typeahead intact here.
"""

from __future__ import annotations

import logging
from collections.abc import Generator
from typing import Any

import wx

from quill.ui.dialog_contract import set_accessible_name
from quill.ui.podcasts.library_find import CastLibraryFindMixin
from quill.ui.surface_lifetime import window_is_going

__all__ = ["CastMainPanelMixin"]

logger = logging.getLogger(__name__)


class CastMainPanelMixin(CastLibraryFindMixin):
    """The main panel and the window's key handling. On ``PodcastsAppFrame``."""

    def _build_main_panel(self) -> None:
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)

        # 4.1: the Now Playing line, a reviewable read-only field in a larger
        # weight, so a listener can arrow through the exact spelling of a title.
        root.Add(wx.StaticText(panel, label="Now playin&g:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._now_playing_text = wx.TextCtrl(
            panel, value="Podcasts: stopped", style=wx.TE_READONLY | wx.BORDER_NONE
        )
        self._now_playing_text.SetHelpText(
            "What is playing, how far in, and the speed when it is not normal. Read "
            "only; arrow through it to check a title. Ctrl+T says it from anywhere."
        )
        font = self._now_playing_text.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        self._now_playing_text.SetFont(font)
        root.Add(self._now_playing_text, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        # 4.2: Find. Typing flattens the content pane into matches across the
        # whole library; Escape puts the place back. No access key: Ctrl+F
        # reaches it from anywhere, so its N went to the show notes, which have
        # no other direct key (accessibility review of R-MENUS, 2026-12-15).
        root.Add(wx.StaticText(panel, label="Find:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._find_box = wx.TextCtrl(panel)
        set_accessible_name(self._find_box, "Find")  # VoiceOver (#1012)
        self._find_box.SetHelpText(
            "Type part of a podcast name, an episode title or one of your notes. "
            "The content pane becomes the matches, each row saying what it is and "
            "where it lives; Down Arrow moves into them, Enter goes to one, and "
            "Escape brings the place back. Ctrl+F comes here from anywhere. "
            "Alt+Shift+L saves these Find words in Places."
        )
        self._find_box.Bind(wx.EVT_TEXT, self._on_find_text)
        self._find_box.Bind(wx.EVT_KEY_DOWN, self._on_find_key)
        root.Add(self._find_box, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        self._find_status = wx.StaticText(panel, label="")
        root.Add(self._find_status, 0, wx.LEFT | wx.RIGHT, 8)

        # 4.3 and 4.4: Places beside the content pane.
        from quill.ui.podcasts.content_pane import ContentPane
        from quill.ui.podcasts.places_list import PlacesList

        middle = wx.BoxSizer(wx.HORIZONTAL)
        places_column = wx.BoxSizer(wx.VERTICAL)
        self._places = PlacesList(
            panel,
            wx=wx,
            on_enter=self._on_place_entered,
            on_change=self._on_place_changed,
            on_hide=self._on_place_hide,
            on_rename=self._on_place_rename,
            on_menu=self._on_place_menu,
        )
        places_column.Add(self._places.label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        places_column.Add(self._places.box, 1, wx.EXPAND | wx.LEFT | wx.BOTTOM, 8)
        middle.Add(places_column, 0, wx.EXPAND)

        # The pane's two pages each hold a heading created before their control,
        # which is what names the list and the tree on wxMSW (content_pane.py).
        self._content = ContentPane(panel, wx=wx)
        episode_list = self._build_episode_list(self._content.list_page)
        self._shows_tree = wx.TreeCtrl(
            self._content.tree_page,
            style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_HIDE_ROOT,
        )
        self._shows_tree.SetHelpText(
            "Your podcasts and folders. Arrow through them; Enter on a podcast "
            "plays its next episode; expand a podcast to reach its episodes. Left "
            "Arrow collapses an expanded folder or podcast; it does not leave the "
            "tree. Tab and Shift+Tab move between Places and this tree. Shift+F10 "
            "offers Arrange. Alt+Up or Alt+Down moves a row. Alt+Home or Alt+End "
            "moves to the top or bottom. Alt+Shift+Home chooses a position. "
            "Ctrl+X picks up a row without removing it. On a sibling or a row in another "
            "folder, Ctrl+V drops after it and Ctrl+Shift+V drops before it. Escape "
            "cancels the pickup. Alt+Shift+End pins or unpins a podcast, folder or episode. "
            "Pinned rows move within their group. Ctrl+Z undoes an arrangement. "
            "Alt+Shift+L adds a podcast or folder to Places. Alt+Shift+G adds or removes a "
            "favorite episode or podcast. Alt+Shift+M adds it to a collection. "
            "Needs Review, at the top while anything "
            "waits there, lists podcasts whose feeds stopped working; Enter on it, "
            "or on a podcast under it, opens Review Feed Repairs. Collections holds "
            "followed publishers separately. Open a publisher to refresh its podcasts; "
            "Enter on a collection podcast previews it without playing or following."
        )
        from quill.ui import app_context_help
        from quill.ui.podcasts.library_tree import describe_review_row

        app_context_help.set_selection_help(self._shows_tree, lambda: describe_review_row(self))
        set_accessible_name(
            self._shows_tree,
            "Your podcasts and collections: Enter on a podcast you follow plays "
            "its next episode; Enter on a collection podcast previews it; Shift+F10 actions",
        )
        self._content.attach(episode_list, self._shows_tree, list_heading=self._list_heading)
        content_column = wx.BoxSizer(wx.VERTICAL)
        from quill.ui.podcasts.inbox_browse_ui import install_filter

        install_filter(self, panel, content_column, wx)
        from quill.ui.podcasts.main_queue_controls import install as install_queue_controls

        install_queue_controls(self, panel, content_column, wx)
        content_column.Add(self._content.book, 1, wx.EXPAND | wx.ALL, 4)
        middle.Add(content_column, 1, wx.EXPAND)
        root.Add(middle, 1, wx.EXPAND)

        self._shows_tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._on_library_activated)
        # Right-click arrives as the item event; Shift+F10 and the Applications
        # key can arrive as a bare EVT_CONTEXT_MENU (qc.md 6b item 3), so both
        # reach one menu that reads the selection, never the event.
        for context_event in (wx.EVT_TREE_ITEM_MENU, wx.EVT_CONTEXT_MENU):
            self._shows_tree.Bind(context_event, self._on_library_context_menu)
        self._shows_tree.Bind(wx.EVT_KEY_DOWN, self._on_library_key)
        self._shows_tree.Bind(wx.EVT_TREE_ITEM_EXPANDING, self._on_library_expanding)
        self._shows_tree.Bind(
            wx.EVT_TREE_SEL_CHANGED,
            self._on_cast_content_selected,
        )
        self._episodes.Bind(
            wx.EVT_LIST_ITEM_ACTIVATED,
            lambda _e: self._activate_content_row(self._list_selected_data()),
        )
        self._episodes.Bind(wx.EVT_KEY_DOWN, self._on_content_list_key)
        for context_event in (wx.EVT_LIST_ITEM_RIGHT_CLICK, wx.EVT_CONTEXT_MENU):
            self._episodes.Bind(context_event, self._on_content_context_menu)
        self._episodes.Bind(
            wx.EVT_LIST_ITEM_SELECTED,
            self._on_cast_content_selected,
        )

        # The show notes of the selected episode, one Tab from the list (Jeff,
        # 2026-10-02). The same Notes reader Now Playing has.
        from quill.ui.notes_reader import NotesReader

        self._notes_pane = NotesReader(
            panel,
            root,
            # Alt+N, Find's old letter: O is the Tools menu's since R-MENUS
            # (GATE-15), and Tab from the list is the only other way here.
            label="Show &notes:",
            announce=self._announce,
            on_seek=self._seek_selected_episode,
            show_modal=getattr(self, "_show_modal_dialog", None),
            copy_format=lambda: str(
                getattr(self._podcast_history, "notes_copy_format", "plain") or "plain"
            ),
            set_copy_format=self._remember_notes_copy_format,
            min_height=90,
            labels={"copy": "&Copy Notes", "links": "Lin&ks", "browser": "View in B&rowser"},
        )
        self._notes_pane.set_placeholder("Select an episode to read its show notes here.")

        # 4.5: the button row. Every button names its object IN ITS LABEL, never
        # in an accessible name (qc.md 6b, item 1); mnemonics are chosen against
        # the menu bar's letters (GATE-15): Y, S, F, U. Stop and Add Podcast lost
        # T and A to the Transcript and AI menus (R-MENUS, 2026-12-15), and
        # every other letter of both names is spent, so they carry none (GATE-14);
        # Ctrl+. and Ctrl+N are their keys.
        from quill.core.podcasts import transport_intent

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._play_pause_btn = wx.Button(
            panel, label=transport_intent.button_label(transport_intent.STOPPED)
        )
        self._play_pause_btn.SetHelpText(
            "Starts the selected podcast or episode when stopped, pauses current "
            "playback, or resumes it from the saved position when paused. The label "
            "names what it would play, pause or resume."
        )
        self._play_pause_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_transport_button())
        buttons.Add(self._play_pause_btn, 1, wx.EXPAND | wx.RIGHT, 6)
        self._stop_btn = wx.Button(panel, label="Stop")
        self._stop_btn.SetHelpText(
            "Stops the current episode. Enabled only while something is playing or "
            "paused; Play starts playback again. Ctrl+. stops from anywhere."
        )
        self._stop_btn.Bind(wx.EVT_BUTTON, lambda _e: self.podcast_stop())
        buttons.Add(self._stop_btn, 1, wx.EXPAND | wx.RIGHT, 6)
        self._favorite_toggle_btn = wx.Button(panel, label="Add to &Favorites")
        self._favorite_toggle_btn.SetHelpText(
            "Adds the playing podcast to Favorites, or removes it if already there. "
            "Disabled when there is no playing podcast."
        )
        self._favorite_toggle_btn.Enable(False)
        self._favorite_toggle_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_favorite_toggle())
        buttons.Add(self._favorite_toggle_btn, 1, wx.EXPAND | wx.RIGHT, 6)
        self._unfollow_btn = wx.Button(panel, label="&Unfollow")
        self._unfollow_btn.SetHelpText(
            "Stops following the podcast named on the button, the one selected in "
            "the library. Asks first, says what happens to anything downloaded, "
            "and Ctrl+Z puts it back."
        )
        self._unfollow_btn.Enable(False)
        self._unfollow_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_unfollow_button())
        buttons.Add(self._unfollow_btn, 1, wx.EXPAND | wx.RIGHT, 6)
        add_button = wx.Button(panel, label="Add Podcast...")
        add_button.SetHelpText(
            "Opens Add Podcast, to find a podcast by name in a directory or follow "
            "one by its feed address. Ctrl+N opens it from anywhere."
        )
        add_button.Bind(wx.EVT_BUTTON, lambda _e: self._podcast_open_add_dialog())
        buttons.Add(add_button, 1, wx.EXPAND | wx.RIGHT, 6)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        from quill.ui.podcasts.main_chapter_controls import append_main_chapter_controls

        append_main_chapter_controls(self, panel, root)

        # 4.6: the status bar, last in the panel and last in the tab order, and
        # it refuses Tab focus until F6.
        from quill.ui.podcasts.status_bar import CastStatusBar

        self._cast_status_bar = CastStatusBar(self)
        root.Add(self._cast_status_bar.build(panel), 0, wx.EXPAND | wx.ALL, 4)
        self._cast_status_bar.set_visible(
            bool(getattr(self._podcast_history, "show_status_bar", True))
            and self._cast_area_enabled("status_bar")
        )

        panel.SetSizer(root)
        # Give Cast an explicit frame layout. Profile changes show and hide
        # controls after construction; relying on wxFrame's implicit sole-child
        # resizing can leave the panel and its book at their construction size.
        frame_layout = wx.BoxSizer(wx.VERTICAL)
        frame_layout.Add(panel, 1, wx.EXPAND)
        self.frame.SetSizer(frame_layout)
        self._main_panel = panel
        from quill.ui.podcasts.interface_profiles import refresh_buttons

        refresh_buttons(self)
        panel.Enable(not getattr(self, "_podcast_library_loading", False))
        self._rebuild_places()
        self._reload_library_tree()
        self._refresh_transport_controls()
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._on_main_char_hook)
        self.frame.Bind(wx.EVT_KEY_UP, self._on_main_key_up)
        # Losing the window must end a scan: a listener left at four times
        # speed because they alt-tabbed mid-hold has no way to know why.
        self.frame.Bind(wx.EVT_ACTIVATE, self._on_main_activate)
        from quill.ui.podcasts.scan_hold_control import ScanHoldController

        self._scan_hold = ScanHoldController(self, parent=self.frame)
        self._select_default_launch_view()

    # -- the notes pane follows the cursor ------------------------------------ #

    def _on_cast_content_selected(self, event: Any) -> None:
        if (
            getattr(self, "_cast_closed", False)
            or getattr(self, "_cast_closing", False)
            or getattr(self, "_cast_list_mutating", False)
            or window_is_going(self.frame)
        ):
            event.Skip()
            return
        if not getattr(self, "_cast_tree_mutating", False):
            self._cast_cursor_revision = int(getattr(self, "_cast_cursor_revision", 0)) + 1
        from quill.ui.podcasts.episode_cursor_ui import remember_feed_cursor

        remember_feed_cursor(self)
        if not getattr(self, "_cast_selection_refresh_pending", False):
            self._cast_selection_refresh_pending = True

            def refresh() -> None:
                self._cast_selection_refresh_pending = False
                if (
                    getattr(self, "_cast_closed", False)
                    or getattr(self, "_cast_closing", False)
                    or window_is_going(self.frame)
                ):
                    return
                self._refresh_selection_buttons()

            # Finish native selection before changing accessible button labels.
            call_after = getattr(self._wx, "CallAfter", None)
            if callable(call_after):
                call_after(refresh)
            else:
                refresh()
        later = getattr(self, "_cast_notes_later", None)
        if later is not None:
            later.Stop()
        call_later = getattr(self._wx, "CallLater", None)
        if callable(call_later):
            self._cast_notes_later = call_later(120, self._refresh_notes_pane)
        else:
            self._refresh_notes_pane()
        event.Skip()

    def _refresh_notes_pane(self) -> None:
        """The pane follows the library cursor: an episode's notes, a podcast's
        description, or a sentence saying what to select."""
        pane = getattr(self, "_notes_pane", None)
        frame = getattr(self, "frame", None)
        if (
            pane is None
            or getattr(self, "_cast_closed", False)
            or getattr(self, "_cast_closing", False)
            or (frame is not None and window_is_going(frame))
        ):
            return
        later = getattr(self, "_cast_notes_later", None)
        if later is not None:
            later.Stop()
            self._cast_notes_later = None
        pair = self._selected_episode()
        if pair is not None:
            show, episode = pair
            content = (
                str(episode.description or ""),
                str(episode.title),
                str(show.title),
            )
        else:
            show = self._selected_show()
            content = (
                (str(show.description), str(show.title), str(show.title))
                if show is not None and str(show.description or "").strip()
                else ("", "", "")
            )
        if content == getattr(self, "_cast_notes_content", None):
            return
        self._cast_notes_content = content
        html, title, podcast = content
        if not title:
            pane.set_placeholder("Select an episode to read its show notes here.")
        elif len(html) <= 16_384:
            pane.set_notes(html, title=title, podcast=podcast)
        else:
            from quill.core.podcasts.notes_render import render_notes

            pane.set_placeholder("Preparing show notes...")

            def rendered(_operation: str, document: Any) -> None:
                if (
                    content == getattr(self, "_cast_notes_content", None)
                    and not getattr(self, "_cast_closed", False)
                    and not getattr(self, "_cast_closing", False)
                    and self.frame
                    and not self.frame.IsBeingDeleted()
                ):
                    pane.set_document(document, html=html, title=title, podcast=podcast)

            def failed(_operation: str, error: BaseException) -> None:
                if (
                    content != getattr(self, "_cast_notes_content", None)
                    or getattr(self, "_cast_closed", False)
                    or getattr(self, "_cast_closing", False)
                ):
                    return
                self._cast_notes_content = None
                self._announce(f"Could not prepare the show notes. {error}")

            self._task_manager.submit(
                "cast-show-notes",
                lambda **_kwargs: render_notes(html),
                on_success=rendered,
                on_failure=failed,
            )

    def _seek_selected_episode(self, ms: int) -> None:
        """Enter on a timestamp in the pane: seek the playing episode, or start
        the selected one from there."""
        from quill.core.media.timecode import format_spoken

        pair = self._selected_episode()
        if pair is None:
            self._announce("Select an episode first.")
            return
        show, episode = pair
        controller = self._podcast_controller
        state = controller.state
        if state.show_id == show.id and state.episode_guid == episode.guid:
            controller.seek(int(ms))
            self._announce(f"At {format_spoken(int(ms))}.")
            return
        from quill.ui.podcasts.show_actions import start_episode_playback

        if start_episode_playback(
            controller,
            self._podcast_library,
            show,
            episode,
            resume_ms=int(ms),
            announce=self._announce,
        ):
            self._announce(f"Playing {episode.title} from {format_spoken(int(ms))}.")

    def _remember_notes_copy_format(self, fmt: str) -> None:
        history = getattr(self, "_podcast_history", None)
        if history is None:
            return
        history.notes_copy_format = fmt
        saver = getattr(self, "_save_podcast_history", None)
        if callable(saver):
            saver()

    def open_notification_target(self, target: str) -> None:
        """Enter on a notification: select the podcast it was about.

        The other half of the pair Quill Radio implements: one notification
        file, two apps, and each lands the cursor its own way.
        """
        from quill.ui import notification_open

        # A transcript or speech-model notice another app raised opens where it
        # is, in the transcript reader, without moving Cast's own place.
        if notification_open.open_transcription_notice(self, target, source_app="QUILL Cast"):
            return
        self.show_place("podcasts", focus=False)
        notification_open.open_in_cast(self, target)
        self._content.focus()

    def _on_content_context_menu(self, event: object) -> None:
        from quill.ui.podcasts.context_menus import episode_row_menu, podcast_row_menu

        selected = self._list_selected_data()
        if selected is None:
            return
        kind = selected[0]
        if kind == "episode":
            episode_row_menu(self)
        elif kind == "show":
            podcast_row_menu(self)
        elif kind == "collection":
            from quill.ui.podcasts.context_menus import collection_row_menu

            collection_row_menu(self, selected)
        elif kind == "notice":
            self._on_notice_context_menu(selected[1])
        elif kind == "playlist":
            from quill.ui.podcasts.context_menus import playlist_row_menu

            playlist_row_menu(self, selected[1])
        if hasattr(event, "Skip"):
            event.Skip(False)

    def _on_notice_context_menu(self, notice_id: str) -> None:
        menu = wx.Menu()
        for label, handler in (
            ("&Open\tEnter", lambda: self._open_notice(notice_id)),
            ("&Play Now\tCtrl+Enter", lambda: self._notice_verb(notice_id, "play")),
            ("Add to &Queue\tSpace", lambda: self._notice_verb(notice_id, "queue")),
            ("Mark &Read", lambda: self._mark_notice_read(notice_id)),
            ("Mark All as R&ead", self.mark_all_notices_read),
            ("Re&move\tDelete", lambda: self._dismiss_notice(notice_id)),
            ("&Clear List", self.clear_all_notices),
        ):
            item = menu.Append(wx.ID_ANY, label)
            menu.Bind(wx.EVT_MENU, lambda _e, h=handler: h(), item)
        try:
            self._episodes.PopupMenu(menu)
        finally:
            menu.Destroy()

    def _on_main_char_hook(self, event: wx.KeyEvent) -> None:
        """Handle main-window navigation and pass list typeahead through.

        One hook rather than two: two EVT_CHAR_HOOK bindings on the same
        window means only one of them decides whether the key travels on, and
        which one wins is an implementation detail nobody should depend on.
        """
        if (
            event.GetKeyCode() == wx.WXK_F4
            and event.AltDown()
            and getattr(self._podcast_history, "alt_f4_to_tray", False)
            and self._cast_area_enabled("tray")
        ):
            self._send_to_tray()
            return
        # F6 moves into the status bar and a second F6 hands focus back, the same
        # region key the QUILL editor and Quill Radio use. Before the scan hold and
        # list typeahead because it is a navigation key.
        if (
            event.GetKeyCode() == wx.WXK_F6
            and not event.AltDown()
            and not event.ControlDown()
            and self._cast_focus_status_bar()
        ):
            return
        from quill.ui.podcasts.arrange import handle_key

        if handle_key(self, event):
            return
        extension = getattr(self, "_cast_extension_key", None)
        if callable(extension) and extension(event):
            return  # Ctrl+Home, Shift+Space (qc.md section 18)
        # Playback keys live in Now Playing. Let letters reach the focused list
        # so wx and screen readers can jump to a row by its first letter.
        event.Skip()

    def _on_main_key_up(self, event: wx.KeyEvent) -> None:
        """End a scan the moment the key actually comes up.

        The watchdog timer would end it anyway; this only makes the drop back
        immediate rather than up to the grace window late.
        """
        scan = getattr(self, "_scan_hold", None)
        if scan is not None and scan.is_scanning and event.GetKeyCode() == wx.WXK_RIGHT:
            scan.stop()
        event.Skip()

    def _on_main_activate(self, event: wx.ActivateEvent) -> None:
        if not event.GetActive():
            scan = getattr(self, "_scan_hold", None)
            if scan is not None:
                scan.stop()
        event.Skip()

    def _cast_focus_status_bar(self) -> bool:
        """F6: into the bar, or back out of it. True when the key was used.

        Returns a bool rather than swallowing unconditionally, so F6 still travels
        on when the bar is hidden -- a key that silently does nothing is worse than
        one that does what it always did.
        """
        bar = getattr(self, "_cast_status_bar", None)
        if bar is None or not bar.is_shown():
            return False
        if bar.has_focus():
            bar._leave_bar()  # noqa: SLF001 - the bar owns its own exit path
            return True
        bar.focus_bar(return_focus=self._content.control)
        return True

    def _refresh_cast_status_bar(self) -> None:
        """Redraw the bar's readouts. Called wherever the transport refreshes.

        Never raises: a readout that cannot be computed must not take down the
        thing that changed, and the bar is the least important surface in the
        window by definition.
        """
        for _step in self._cast_status_bar_chunks():
            pass

    def _cast_status_bar_chunks(self) -> Generator[None]:
        bar = getattr(self, "_cast_status_bar", None)
        if bar is None:
            return
        try:
            yield from bar.refresh_chunks()
        except Exception:  # noqa: BLE001 - a stale readout is not worth a crash
            logger.exception("Could not refresh the Cast status bar")
