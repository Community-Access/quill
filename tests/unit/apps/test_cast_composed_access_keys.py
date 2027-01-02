"""Build the actual Podcasts, Episode, Playback, Transcript and Tools menus,
including rows added by other modules, and check every access letter in each.

Each menu and each submenu is its own access-key namespace (GATE-14); the stub
menus below keep their own labels, so a submenu's rows are checked as a group
of their own and its title is checked in its parent's.
"""

from itertools import count
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps.podcasts_menu import CastMenuBarMixin
from quill.apps.podcasts_routes import CastPlaceRoutesMixin
from quill.apps.podcasts_view_menu import CastViewMenuMixin
from quill.ui.main_frame_podcasts import PodcastsMixin

_ALL_MENUS: list["_Menu"] = []


class _Menu:
    def __init__(self):
        self.labels = []
        self.bindings = []
        self.dividers = []
        self.title = ""
        _ALL_MENUS.append(self)

    def Append(self, item, label):
        name, _, key = label.partition("\t")
        self.labels.append(name)
        if key:
            self.bindings.append((name.replace("&", ""), key))
        return self  # stands in for the wx.MenuItem, which Cast checks directly

    AppendRadioItem = AppendCheckItem = Append

    def AppendSubMenu(self, submenu, label, help_text=""):
        submenu.title = label
        self.labels.append(label)

    def AppendSeparator(self):
        self.dividers.append(len(self.labels))

    def GetMenuItems(self):
        return [SimpleNamespace(GetItemLabel=lambda label=label: label) for label in self.labels]

    def GetMenuItemCount(self):
        return len(self.labels)

    def InsertSeparator(self, position):
        self.dividers.append(position)

    def Bind(self, *args, **kwargs):
        pass

    Check = Enable = Bind


class _Host(CastMenuBarMixin, CastPlaceRoutesMixin, CastViewMenuMixin):
    _wx = wx
    _append_podcast_recent_submenu = PodcastsMixin._append_podcast_recent_submenu

    def __init__(self, advanced):
        self.frame = Mock()
        self.commands = Mock()
        self.features = Mock()
        self._safe_mode = False
        self._binding_for = lambda command: ""
        self._cast_area_enabled = lambda area: True
        self._cast_shows_row = lambda row: advanced
        self._podcast_history = SimpleNamespace(
            resume_on_launch=False,
            episodes=[SimpleNamespace(episode_title="A & B", show_title="Test")],
        )
        self._keep_menu_ids = self._retain_podcast_menu_ids = Mock()
        self._menu_label = lambda label, command: label
        self._podcast_history.hide_caught_up = False
        self._podcast_history.episode_filter = "all"
        self._podcast_history.menu_mode = "advanced" if advanced else "simple"
        self._podcast_history.show_status_bar = True
        self._podcast_library = SimpleNamespace(
            settings=SimpleNamespace(places_layout="", episode_sort_mode="newest"),
            extra_settings={},
        )
        for _, _, _, opener in self._PLACE_ROWS:
            setattr(self, opener, Mock())

    def _append_scribe_tools_submenu(self, menu):
        menu.AppendSubMenu(_Menu(), "&Scribe for Documents")


