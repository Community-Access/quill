"""The Local Media window: its empty state, its keys, its menus, its rows.

Built with real wx (never shown), the same way the menu accelerator gate builds
Quill Radio's own frame: what is checked is the thing a listener meets -- the
control the cursor lands on, the keys the menus advertise, the words in a row.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.radio import transport_commands  # noqa: E402
from quill.core.radio.local_media import LocalMediaLibrary  # noqa: E402
from quill.ui.radio import local_media_playback as playback  # noqa: E402
from quill.ui.radio import local_media_window_menu as menus  # noqa: E402
from quill.ui.radio.local_media_window import LocalMediaWindow  # noqa: E402
from quill.ui.radio.playback_state import RadioPlayerState  # noqa: E402


class _Player:
    def __init__(self) -> None:
        self._state = SimpleNamespace(state=RadioPlayerState.STOPPED, station=None)

    @property
    def state(self) -> SimpleNamespace:
        return self._state

    def play_station(self, station: object) -> None:
        self._state = SimpleNamespace(state=RadioPlayerState.PLAYING, station=station)

    def caption_track(self) -> None:  # a Radio player, for the media keys
        return None


class _Host:
    def __init__(self, library: LocalMediaLibrary) -> None:
        self._radio_controller = _Player()
        self._radio_history = SimpleNamespace()
        self._local_media_library = library
        self._task_manager = None
        self.frame = None
        self.said: list[str] = []

    def _announce(self, text: str, *_args: object, **_kwargs: object) -> None:
        self.said.append(text)


@pytest.fixture
def app(quill_data_dir):
    application = shared_wx_app()
    yield application
    for window in wx.GetTopLevelWindows():
        window.Destroy()
    del application


def _library(tmp_path: Path, count: int = 3) -> LocalMediaLibrary:
    library = LocalMediaLibrary()
    playlist = library.add_playlist("Road Trip")
    for index in range(1, count + 1):
        path = tmp_path / f"song{index}.mp3"
        path.write_bytes(b"x")
        playlist.items.append(playlist.make_item(path, title=f"Song {index}", artist="Band"))
    return library


def _window(host: _Host, *, modeless: bool = False) -> LocalMediaWindow:
    windows = None
    if modeless:
        from quill.ui.window_menu import WindowManager

        windows = WindowManager(wx)
    return LocalMediaWindow(None, host=host, windows=windows)


def test_the_empty_state_leads_to_add_media_files(app, tmp_path: Path, monkeypatch) -> None:
    host = _Host(LocalMediaLibrary())
    window = _window(host)
    assert window.is_empty()
    assert not window._playlists.IsShown() and not window._items.IsShown()
    focused: list[object] = []
    monkeypatch.setattr(window._add_files_btn, "SetFocus", lambda: focused.append("add"))
    window.focus_default_control()
    assert focused == ["add"]
    labels = [window._add_files_btn.GetLabel(), window._add_folder_btn.GetLabel()]
    assert labels == ["Add &Media Files...", "Add a &Folder..."]
    window._win.Destroy()


def test_rows_say_title_then_state_and_marking_never_moves_focus(app, tmp_path: Path) -> None:
    host = _Host(_library(tmp_path))
    playback.remember_app(host)
    window = _window(host)
    assert window._items.GetItemCount() == 3
    assert window._items.GetItemText(0) == "Song 1"
    window._select_rows([0])
    playlist = host._local_media_library.playlists[0]
    playback.play_item(host, playlist.id, playlist.items[2].id)
    window._tick()
    assert window._items.GetItemText(2) == "Song 3, playing"
    assert window._rows() == [0], "the cursor stays where the listener left it"
    assert window._items.GetFocusedItem() == 0
    Path(playlist.items[1].path).unlink()
    # Simulate the app's task manager delivering its result back to wx.
    from tests.unit.ui.radio.test_local_media_refresh import Tasks

    tasks = Tasks()
    host._task_manager = tasks
    window.reload()
    assert window._items.GetItemText(1) == "Song 2"
    tasks.run()()
    assert window._items.GetItemText(1) == "Song 2, missing"
    assert window._items.GetFocusedItem() == 0
    assert window._rows() == [0]
    window._win.Destroy()


def test_a_file_gone_from_the_library_lands_on_its_neighbour_and_says_so(
    app, tmp_path: Path, monkeypatch
) -> None:
    # FUX-06: a scan or another window removing the file the reader is on
    # used to leave nothing selected and say nothing. The sentence waits for
    # the screen reader to read the new row, and only the window in front says it.
    host = _Host(_library(tmp_path))
    window = _window(host)
    window._select_rows([1])
    playlist = host._local_media_library.playlists[0]
    later: list = []
    monkeypatch.setattr(wx, "CallLater", lambda _ms, fn, *a: later.append(fn))
    del playlist.items[1]
    window.library_changed()
    assert host.said == []  # not in the same breath as the row change
    later.pop()()
    assert host.said == [], "a window that is not in front keeps quiet"
    monkeypatch.setattr(wx.TopLevelWindow, "IsActive", lambda _self: True)
    del playlist.items[0]
    window.library_changed()  # Song 3 stays, nothing said
    assert host.said == [] and window._items.GetItemText(0) == "Song 3"
    playlist.items.insert(0, playlist.make_item(tmp_path / "song1.mp3", title="Song 1"))
    playlist.items.insert(1, playlist.make_item(tmp_path / "song2.mp3", title="Song 2"))
    window.library_changed()
    window._select_rows([1])
    del playlist.items[1]
    window.library_changed()
    later.pop()()
    assert window._rows() == [1]
    assert window._items.GetItemText(1) == "Song 3"
    assert host.said[-1] == "Song 2 is no longer in the list."
    window.library_changed()  # nothing changed: nothing said again
    assert host.said.count("Song 2 is no longer in the list.") == 1
    window._win.Destroy()


def test_a_move_from_the_keyboard_says_where_it_went(app, tmp_path: Path) -> None:
    host = _Host(_library(tmp_path))
    window = _window(host)
    window._select_rows([2])
    window._items.Focus(2)
    window.run("move_top")
    assert host.said[-1] == "Moved to 1 of 3."
    assert window._rows() == [0]
    assert window._items.GetItemText(0) == "Song 3"
    window._win.Destroy()


def test_every_menu_item_shows_a_key_and_no_key_is_claimed_twice(app, tmp_path: Path) -> None:
    host = _Host(_library(tmp_path))
    window = _window(host, modeless=True)
    bar = window._win.GetMenuBar()
    claimed: dict[str, str] = {}
    for index in range(bar.GetMenuCount()):
        letters = []
        for item in bar.GetMenu(index).GetMenuItems():
            if item.IsSeparator():
                continue
            label = item.GetItemLabel()
            assert "\t" in label, f"{label} has no keyboard route"
            assert "&" in label, f"{label} has no access key"
            letters.append(label[label.index("&") + 1].lower())
            key = menus.canonical(label.split("\t", 1)[1])
            assert key not in claimed, f"{key} claimed by {claimed.get(key)} and {label}"
            claimed[key] = label
        assert len(letters) == len(set(letters)), bar.GetMenuLabel(index)
    entry = wx.AcceleratorEntry()
    for key in claimed:
        assert entry.FromString("\t" + key), f"wx cannot bind {key}"
    window._win.Destroy()


def test_the_window_keys_never_shadow_the_transport_or_the_media_keys() -> None:
    from quill.ui.radio.media_keys import MEDIA_KEYS
    from quill.ui.radio.surface_app_menu import COMMANDS as STATION

    ours = set(menus.key_table(modeless=True))
    theirs = {menus.canonical(command.key) for command in transport_commands.COMMANDS}
    theirs |= {menus.canonical(key) for key, _verb in MEDIA_KEYS}
    theirs |= {menus.canonical(key) for _l, _c, key, method in STATION if key}
    theirs -= {menus.canonical("Ctrl+O")}  # the window opens on its own key
    assert ours & theirs == set()
    assert {menus.canonical(f"Ctrl+{n}") for n in range(1, 10)} & ours == set()


def test_control_access_keys_do_not_meet_the_menu_bar(app, tmp_path: Path) -> None:
    host = _Host(_library(tmp_path))
    window = _window(host, modeless=True)
    bar = window._win.GetMenuBar()
    menu_letters = set()
    for index in range(bar.GetMenuCount()):
        title = bar.GetMenuLabel(index)
        menu_letters.add(title[title.index("&") + 1].lower())
    controls = [
        window._playlists_label.GetLabel(),
        window._items_label.GetLabel(),
        window._add_files_btn.GetLabel(),
        window._add_folder_btn.GetLabel(),
        window._new_btn.GetLabel(),
    ]
    letters = [text[text.index("&") + 1].lower() for text in controls]
    assert len(letters) == len(set(letters))
    assert set(letters) & menu_letters == set()
    window._win.Destroy()


def test_every_control_answers_f1(app, tmp_path: Path) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider(wx)  # SetHelpText stores nothing without one
    host = _Host(_library(tmp_path))
    window = _window(host)
    for control in (
        window._playlists,
        window._items,
        window._add_files_btn,
        window._add_folder_btn,
        window._new_btn,
    ):
        assert control.GetHelpText(), control
    window._win.Destroy()


def test_the_item_menu_offers_paste_only_when_something_is_held(app, tmp_path: Path) -> None:
    from quill.ui.radio import local_media_edit_ui as edit_ui

    host = _Host(_library(tmp_path))
    window = _window(host)
    playlist = host._local_media_library.playlists[0]
    assert edit_ui.clip(host) is None
    edit_ui.cut_items(host, playlist, [1])
    assert edit_ui.clip(host) is not None
    letters = [label[label.index("&") + 1].lower() for _verb, label in menus.ITEM_POPUP if label]
    assert len(letters) == len(set(letters)), "the item menu's access keys are unique"
    window._win.Destroy()


def test_tags_are_read_even_when_the_window_that_asked_has_gone(monkeypatch, tmp_path) -> None:
    """A folder scan finishes after the Local Media window may be closed; its
    completion callback raising must not skip reading the new files' tags."""
    from quill.core.radio.local_media import LocalMediaLibrary
    from quill.ui.radio import local_media_ui as ui

    lib = LocalMediaLibrary()
    order: list[str] = []
    monkeypatch.setattr(ui, "library", lambda _host: lib)
    monkeypatch.setattr(ui, "commit", lambda *_a, **_k: None)
    monkeypatch.setattr(ui, "announce", lambda *_a, **_k: None)
    monkeypatch.setattr(ui, "_remember_add", lambda *_a, **_k: None)
    monkeypatch.setattr(ui, "read_tags_later", lambda *_a, **_k: order.append("tags"))

    def then(_playlist, _ids) -> None:
        order.append("then")
        raise RuntimeError("wrapped C/C++ object has been deleted")

    song = tmp_path / "a.mp3"
    song.write_bytes(b"x")
    with pytest.raises(RuntimeError):
        ui._place(object(), [str(song)], "", None, "Mix", "", then)
    assert order == ["tags", "then"]


