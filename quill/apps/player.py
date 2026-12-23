"""QUILL Player -- the accessible media/audiobook player as a standalone app.

A tray-resident QuillVille window that plays audiobooks and audio files with
chapter navigation, resume, bookmarks, and a precise "Go to Position (H:M:S)"
command. It reuses the exact same building blocks QUILL hosts: the accessible
transport panel (:class:`quill.ui.audio_studio.player_panel.PlayerPanel`), the
pure bookmark store (:class:`quill.core.media.bookmarks.BookmarkStore`), the
resume-position store, and the Go-to-Position dialog -- so there is one player,
surfaced both inside QUILL and here.

Bootstrap mirrors the sibling apps (Converter / Radio / Weather): single-instance
via ``core.ipc`` and an :class:`~quill.ui.app_shell.AppShellFrame` host that
supplies ``_announce`` / ``_show_modal_dialog`` / tray / updates.

QUILL Player 2.0 (``player.md`` at the repository root): the window opens on
the Deck (:mod:`quill.apps.player_deck`), the Playlist follows it
(:mod:`quill.apps.player_playlist`), and the Winamp keys run both.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import wx

from quill.apps import player_close, player_first_task
from quill.apps.player_address import PlayerAddressMixin, hand_over, launch_arguments
from quill.apps.player_ai import PlayerAiMixin
from quill.apps.player_bookmarks import PlayerBookmarksMixin
from quill.apps.player_deck import PlayerDeckMixin
from quill.apps.player_jumps import PlayerJumpsMixin
from quill.apps.player_layout import TABS_SHOWN_KEY, PlayerLayoutMixin, pane_shown
from quill.apps.player_media_keys import PlayerMediaKeysMixin
from quill.apps.player_menus import MediaPlayerMenuMixin
from quill.apps.player_playlist import PlayerPlaylistMixin
from quill.apps.player_speed_keys import PlayerSpeedKeysMixin
from quill.apps.player_winamp_switches import PlayerWinampSwitchesMixin
from quill.core.media import DspSettings, build_audio_filters, format_spoken
from quill.core.media.bookmarks import BookmarkStore
from quill.core.media.daisy import contained_headings, resolve_within, unsupported_headings
from quill.core.media.folder_book import open_folder_book
from quill.core.media.player_playlist import track_item
from quill.core.media.playlist_availability import payload_path, play_payload
from quill.core.media.progress_words import percent_phrase
from quill.core.podcasts.chapter_words import chapter_report_line
from quill.core.speech.chapter_io import format_timestamp
from quill.ui.accessible_names import set_accessible_name
from quill.ui.app_shell import AppShellFrame
from quill.ui.dialog_contract import apply_listbox_activation
from quill.ui.dpi import dip_size
from quill.ui.media.listen_mixin import MediaListenMixin
from quill.ui.media.note_cue_actions import NoteCuesMixin
from quill.ui.media.now_playing_apps import refresh_player_card
from quill.ui.media.winamp_classic import WinampClassicMixin
from quill.ui.media.winamp_mixin import MediaWinampKeysMixin
from quill.ui.spoken_name import set_spoken_name

_TITLE = "QUILL Player"  # was Quill Media Player; ids, data and AppId keep "player"
_VERSION = "2.0.0"
_BUILD = 1  # this version's build (docs/release/RELEASE.md, "Build numbers")
_REPO = "Community-Access/quill"
_IPC_SLOT = "player"

#: libmpv delivers audio effects (DSP) and wider format reach when present;
#: playback falls back to wx.media without it. Contract: app-profiles.json.
OPTIONAL_COMPONENTS: tuple[str, ...] = ("mpv",)

_OPEN_WILDCARD = (
    "Audio and audiobook files|*.mp3;*.m4b;*.m4a;*.aac;*.ogg;*.oga;*.opus;*.flac;"
    "*.wav;*.wma;*.aiff;*.aif|All files (*.*)|*.*"
)


class QuillMediaPlayerFrame(
    PlayerWinampSwitchesMixin,  # first: it answers X and Shift+V over the Deck's rule
    MediaPlayerMenuMixin,
    PlayerAddressMixin,
    PlayerBookmarksMixin,
    PlayerJumpsMixin,
    PlayerMediaKeysMixin,
    WinampClassicMixin,
    PlayerLayoutMixin,
    PlayerDeckMixin,
    PlayerSpeedKeysMixin,
    PlayerPlaylistMixin,  # before the Winamp keys: it owns the order's saved prefs
    MediaListenMixin,
    NoteCuesMixin,
    MediaWinampKeysMixin,
    AppShellFrame,
    PlayerAiMixin,
):
    """A standalone, tray-resident media player window."""

    _STATUS_LABELS = ("State", "Position", "Chapter", "Sleep", "Backend")

    def __init__(
        self, *, safe_mode: bool = False, initial_paths: list[Path | str] | None = None
    ) -> None:
        self._init_app_shell(
            _TITLE, safe_mode=safe_mode, size=dip_size(None, 620, 520), app_id="player"
        )
        # F1 context help with the Media Player's authored purpose catalogue.
        # The app shell already activated the shared engine (provider +
        # dialog-contract hook + main-frame F1); this re-activation swaps in
        # the player's window-purpose resolver so the authored paragraphs
        # lead every answer instead of the generic sentence
        # (GATE-PLAYER-HELP, 2026-08-27).
        from quill.ui.media import context_help

        context_help.activate()
        from quill.ui.window_menu import WindowManager

        self._windows = WindowManager(wx)
        self._book_path: Path | None = None
        self._book_key = ""
        self._chapters: list = []
        # (title, payload, depth) per heading; payload is ("seek", ms) for an
        # in-file position or ("load", url) for a separate track. depth drives the tree.
        self._chapter_nodes: list[tuple[str, tuple[str, object], int]] = []
        self._mini_player: wx.Frame | None = None
        # Ordered separate-file tracks for continuous play (auto-advance).
        self._playlist: list[tuple[str, tuple[str, object]]] = []
        self._playlist_index = -1
        self._sleep_eoc = False  # armed "stop at end of chapter"
        self._sleep_eoc_from = -1
        self._bookmarks = BookmarkStore()
        self._magical = False
        self._compact = False
        # Hands-free voice capture (offline; reuses #617's mic + Whisper stack).
        self._voice_services: Any = None
        self._listening = False
        self._listen_timer: wx.Timer | None = None
        self._listen_menu_item: Any = None
        self._listen_last_toggle = 0.0
        # The AI rows and the two recaps read their keys from APP_KEYMAPS.
        self._apply_app_keymap("player")
        self._build_menu_bar()
        self._build_main_panel()
        self._apply_saved_layout()  # minimal until you show more (player_layout)
        self._ensure_tray_icon(self._build_tray_menu, tooltip=_TITLE)
        self._start_media_keys()  # Play/Pause, Stop, Next, Previous (player_media_keys)
        self._start_show_hide_key("player")  # none until chosen (family_chords.py)
        # Persist the listening position periodically so resume works next launch.
        self._resume_timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._save_resume(), self._resume_timer)
        self._resume_timer.Start(15_000)
        self._sleep_timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._on_sleep_fired(), self._sleep_timer)
        # Closing saves the place and stops the clocks (qc.md F-12).
        self.frame.Bind(wx.EVT_CLOSE, lambda e: player_close.on_player_close(self, e))
        # A file path or an https address (player_address.py); a second launch
        # hands its own over through the same door.
        self._open_launch_arguments(str(raw) for raw in initial_paths or [])
        self._start_handover_poll()

    # -- menu bar --------------------------------------------------------------

    def _build_tray_menu(self, menu: wx.Menu) -> None:
        """Nothing of its own, and that is the whole entry (#1465).

        The shared tray menu already opens with "Show <title>" and closes with
        "Exit <title>". This used to add a second row that did the same thing as
        the first -- and did not even do it, because it was bound on the frame,
        which is not where a tray menu's commands are routed.
        """
        return

    def _choose_output_device(self) -> None:
        """Playback > Audio Output Device...: which sound card to play through."""
        from quill.ui.media.output_device import choose_output_device

        choose_output_device(self)

    def audio_output_binding(self) -> object | None:
        """Which engine and which saved device are this app's -- see
        :mod:`quill.ui.media.output_device_apps`, where every app's answer
        lives beside the picker that asks for it."""
        from quill.ui.media.output_device_apps import media_player_binding

        return media_player_binding(self)

    # -- main panel ------------------------------------------------------------

    def _build_main_panel(self) -> None:
        from quill.ui.audio_studio.player_panel import PlayerPanel
        from quill.ui.media.output_device_apps import (
            MEDIA_PLAYER_DEVICE_KEY,
            MEDIA_PLAYER_PREFS,
            read_device_pref,
        )
        from quill.ui.media.player_access_keys import PLAYER_PANEL_LABELS

        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)

        player_first_task.build(self, panel, root)  # FUX-09: first in the Tab order
        # The Deck, then the Playlist (player.md 3.1); Up Next will follow it.
        self._build_deck(panel, root)
        self._build_playlist(panel, root)
        self._player = PlayerPanel(
            panel,
            announce=self._announce,
            on_finished=self._on_finished,
            output_device=read_device_pref(MEDIA_PLAYER_PREFS, MEDIA_PLAYER_DEVICE_KEY),
            labels=PLAYER_PANEL_LABELS,  # GATE-15: never a menu bar letter (todo 49)
        )
        root.Add(self._player, 0, wx.EXPAND | wx.ALL, 8)
        self._now_playing = wx.TextCtrl(
            panel, style=wx.TE_READONLY | wx.TE_MULTILINE, size=dip_size(panel, -1, 44)
        )
        set_accessible_name(self._now_playing, "Now playing")
        set_spoken_name(self._now_playing, "Now playing")
        self._now_playing.SetHelpText(
            "The title of the open book or file, as read-only text you can "
            "arrow through and copy. It fills in when you open something; "
            "nothing is typed here."
        )
        player_first_task.attach(self)  # FUX-09: the first-task line follows it
        root.Add(self._now_playing, 0, wx.EXPAND | wx.ALL, 8)

        notebook = wx.Notebook(panel)

        # Chapters page -- a tree so multi-level (DAISY) headings keep their
        # hierarchy; flat MP3/M4B chapters render as a single level.
        ch_page = wx.Panel(notebook)
        ch_page.SetName("Chapters")
        ch_sizer = wx.BoxSizer(wx.VERTICAL)
        self._chapter_tree = wx.TreeCtrl(
            ch_page,
            name="Chapters",
            style=wx.TR_HIDE_ROOT | wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_SINGLE,
        )
        set_accessible_name(self._chapter_tree, "Chapters")
        set_spoken_name(self._chapter_tree, "Chapters")
        self._chapter_tree.SetHelpText(
            "The book's table of contents. Enter on a heading jumps playback "
            "there -- a seek within the current file, or the right section "
            "file of a multi-file book. DAISY books keep their heading "
            "levels; flat MP3 or M4B chapters are a single level."
        )
        self._chapter_root = self._chapter_tree.AddRoot("Chapters")
        self._chapter_tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._on_chapter_activate)
        ch_sizer.Add(self._chapter_tree, 1, wx.EXPAND | wx.ALL, 6)
        ch_page.SetSizer(ch_sizer)
        notebook.AddPage(ch_page, "Chapters")

        # Bookmarks page.
        bm_page = wx.Panel(notebook)
        bm_page.SetName("Bookmarks")
        bm_sizer = wx.BoxSizer(wx.VERTICAL)
        self._bookmarks_list = wx.ListBox(bm_page, name="Bookmarks")
        set_accessible_name(self._bookmarks_list, "Bookmarks")
        set_spoken_name(self._bookmarks_list, "Bookmarks")
        self._bookmarks_list.SetHelpText(
            "Your bookmarks in this book, each with its note and position. "
            "Enter jumps playback to the highlighted bookmark; a bookmark "
            "with a note is read aloud when playback reaches it again."
        )
        apply_listbox_activation(self._bookmarks_list, self._on_bookmark_activate)
        bm_sizer.Add(self._bookmarks_list, 1, wx.EXPAND | wx.ALL, 6)
        bm_row = wx.BoxSizer(wx.HORIZONTAL)
        self._add_bm_btn = wx.Button(bm_page, label="Add Book&mark")
        self._add_bm_btn.SetHelpText(
            "Drop a bookmark here. Add Bookmark with Note (Bookmarks menu, "
            "Ctrl+Shift+B) adds words to it."
        )
        self._remove_bm_btn = wx.Button(bm_page, label="Remove Boo&kmark")
        self._remove_bm_btn.SetHelpText(
            "Delete the highlighted bookmark from this book; the audio and your place stay."
        )
        self._add_bm_btn.Bind(wx.EVT_BUTTON, self._on_add_bookmark)
        self._remove_bm_btn.Bind(wx.EVT_BUTTON, self._on_remove_bookmark)
        bm_row.Add(self._add_bm_btn, 0, wx.RIGHT, 6)
        bm_row.Add(self._remove_bm_btn, 0)
        bm_sizer.Add(bm_row, 0, wx.ALL, 6)
        bm_page.SetSizer(bm_sizer)
        notebook.AddPage(bm_page, "Bookmarks")

        # Audio (equalizer & effects) page -- a reusable, under-cap panel.
        from quill.ui.media.audio_dsp_panel import AudioDspPanel

        self._dsp_panel = AudioDspPanel(notebook, on_change=self._apply_dsp)
        notebook.AddPage(self._dsp_panel, "Audio")

        notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_page_changed)
        self._notebook = notebook
        root.Add(notebook, 1, wx.EXPAND | wx.ALL, 8)
        # Which AI is in use (codex.md decision 19); Enter opens Choose Your AI.
        self._build_ai_line(panel, root)

        panel.SetSizer(root)
        self._main_panel = panel

        # Winamp transport keys (item 13); the mixin skips text fields.
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._on_winamp_char_hook)

        # A rich multi-field status bar (State / Position / Chapter / Sleep / Backend),
        # reviewable field-by-field with F6 (the QUILL status-bar pattern).
        status = self.frame.GetStatusBar() or self.frame.CreateStatusBar()
        status.SetFieldsCount(len(self._STATUS_LABELS))
        self._status_field_index = 0
        self._status_timer = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, lambda _e: self._update_status_line(), self._status_timer)
        self._status_timer.Start(1_000)

    def _focus_initial_control(self) -> None:
        player_first_task.focus_initial(self)  # what begins, or the transport (FUX-09)

    def _on_page_changed(self, event: Any) -> None:
        page = event.GetSelection()
        name = self._notebook.GetPageText(page) if page != wx.NOT_FOUND else ""
        if name == "Chapters":
            self._announce(f"Chapters, {len(self._chapter_nodes)} headings")
        elif name == "Bookmarks":
            self._announce(f"Bookmarks, {self._bookmarks_list.GetCount()} items")
        else:
            self._announce(name)
        event.Skip()

    def _apply_dsp(self, settings: DspSettings) -> None:
        if self._player.apply_audio_filters(build_audio_filters(settings)):
            self._announce("Audio effects applied.")
        else:
            self._announce("Audio effects need the libmpv engine.")

    def _refresh_chapters(self) -> None:
        tree = self._chapter_tree
        tree.DeleteChildren(self._chapter_root)
        # Map depth -> the most recent item at that depth, to nest children.
        parents: dict[int, Any] = {0: self._chapter_root}
        for title, payload, depth in self._chapter_nodes:
            parent = parents.get(depth - 1, self._chapter_root)
            if payload[0] == "seek":
                label = f"{title} - {format_timestamp(int(payload[1]))}"  # type: ignore[arg-type]
            else:
                label = title
            item = tree.AppendItem(parent, label)
            tree.SetItemData(item, payload)
            parents[depth] = item
            for deeper in [d for d in parents if d > depth]:
                del parents[deeper]
        tree.ExpandAll()

    def _status_values(self) -> list[tuple[str, str]]:
        """The (label, value) pair for each status field, in order."""
        if self._book_path is None:
            return [(label, "-") for label in self._STATUS_LABELS]
        try:
            playing = self._player.is_playing()
        except Exception:  # noqa: BLE001
            playing = False
        position = self._player.playhead_ms()
        length = self._player.length_ms()
        pos_text = format_timestamp(position)
        if length > 0:  # the percentage last, floored (core/media/progress_words.py)
            pos_text += f" / {format_timestamp(length)}, {percent_phrase(position, length)}"
        chapter_index = self._player.current_chapter_index()
        if self._chapters and chapter_index >= 0:  # title first (chapter_words.py)
            chapter = chapter_report_line(self._chapters, chapter_index)
        else:
            chapter = "-"
        values = [
            "Playing" if playing else "Paused",
            pos_text,
            chapter,
            "On" if self._sleep_timer.IsRunning() else "Off",
            "libmpv" if self._player.supports_dsp() else "wx.media",
        ]
        return list(zip(self._STATUS_LABELS, values, strict=False))

    def _update_status_line(self) -> None:
        try:
            status = self.frame.GetStatusBar()
            if status is not None:
                for index, (_label, value) in enumerate(self._status_values()):
                    status.SetStatusText(value, index)
            self._announce_reached_notes()
            self._refresh_playlist()
            self._refresh_deck()  # silent: the reader is never told the clock moved
            # End-of-chapter sleep: pause when we cross into the next chapter.
            if self._sleep_eoc and self._chapters:
                current = self._player.current_chapter_index()
                if current > self._sleep_eoc_from:
                    self._sleep_eoc = False
                    self._player.pause()
                    self._save_resume()
                    self._announce("End of chapter. Paused. Goodnight.")
        except Exception:  # noqa: BLE001 - a status update must never break playback
            pass

    def _read_status_bar(self) -> None:
        parts = [f"{label}: {value}" for label, value in self._status_values()]
        self._announce(". ".join(parts))

    def _review_next_field(self) -> None:
        values = self._status_values()
        self._status_field_index = (self._status_field_index + 1) % len(values)
        label, value = values[self._status_field_index]
        self._announce(f"{label}: {value}")

    # -- book loading ----------------------------------------------------------

    def _on_open_file(self, _event: Any) -> None:
        with wx.FileDialog(
            self.frame,
            "Open an audio file or audiobook",
            wildcard=_OPEN_WILDCARD,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            self._load_book(Path(picker.GetPath()))

    def _on_open_folder(self, _event: Any) -> None:
        with wx.DirDialog(self.frame, "Open a folder as a book") as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            folder = Path(picker.GetPath())
        if not open_folder_book(self, folder):
            self._show_message_box("No audio files were found in that folder.", _TITLE)

    def _on_open_daisy(self, _event: Any) -> None:
        with wx.FileDialog(
            self.frame,
            "Open a DAISY book (choose its .ncx)",
            wildcard="DAISY navigation (*.ncx)|*.ncx|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as picker:
            if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return
            self._load_daisy(Path(picker.GetPath()))

    def _load_daisy(self, ncx: Path, *, quiet: bool = False) -> None:
        from quill.core.media import parse_ncx, resolve_heading_times

        try:
            headings = parse_ncx(ncx.read_text(encoding="utf-8", errors="replace"))
        except Exception as error:  # noqa: BLE001 - surfaced to the user
            self._show_message_box(f"Could not read the DAISY navigation.\n\n{error}", _TITLE)
            return
        root_dir = ncx.parent

        def load_smil(name: str) -> str | None:
            # The src is the book's own text: keep it inside the book folder (no UNC).
            candidate = resolve_within(root_dir, name)
            if candidate is None or not candidate.is_file():
                return None
            return candidate.read_text(encoding="utf-8", errors="replace")

        resolved = resolve_heading_times(headings, load_smil)
        chapters, nodes, audio_path = self._daisy_build(resolved, root_dir)
        left_out = _daisy_left_out(len(unsupported_headings(resolved, root_dir)))
        if audio_path is None or not audio_path.is_file():
            self._show_message_box(
                f"No playable audio was found for this DAISY book.{left_out}", _TITLE
            )
            return
        from quill.core.paths import app_data_dir
        from quill.core.speech.listening_positions import load_position_ms

        resume = load_position_ms(app_data_dir(), audio_path)  # it never resumed (FUX-01)
        if not self._player.load(str(audio_path), chapters, resume_ms=resume):
            self._show_message_box(f"Could not play {audio_path.name}.", _TITLE)
            return
        self._book_path = audio_path
        self._book_key = str(ncx)
        self._chapters = chapters
        self._chapter_nodes = nodes
        self._set_playlist_from_nodes()
        if not self._playlist:  # a one-file DAISY book is a Playlist of one book
            self._replace_playlist([(ncx.stem, ("track", (str(audio_path), 0)))], whole_book=True)
        self._remember_playlist_source(ncx)
        self._now_playing.SetValue(ncx.stem)
        refresh_player_card(self, title=ncx.stem)
        self._refresh_chapters()
        self._refresh_bookmarks()
        self._set_status(f"DAISY book: {ncx.stem}")
        if not quiet:  # quiet: a Scribe result says it in its own sentence (8.3)
            self._announce(f"DAISY book opened. {len(resolved)} headings.{left_out}")

    @staticmethod
    def _daisy_build(
        resolved: list, root_dir: Path
    ) -> tuple[list, list[tuple[str, tuple[str, object], int]], Path | None]:
        """Build chapter markers, tree nodes, and the first audio file for a DAISY book.

        Single-audio books get ``("seek", ms)`` nodes; a book split across several
        audio files gets ``("track", (path, ms))`` nodes that load the right file
        and park at the offset. ``depth`` drives the tree so a multi-level table of
        contents keeps its hierarchy.
        """
        from quill.core.speech.chapters import Chapter

        timed = [h for h in contained_headings(resolved, root_dir) if h.time_ms is not None]
        if not timed:
            return [], [], None
        multi = len({h.audio_src for h in timed}) > 1
        first_file = timed[0].audio_src
        first_headings = sorted(
            (h for h in timed if h.audio_src == first_file), key=lambda h: h.time_ms or 0
        )
        chapters = []
        for index, heading in enumerate(first_headings):
            start = int(heading.time_ms or 0)
            if index + 1 < len(first_headings):
                end = int(first_headings[index + 1].time_ms or start)
            else:
                end = start + 3_600_000
            title = heading.title or f"Heading {index + 1}"
            chapters.append(
                Chapter(index=index, title=title, start_ms=start, end_ms=max(end, start + 1_000))
            )
        nodes: list[tuple[str, tuple[str, object], int]] = []
        for heading in timed:
            title = heading.title or "Heading"
            offset = int(heading.time_ms or 0)
            if multi:
                payload: tuple[str, object] = ("track", (str(root_dir / heading.audio_src), offset))
            else:
                payload = ("seek", offset)
            nodes.append((title, payload, heading.depth))
        return chapters, nodes, root_dir / first_file

    def _load_book(self, path: Path) -> None:
        from quill.core.paths import app_data_dir
        from quill.core.speech.listening_positions import load_position_ms

        resume = load_position_ms(app_data_dir(), path)
        chapters = self._read_chapters(path)
        if not self._player.load(str(path), chapters, resume_ms=resume):
            self._show_message_box(f"Could not open {path.name}.", _TITLE)
            return
        self._book_path = path
        self._book_key = str(path)
        self._chapters = chapters
        self._chapter_nodes = [(c.title, ("seek", int(c.start_ms)), 1) for c in chapters]
        self._set_playlist_from_nodes()
        if not self._playlist:  # one file is a Playlist of one; a folder book adds more
            self._replace_playlist([track_item(path)], whole_book=False)
        self._remember_playlist_source(path)
        self._now_playing.SetValue(path.stem)
        # Windows' own now-playing card; silent by design (GATE-13).
        refresh_player_card(self, title=path.stem)
        self._refresh_chapters()
        self._refresh_bookmarks()
        self._set_status(f"Loaded {path.name}")
        if self._magical and resume > 0:
            self._announce(self._welcome_back(resume))

    def _welcome_back(self, resume_ms: int) -> str:
        """A spoken welcome-back recap: chapter (if known) + where you left off."""
        where = format_spoken(resume_ms)
        chapter = self._chapter_title_at(resume_ms)
        if chapter:
            return f"Welcome back. {chapter}, resuming at {where}."
        return f"Welcome back. Resuming at {where}."

    def _chapter_title_at(self, ms: int) -> str:
        """The title of the chapter containing ``ms``, or '' when unknown."""
        best = ""
        for chapter in self._chapters:
            if getattr(chapter, "start_ms", 0) <= ms:
                best = getattr(chapter, "title", "") or best
            else:
                break
        return best

    @staticmethod
    def _read_chapters(path: Path) -> list:
        """Best-effort chapter extraction (ID3 / M4B); empty on any failure."""
        try:
            from quill.core.speech.audiobook import read_chapters

            return read_chapters(path)
        except Exception:  # noqa: BLE001 - a book without readable chapters still plays
            return []

    def _on_finished(self) -> None:
        # Continuous play by the shared order rules: repeat, shuffle, stop after.
        self._after_track_finished()

    def _play_payload(self, payload: tuple, title: str, *, autoplay: bool) -> bool:
        self._save_resume()  # the file being left keeps its own place (FUX-01)
        ok, said = play_payload(self._player, payload, title, autoplay=autoplay)
        self._set_status(said)
        if not ok:
            self._announce(said)
            return False
        path = payload_path(payload)
        if path and "://" not in path:  # a LibriVox address is not a file
            self._book_path = Path(path)
        return True

    def _play_track_node(self, payload: tuple, title: str) -> None:
        for index, (_title, node_payload) in enumerate(self._playlist):
            if node_payload == payload:
                self._playlist_index = index
                break
        self._play_payload(payload, title, autoplay=True)

    # -- sleep timer & view toggles -------------------------------------------

    def _on_set_sleep(self, event: Any) -> None:
        minutes = self._sleep_minutes_by_id.get(event.GetId(), 0)
        self._sleep_timer.Stop()
        self._sleep_eoc = False
        if minutes == -1:
            self._sleep_eoc = True
            self._sleep_eoc_from = self._player.current_chapter_index()
            self._announce("Sleep at the end of this chapter.")
        elif minutes > 0:
            self._sleep_timer.StartOnce(minutes * 60 * 1_000)
            self._announce(f"Sleep timer set for {minutes} minutes.")
        else:
            self._announce("Sleep timer off.")

    def _on_sleep_fired(self) -> None:
        self._player.pause()
        self._save_resume()
        self._announce("Sleep timer: paused. Goodnight.")

    # -- voice commands --------------------------------------------------------

    def _on_voice_command(self, _event: Any) -> None:
        """Say-or-type a natural command; parse it and carry it out.

        The command grammar (``core.media.voice``) and its dispatch
        (``ui.media.voice_control``) are engine-free and unit-tested. This entry
        is keyboard- and OS-dictation-friendly today; a hands-free push-to-talk
        recogniser is the documented next step (PRD Section 18, awaits #617).
        """
        from quill.core.media.voice import parse_voice_command
        from quill.ui.media.voice_control import apply_voice_intent

        prompt = (
            "Say or type a command\n"
            "(e.g. 'skip back thirty', 'next chapter', 'go to 1:20:00', "
            "'bookmark this', 'sleep in twenty'):"
        )
        dialog = wx.TextEntryDialog(self.frame, prompt, "Voice Command")
        try:
            if self._show_modal_dialog(dialog, "Voice Command") != wx.ID_OK:
                return
            phrase = dialog.GetValue()
        finally:
            dialog.Destroy()
        result = apply_voice_intent(self, parse_voice_command(phrase))
        if result:
            self._announce(result)

    def _voice_step_chapter(self, delta: int) -> None:
        """Move one chapter (single-file seek markers) or one track (playlist)."""
        if self._chapters:
            index = self._player.current_chapter_index()
            target = max(0, min(len(self._chapters) - 1, index + delta))
            self._player.play_chapter(target)
        elif self._playlist:
            target = max(0, min(len(self._playlist) - 1, self._playlist_index + delta))
            if target != self._playlist_index:
                self._playlist_index = target
                title, payload = self._playlist[target]
                self._play_payload(payload, title, autoplay=True)

    # Thin hooks the voice dispatcher calls (see ui.media.voice_control).
    def voice_next_chapter(self) -> None:
        self._voice_step_chapter(1)

    def voice_prev_chapter(self) -> None:
        self._voice_step_chapter(-1)

    def voice_add_bookmark(self) -> None:
        self._on_add_bookmark(None)

    def voice_where_am_i(self) -> None:
        self._read_status_bar()

    def voice_summarize(self) -> None:
        self.cmd_player_chapter_summary()

    def voice_recap(self) -> None:
        self.cmd_player_recap()

    def voice_set_sleep(self, minutes: int) -> None:
        self._sleep_timer.Stop()
        self._sleep_eoc = False
        if minutes > 0:
            self._sleep_timer.StartOnce(minutes * 60 * 1_000)

    def voice_sleep_eoc(self) -> None:
        self._sleep_timer.Stop()
        self._sleep_eoc = True
        self._sleep_eoc_from = self._player.current_chapter_index()

    def _on_toggle_compact(self, event: Any) -> None:
        self._compact = event.IsChecked()
        self._now_playing.Show(not self._compact)
        self._notebook.Show(not self._compact and pane_shown(TABS_SHOWN_KEY))
        self._main_panel.Layout()
        self._announce("Compact mode on." if self._compact else "Compact mode off.")

    def _on_toggle_magical(self, event: Any) -> None:
        self._magical = event.IsChecked()
        self._announce("Magical mode on." if self._magical else "Magical mode off.")

    def _on_toggle_ontop(self, event: Any) -> None:
        style = self.frame.GetWindowStyleFlag()
        if event.IsChecked():
            style |= wx.STAY_ON_TOP
        else:
            style &= ~wx.STAY_ON_TOP
        self.frame.SetWindowStyleFlag(style)
        self._announce("Always on top on." if event.IsChecked() else "Always on top off.")

    # -- library & mini-player -------------------------------------------------

    def _set_playlist_from_nodes(self) -> None:
        """Derive the continuous-play track list from the chapter nodes: a book."""
        tracks = [
            (title, payload)
            for title, payload, _depth in self._chapter_nodes
            if payload[0] in ("load", "track")
        ]
        self._replace_playlist(tracks, whole_book=bool(tracks), current=-1)

    def _on_open_mini_player(self, _event: Any) -> None:
        from quill.ui.media.mini_player import MiniPlayerFrame

        if self._mini_player:
            self._mini_player.Raise()
            return
        self._mini_player = MiniPlayerFrame(self.frame, self._player, announce=self._announce)
        self._mini_player.Bind(wx.EVT_CLOSE, self._on_mini_close)
        self._mini_player.Show()

    def _on_mini_close(self, event: Any) -> None:
        self._mini_player = None
        event.Skip()

    def _prompt_text(self, title: str, prompt: str, default: str) -> str | None:
        with wx.TextEntryDialog(self.frame, prompt, title, default) as dialog:
            if dialog.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
                return None
            return dialog.GetValue().strip()

    # -- misc ------------------------------------------------------------------


def main() -> int:
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()  # queued Data Folder move, before any data read
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    start_in_tray = "--tray" in sys.argv
    initial_paths: list[Path | str] = list(launch_arguments(sys.argv[1:]))  # https kept whole
    from quill.core.ipc import (
        enqueue_open_request,
        release_primary_instance,
        try_claim_primary_instance,
    )

    if not try_claim_primary_instance(slot=_IPC_SLOT):
        hand_over(launch_arguments(sys.argv[1:]), enqueue_open_request, slot=_IPC_SLOT)
        return 0

    from quill.core import components

    components.register_running_app("player", OPTIONAL_COMPONENTS)

    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    log_listener = configure_logging(app_data_dir() / "logs")
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    frame = QuillMediaPlayerFrame(safe_mode=safe_mode, initial_paths=initial_paths)
    frame._log_listener = log_listener
    if start_in_tray:
        frame.toggle_window_to_tray()
    else:
        frame.frame.Show()
        frame.frame.Raise()
        wx.CallAfter(frame._focus_initial_control)
    try:
        app.MainLoop()
    finally:
        release_primary_instance(slot=_IPC_SLOT)
        log_listener.stop()
    return 0


def _daisy_left_out(count: int) -> str:
    """The sentence for headings whose audio is outside the book (#4699 D112)."""
    if not count:
        return ""
    noun = "heading points" if count == 1 else "headings point"
    return f" {count} {noun} to audio outside the book folder and were left out."


if __name__ == "__main__":
    raise SystemExit(main())