@pytest.mark.parametrize("advanced", [False, True])
def test_composed_cast_menus_give_each_access_letter_one_target(monkeypatch, advanced):
    menus = {}

    class Built(Exception):
        pass

    def attach(menu, title):
        menus[title] = menu.labels
        if title == "&Downloads":
            raise Built

    _ALL_MENUS.clear()
    monkeypatch.setattr(wx, "Menu", _Menu)
    monkeypatch.setattr(wx, "MenuBar", lambda: SimpleNamespace(Append=attach))
    monkeypatch.setattr(wx, "NewIdRef", count(1).__next__)
    # Run the real item builder. It adds the family shortcut even without a keymap entry.
    monkeypatch.setattr("quill.ui.app_sounds.sounds_on", lambda host: True)
    host = _Host(advanced)
    with pytest.raises(Built):
        host._build_menu_bar()
    host._build_tools_menu(SimpleNamespace(Append=attach))

    assert "&Find" in menus["&View"]
    assert "Library a&nd Inbox" in menus["&View"]
    assert "Follo&w ACB Media Podcasts" in menus["&Podcasts"]
    assert "Prefere&nces..." in menus["&Podcasts"]
    assert "Send to Tra&y" in menus["&Podcasts"]
    assert "Back Up Family Settings..." in menus["&Podcasts"]
    assert any(
        ("Back Up Family Settings...", "Ctrl+Shift+F10") in menu.bindings for menu in _ALL_MENUS
    )
    assert ("&Restore from a Backup..." in menus["&Podcasts"]) == advanced
    assert "Chapter &List..." in menus["&Episode"]
    assert "&Bookmarks..." in menus["&Episode"]
    assert any("Recently Played" in s.replace("&", "") for s in menus["&Episode"])
    assert "Pla&y Queue Run" in menus["Play&back"]
    assert "&Read Transcript..." in menus["&Transcript"]
    assert {"Show Spea&kers", "Re&name Speakers...", "&Timestamps"} <= set(menus["&Transcript"])
    assert "&Global Hotkeys..." in menus["T&ools"]
    assert ("&Back Up My Podcasts..." in menus["&Podcasts"]) == advanced
    groups = dict(menus)
    groups.update({menu.title: menu.labels for menu in _ALL_MENUS if menu.title})
    assert {"Sp&eed", "S&leep", "S&ound", "Pla&y Queue Run"} <= set(groups)
    conflicts = []
    for title, labels in groups.items():
        claims = {}
        for label in labels:
            _, _, suffix = label.replace("&&", "").partition("&")
            if suffix:
                claims.setdefault(suffix[0].lower(), []).append(label)
        conflicts.extend((title, rows) for rows in claims.values() if len(rows) > 1)
    assert not conflicts, str(conflicts)