def test_an_undeletable_song_log_does_not_skip_the_refresh_and_undo_offer(
    monkeypatch, tmp_path
) -> None:
    """The recording is gone; a companion song log that will not go must not
    escape the handler before the list refreshes and the undo offer is made."""
    from types import SimpleNamespace

    from quill.core.radio import recording_song_log
    from quill.ui import undo_last_ui
    from quill.ui.radio import recordings_delete

    recording = tmp_path / "show.mp3"
    recording.write_bytes(b"x")
    stuck = tmp_path / "show.songs.json"
    stuck.write_text("{}")
    held_recording = tmp_path / "held-show.mp3"
    remembered = []

    def hold(paths):
        assert paths == [recording, stuck]
        recording.rename(held_recording)
        # A locked sidecar stays where it is.
        return {held_recording: recording}

    monkeypatch.setattr(recording_song_log, "companions", lambda _p: [stuck])
    monkeypatch.setattr(undo_last_ui, "hold_or_delete", hold)
    monkeypatch.setattr(undo_last_ui, "remember", lambda *args, **_k: remembered.append(args))
    monkeypatch.setattr(undo_last_ui, "offer", lambda text: text + " Ctrl+Z undoes this.")
    monkeypatch.setattr(recordings_delete, "confirm", lambda *_a: True)
    said: list[str] = []
    refreshed: list[bool] = []
    entry = SimpleNamespace(path=recording, status="Recorded", name="show", size_display="1 B")
    dialog = SimpleNamespace(
        _selected=lambda: entry,
        _list=SimpleNamespace(GetFirstSelected=lambda: 0, GetItemCount=lambda: 1),
        _announce=said.append,
        _refresh=lambda **_k: refreshed.append(True),
        _wx=None,
        dialog=None,
    )

    recordings_delete.remove_selected(dialog)

    assert refreshed == [True]
    assert said == ["Removed recording show. Kept 1 song log(s). Ctrl+Z undoes this."]
    assert not recording.exists() and stuck.exists()
    assert held_recording.read_bytes() == b"x"
    assert len(remembered) == 1
    remembered[0][3]()
    assert recording.read_bytes() == b"x" and stuck.exists()