@pytest.mark.parametrize(
    ("command_id", "chord", "opener"),
    [
        ("podcasts.make_transcript", "Alt+Shift+T", "make_transcript"),
        ("podcasts.make_chapter_transcript", "Alt+Shift+H", "choose_chapter"),
        ("podcasts.read_transcript", "Alt+Shift+R", "_on_read_transcript"),
        ("podcasts.save_transcript", "Alt+Shift+S", "_on_save_transcript"),
        ("podcasts.open_transcript", "Alt+Shift+O", "_on_open_transcript"),
    ],
)
def test_the_transcript_menu_and_palette_open_the_same_episode(
    monkeypatch, command_id, chord, opener
):
    """Follow the advertised shortcut via the menu binding and via the palette."""
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.core.app_keymaps import APP_KEYMAPS
    from quill.ui.app_shell import AppShellFrame

    events = {}
    rows = {}
    labels = {}
    host = _Host(False)
    host._binding_for = AppShellFrame._binding_for.__get__(host)
    host._menu_label = AppShellFrame._menu_label.__get__(host)
    host.keymap = dict(APP_KEYMAPS["cast"])
    host.frame.Bind = lambda event, fn, id: events.update({id: fn})
    host.commands.try_register = lambda key, name, fn, binding: rows.update({
        key: (name, fn, binding)
    })
    monkeypatch.setattr(wx, "NewIdRef", count(1).__next__)

    class CaptureMenu(_Menu):
        def Append(self, item, label):
            labels[item] = label
            return super().Append(item, label)

        AppendCheckItem = AppendRadioItem = Append

    monkeypatch.setattr(wx, "Menu", CaptureMenu)
    bar = Mock()
    host._build_transcript_menu(bar)
    assert bar.Append.call_args.args[1] == "&Transcript"
    assert rows[command_id][2] == chord
    [item_id] = [key for key, label in labels.items() if label.endswith("\t" + chord)]
    assert labels[item_id].split("\t")[0].replace("&", "") == rows[command_id][0]

    selected = SimpleNamespace(guid="choice", transcript_url="https://example.invalid/selected.vtt")
    playing = SimpleNamespace(guid="playing", transcript_url="https://example.invalid/playing.vtt")
    show = SimpleNamespace(id="feed", find_episode={"choice": selected, "playing": playing}.get)
    host._podcast_library = SimpleNamespace(find_show={"feed": show}.get)
    host._content_is_list = lambda: False
    host._selected_episode = PodcastsAppFrame._selected_episode.__get__(host)
    host._selected_tree_data = lambda: ("episode", "feed\x00choice")
    host._podcast_controller = SimpleNamespace(
        state=SimpleNamespace(show_id="feed", episode_guid="playing")
    )
    host._announce = Mock()
    calls = Mock()
    if opener in {"make_transcript", "choose_chapter"}:
        from quill.ui.podcasts import recording

        if opener == "make_transcript":
            from quill.ui.podcasts import episode_transcribe

            monkeypatch.setattr(episode_transcribe, "run", calls)
        else:
            monkeypatch.setattr(recording, opener, calls)
        selected.transcript_url = ""
        events[item_id](None)
        calls.assert_called_once_with(host, show, selected)
        calls.reset_mock()
        rows[command_id][1]()
        calls.assert_called_once_with(host, show, selected)
        host._announce.assert_not_called()
        return
    setattr(host, opener, calls)
    events[item_id](None)
    calls.assert_called_once_with(show, selected)
    # A selection with no transcript must never act on the other episode.
    selected.transcript_url = ""
    rows[command_id][1]()
    host._announce.assert_called_once_with("This episode has no transcript.")
    calls.assert_called_once_with(show, selected)

    host._selected_tree_data = lambda: None
    rows[command_id][1]()
    calls.assert_called_with(show, playing)
    playing.transcript_url = ""
    events[item_id](None)
    host._announce.assert_called_with("The playing episode has no transcript.")
    host._podcast_controller = None
    events[item_id](None)
    host._announce.assert_called_with("Choose an episode, or play one, first.")
    assert calls.call_count == 2


def test_transcript_area_hides_the_menu_and_retains_the_palette_entry(monkeypatch):
    host = _Host(False)
    host._cast_area_enabled = lambda area: area != "transcripts"
    monkeypatch.setattr(wx, "Menu", lambda: pytest.fail("no menu when hidden"))
    bar = Mock()
    assert host._build_transcript_menu(bar) is None
    count_before = host.commands.try_register.call_count
    assert count_before >= 3
    host._build_transcript_menu(bar)
    assert host.commands.try_register.call_count == count_before
    bar.Append.assert_not_called()


class _Bar:
    def __init__(self):
        self.entries = []

    def Append(self, menu, title):
        self.entries.append((title, menu))

    def Insert(self, position, menu, title):
        self.entries.insert(position, (title, menu))

    def GetMenuLabel(self, index):
        return self.entries[index][0]

    def GetMenuCount(self):
        return len(self.entries)


@pytest.mark.parametrize("spotify", [False, True])
@pytest.mark.parametrize("advanced", [False, True])
def test_cast_composes_help_with_progress_and_no_duplicate_letters(monkeypatch, advanced, spotify):
    """Build the full bar, including the shared groups, without opening a window."""
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.core.app_keymaps import app_keymap_overrides
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.keymap_query import canonical_binding

    _ALL_MENUS.clear()
    monkeypatch.setattr(wx, "Menu", _Menu)
    monkeypatch.setattr(wx, "MenuBar", _Bar)
    monkeypatch.setattr(wx, "NewIdRef", count(1).__next__)
    # Run the real item builder. It adds the family shortcut even without a keymap entry.
    monkeypatch.setattr("quill.ui.app_sounds.sounds_on", lambda host: True)
    monkeypatch.setattr("quill.ui.support_menu.unread_notices", lambda: 0)
    host = PodcastsAppFrame.__new__(PodcastsAppFrame)
    monkeypatch.setattr(wx, "CallLater", Mock())
    host._wx = wx
    fixture = _Host(advanced)
    host._podcast_history = fixture._podcast_history
    host._podcast_library = fixture._podcast_library
    host._podcast_library.settings.show_sort_mode = "title"
    host._windows = SimpleNamespace(
        install=lambda frame, bar: bar.Append(_Menu(), "&Window"), register=Mock()
    )
    host._build_quillins_menu = _Menu
    host._ai_gated_label = lambda name, label: label
    host.commands = Mock()
    host._menu_id_refs = []
    host.frame = Mock()
    host.features = Mock()
    host.features.is_enabled = lambda key: key == "future.spotify" and spotify
    host._safe_mode = False
    host._cast_area_enabled = lambda area: True
    host.keymap = dict(DEFAULT_KEYMAP)
    host.keymap.update(app_keymap_overrides("cast", host.keymap))
    # What each builder makes, before the rows are put where menu_layout.py says;
    # test_cast_menu_layout.py reads the finished bar on the real frame.
    monkeypatch.setattr("quill.apps.podcasts_menu_layout.apply_layout", lambda *_a: None)
    monkeypatch.setattr("quill.apps.podcasts_menu_layout.build_new_rows", lambda *_a: None)
    host._build_menu_bar()
    bar = host.frame.SetMenuBar.call_args.args[0]
    menus = dict(bar.entries)
    assert list(menus) == [
        "&Podcasts",
        "Ed&it",
        "&View",
        "&Episode",
        "Play&back",
        "&Transcript",
        "&Downloads",
        "T&ools",
        "&AI",
        *(["&Quillins"] if advanced else []),
        "&Window",
        "&Help",
    ]
    help_rows = menus["&Help"].labels
    assert ("&Get FFmpeg..." in help_rows) == advanced
    assert ("Product Re&quirements..." in help_rows) == advanced
    plain = [row.replace("&", "") for row in help_rows]
    assert "Progress..." in plain and "Say Progress" in plain
    assert "Bookmarks..." not in plain
    assert "Quiet Hours..." not in plain
    podcasts = menus["&Podcasts"]
    assert ("Spotify" in podcasts.labels) == spotify
    assert podcasts.labels[-1] == "Exit"
    assert len(podcasts.dividers) == len(set(podcasts.dividers))
    if advanced:
        for row in ("&Quick Actions...", "E&xport My Data..."):
            assert podcasts.labels.index(row) in podcasts.dividers
        clear = podcasts.labels.index("Clear All Podcast Data from &This Computer...")
        assert clear + 1 in podcasts.dividers
        assert podcasts.labels[clear - 1] == "&Restore from a Backup..."
    shortcuts = {}
    for menu in _ALL_MENUS:
        letters = []
        for label in menu.labels:
            raw = label.replace("&&", "")
            if "&" in raw:
                letters.append(raw.partition("&")[2][:1].casefold())
        assert len(letters) == len(set(letters)), (menu.title, menu.labels)
        for name, key in menu.bindings:
            chord = (canonical_binding(key) or key).casefold()
            shortcuts.setdefault(chord, []).append(name)
    assert not (duplicates := {k: v for k, v in shortcuts.items() if len(v) > 1}), duplicates
    bindings = {pair for menu in _ALL_MENUS for pair in menu.bindings}
    assert ("App Sounds", "Alt+Shift+M") in bindings
    assert ("Transcribe Episode...", "Alt+Shift+T") in bindings
    from quill.core.media.checked_chapters import CHECKED_CHAPTERS_KEY
    from quill.ui.media.checked_chapters_dialog import supported

    assert ("Export My Setup...", "Ctrl+Alt+Shift+X") in bindings
    if supported():
        assert ("Play Checked Chapters...", CHECKED_CHAPTERS_KEY) in bindings

    assert {
        "alt+shift+m",
        "alt+shift+t",
        "alt+shift+h",
        "ctrl+shift+f3",
        "ctrl+shift+pageup",
        "ctrl+shift+pagedown",
        "alt+shift+r",
        "alt+shift+s",
        "alt+shift+o",
        "alt+shift+k",
        "alt+shift+n",
        *(f"ctrl+shift+{n}" for n in range(1, 6)),
    } <= set(shortcuts)