@pytest.mark.parametrize("keep_log", [False, True])
def test_native_trash_announcement_is_one_or_two_complete_sentences(
    monkeypatch, tmp_path, keep_log
) -> None:
    from types import SimpleNamespace

    from quill.core.radio import recording_song_log
    from quill.ui import undo_last_ui
    from quill.ui.radio import recordings_delete

    recording = tmp_path / "show.mp3"
    recording.write_bytes(b"synthetic")
    recovered = tmp_path / "trashed.mp3"
    log = tmp_path / "show.songs.json"
    if keep_log:
        log.write_text("{}")
    monkeypatch.setattr(recording_song_log, "companions", lambda _p: [log] if keep_log else [])

    def trash(paths):
        assert paths[0] == recording
        recording.rename(recovered)
        return {}  # system Trash, not an in-app Undo slot

    monkeypatch.setattr(undo_last_ui, "hold_or_delete", trash)
    monkeypatch.setattr(
        undo_last_ui, "remember", lambda *_a, **_k: pytest.fail("No in-app undo was held")
    )
    monkeypatch.setattr(recordings_delete, "confirm", lambda *_a: True)
    spoken, refreshed = [], []
    dialog = SimpleNamespace(
        _selected=lambda: SimpleNamespace(
            path=recording, status="Recorded", name="show", size_display="9 B"
        ),
        _list=SimpleNamespace(GetFirstSelected=lambda: 0, GetItemCount=lambda: 1),
        _announce=spoken.append,
        _refresh=lambda **_kw: refreshed.append(True),
        _wx=None,
        dialog=None,
    )
    recordings_delete.remove_selected(dialog)
    expected = "Moved recording show to the system Trash."
    if keep_log:
        expected += " Kept 1 song log(s)."
    assert spoken == [expected] and refreshed == [True]
    assert recovered.read_bytes() == b"synthetic" and log.exists() == keep_log


def test_the_empty_greeting_does_nothing_once_the_window_is_gone(app, monkeypatch) -> None:
    """The 600 ms timers fire after a short visit: a closed window must not be touched."""
    from quill.ui.radio import local_media_window as lmw

    spoken: list[str] = []
    monkeypatch.setattr(lmw.ui, "announce", lambda _host, text: spoken.append(text))
    later: list[object] = []
    window = _window(_Host(LocalMediaLibrary()))
    monkeypatch.setattr(window._wx, "CallLater", lambda _ms, fn: later.append(fn))
    window._greet()
    assert len(later) == 1
    later[0]()
    assert spoken == [lmw.EMPTY_SENTENCE]
    window._win.Destroy()
    window._win = None  # a destroyed window is falsy; so is a dropped one
    spoken.clear()
    window._greet()  # must not raise on the dead window
    later[0]()
    assert spoken == []