def test_display_items_update_the_same_session_and_persist_with_no_player(monkeypatch, tmp_path):
    from quill.apps import podcasts_menu_transcript as menu
    from quill.core.transcription import reader_store

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    host = _Host(False)
    said = []
    host._announce = said.append
    host.podcast_show_speakers()
    assert not reader_store.load_options().show_speakers
    assert said == ["Speakers hidden."]
    host.podcast_timestamps("turn")
    assert reader_store.load_options().timestamps == "turn"
    monkeypatch.setattr(menu, "with_time", lambda *args: None)
    host.podcast_timestamps("interval")
    assert reader_store.load_options().timestamps == "turn"


def test_cast_reader_rechecks_current_episode_and_keeps_renames_for_exports(monkeypatch, tmp_path):
    from quill.core.podcasts import transcripts
    from quill.core.transcription import reader_store
    from quill.ui import transcript_reader_save
    from quill.ui.podcasts import transcript_actions as actions
    from quill.ui.podcasts import transcript_window

    monkeypatch.setattr(reader_store, "_data_dir", lambda: tmp_path)
    monkeypatch.setattr(actions, "_episode_bookmarks", lambda *args: [])
    controller = SimpleNamespace(
        state=SimpleNamespace(episode_guid="one"),
        seek_to=Mock(return_value=True),
        position_ms=lambda: 1000,
    )
    show = SimpleNamespace(title="Synthetic", id="pod")
    episode = SimpleNamespace(
        title="Episode",
        guid="one",
        description="",
        tags=SimpleNamespace(
            psc_chapters=[SimpleNamespace(start_ms=0, title="Overview", image_url="", link_url="")]
        ),
    )
    cues = [
        transcripts.TranscriptCue(0, 1000, "A", "Ann"),
        transcripts.TranscriptCue(1200, 4000, "B", "Ben"),
    ]
    data = []
    rename = Mock()

    def window(*args, **kwargs):
        data.append(kwargs)
        return SimpleNamespace(reader=SimpleNamespace(rename_speaker=rename))

    export = Mock()
    monkeypatch.setattr(transcript_window, "open_transcript_window", window)
    monkeypatch.setattr(transcript_reader_save, "save_as", export)
    host = SimpleNamespace(
        dialog=None, _announce=Mock(), _controller=controller, _on_send_show_notes=Mock()
    )
    actions._open_reader(host, show, episode, cues, "rename")
    rename.assert_called_once_with(pick=True)
    [opened] = data
    assert "Section: Overview" in opened["session"].view.text
    opened["session"].rename("s1", "Dana")
    assert opened["seek_to_ms"](2000)
    controller.state.episode_guid = "other"
    assert not opened["seek_to_ms"](3100)
    assert opened["position_ms"]() == -1
    controller.seek_to.assert_called_once_with(2000)
    actions._open_reader(host, show, episode, cues, "save")
    saved = export.call_args.args[1]
    assert "Dana" in saved.export("json")
    actions._open_reader(host, show, episode, cues, "editor")
    assert "Dana" in host._on_send_show_notes.call_args.args[0]


def test_cast_plain_text_uses_the_same_single_fetch_and_no_invented_time(monkeypatch):
    from quill.core.podcasts import transcripts

    fetch = Mock(return_value=b"First line.\nSecond line.")
    monkeypatch.setattr(transcripts, "_fetch_transcript_bytes", fetch)
    rows = transcripts.fetch_transcript_cues(
        "https://example.invalid/test.txt", "text/plain", include_untimed=True
    )
    assert rows and all(not c.start_ms and not c.end_ms for c in rows)
    assert "First line." in transcripts.cues_to_text(rows)
    fetch.assert_called_once()
