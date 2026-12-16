"""Exercise Player's actual command and playback dispatch without a display or audio.

The wx window tests cover native controls. Here the lists expose the same selection,
focus and redraw APIs while the audio boundary accepts only synthetic track names.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.media.list_moves import ChangeHistory
from quill.core.media.player_playlist import track_item
from quill.core.media.up_next import UpNext, UpNextEntry, load_up_next
from quill.core.radio.play_queue import PlayQueue

wx = pytest.importorskip("wx")


class _List:
    def __init__(self):
        self.rows = []
        self.selection = []
        self.focus = -1
        self.is_empty = True

    def GetFocusedItem(self):  # noqa: N802 - wx
        return self.focus

    def show_rows(self, rows):
        self.rows = rows
        self.is_empty = not rows
        self.selection = [i for i in self.selection if i < len(rows)]
        if self.focus >= len(rows):
            self.focus = len(rows) - 1

    def show_queue(self, count, rows):
        self.count = count
        self.show_rows(rows)

    def select_rows(self, rows):
        self.selection = rows
        self.focus = rows[0] if rows else -1

    def selected_rows(self):
        return self.selection[:]

    def marked_rows(self):
        return self.selection[:]

    def IsSelected(self, index):  # noqa: N802 - wx
        return index in self.selection

    def Select(self, index, selected=True):  # noqa: N802 - wx
        if selected and index not in self.selection:
            self.selection.append(index)
            self.selection.sort()
        elif not selected and index in self.selection:
            self.selection.remove(index)

    def select_all(self):
        self.select_rows(list(range(len(self.rows))))


def press(host, key, *, ctrl=False, alt=False, shift=False):
    event = SimpleNamespace(
        GetKeyCode=lambda: ord(key) if isinstance(key, str) else key,
        ControlDown=lambda: ctrl,
        AltDown=lambda: alt,
        ShiftDown=lambda: shift,
        Skip=Mock(),
    )
    host._on_player_char_hook(event)
    if event.Skip.called:
        # The menu bar owns these accelerators. wx dispatches after Skip().
        accelerators = {
            (wx.WXK_DOWN, False, True): host._on_playlist_move_down,
            (wx.WXK_UP, False, True): host._on_playlist_move_up,
            (wx.WXK_DELETE, False, False): host._on_list_remove,
            ("Z", True, False): host._on_playlist_undo,
        }
        assert not shift
        accelerators[key, ctrl, alt]()


@pytest.fixture
def host(quill_data_dir, monkeypatch):
    from quill.apps import player

    frame = player.QuillMediaPlayerFrame.__new__(player.QuillMediaPlayerFrame)
    frame._playlist = [track_item(quill_data_dir / f"{name}.mp3") for name in "ABCDE"]
    frame._queue = PlayQueue()
    frame._playlist_index = -1
    frame._whole_book = False
    frame._playlist_view = _List()
    frame._up_next_view = _List()
    frame._up_next = UpNext(history_limit=0)
    frame._history = ChangeHistory()
    frame._heard = []
    frame._played = set()
    frame._lengths = {}
    frame._active_list = "playlist"
    frame._focused_list = lambda: frame._active_list
    frame._winamp_focus_is_text_entry = lambda: False
    frame._winamp_on_deck = lambda: False
    frame._now_playing = Mock()
    frame._save_resume = Mock()
    frame._book_minutes = lambda: 30
    frame._book_path = None
    frame._set_status = Mock()
    frame._sync_order_menu = Mock()
    frame.said = []
    frame._announce = frame.said.append
    frame.started = []
    frame.failed = set()
    frame.elapsed = 0
    frame.duration = 0
    frame._player = SimpleNamespace(
        has_media=lambda: bool(frame.started),
        is_playing=lambda: bool(frame.started),
        playhead_ms=lambda: frame.elapsed,
        length_ms=lambda: frame.duration,
    )

    def start(_player, payload, title, *, autoplay):
        if title in frame.failed:
            return False, f"Could not open {title}."
        frame.started.append(title)
        return True, title

    monkeypatch.setattr(player, "play_payload", start)
    frame._refresh_playlist()
    frame._refresh_up_next()
    return frame


def queue(host, *rows):
    host._active_list = "playlist"
    host._playlist_view.select_rows(list(rows))
    press(host, "Q")
    host._active_list = "up_next"
    host._up_next_view.select_rows([0])


def test_queue_move_undo_redo_survives_relaunch(host, quill_data_dir):
    queue(host, 0, 1, 2)
    press(host, wx.WXK_DOWN, alt=True)
    assert host._up_next.titles() == list("BAC")
    assert host._up_next_view.selected_rows() == [1]
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == list("ABC")
    assert host._up_next_view.selected_rows() == [0]
    press(host, "Y", ctrl=True)
    restored, warning = load_up_next(quill_data_dir)
    assert not warning
    assert [e.title for e in restored] == list("BAC")


def test_invalid_paste_keeps_mark_and_valid_paste_has_one_undo(host):
    queue(host, 0, 1, 2, 3)
    press(host, "X", ctrl=True)
    press(host, "V", ctrl=True)
    assert host._cut_rows() == ("up_next", [0])
    host._up_next_view.select_rows([1, 2])
    host._up_next_view.focus = 2
    press(host, "V", ctrl=True)
    assert host._up_next.titles() == list("BCAD")
    assert host._cut is None
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == list("ABCD")


def test_queue_failure_keeps_failed_entries_and_tries_later_rows(host):
    host._play_row(0)
    queue(host, 2, 3)
    host.failed.add("C")
    host._after_track_finished()
    assert host.started == ["A", "D"]
    assert host._up_next.titles() == ["C"]
    assert host.said.count("Could not open C.") == 1
    host.failed.clear()
    press(host, "B")
    assert host.started[-1] == "C"


def test_failed_manual_start_keeps_entry_position_and_history(host):
    host._play_row(0)
    queue(host, 1, 2)
    host.failed.add("C")
    host._play_up_next_row(1)
    assert host._up_next.titles() == ["B", "C"]
    assert host.started == ["A"]
    assert len(host._heard) == 1


def test_undo_of_edit_never_reinserts_a_song_consumed_by_playback(host):
    host._play_row(0)
    queue(host, 2, 3, 4)
    host._up_next_view.select_rows([1])
    press(host, wx.WXK_DELETE)
    host._after_track_finished()
    assert host.started == ["A", "C"]
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == ["D", "E"]


def test_z_walks_actual_history_without_changing_playlist_anchor(host):
    host._play_row(0)
    queue(host, 2, 3, 4)
    for _ in range(3):
        host._after_track_finished()
    press(host, "Z")
    assert host.started == list("ACDED")
    assert host._playlist_index == 0
    press(host, "Z")
    press(host, "Z")
    assert host.started == list("ACDEDCA")
    press(host, "B")
    assert host.started[-1] == "B"


def test_book_keeps_progress_and_cut_mark_across_timer_ticks_and_undo(host, quill_data_dir):
    book = UpNextEntry(str(quill_data_dir / "book.m4b"), "Book", 2000)
    host._up_next.add([book])
    queue(host, 1, 2)
    host._play_up_next_row(0)
    press(host, "X", ctrl=True)
    host.elapsed = 97000
    host._keep_up_next_place()
    assert host._cut_rows() == ("up_next", [0])
    press(host, wx.WXK_ESCAPE)
    press(host, "Z", ctrl=True)
    assert host._up_next.entries[0].position_ms == 97000
    assert load_up_next(quill_data_dir)[0][0].position_ms == 97000
    host._after_track_finished()
    assert not host._up_next.entries


def test_grab_does_not_run_transport_drop_is_one_edit(host):
    queue(host, 0, 1, 2)
    press(host, "M", shift=True)
    press(host, wx.WXK_END)
    press(host, "B")
    assert not host.started
    press(host, wx.WXK_RETURN)
    assert host._up_next.titles() == list("BCA")
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == list("ABC")


def test_move_autorepeat_speaks_once_after_key_release(host):
    queue(host, 0, 1, 2, 3, 4)
    host.said.clear()
    for _ in range(3):
        press(host, wx.WXK_DOWN, alt=True)
    assert host._up_next_view.selected_rows() == [3]
    assert not host.said
    for code in (wx.WXK_DOWN, wx.WXK_ALT):
        host._on_move_release(SimpleNamespace(GetKeyCode=lambda c=code: c, Skip=Mock()))
    assert host.said == ["4 of 5, after D"]


def test_current_row_advances_but_undo_only_reverts_the_edit(host):
    host._play_row(0)
    host._playlist_view.select_rows([3])
    press(host, wx.WXK_HOME, alt=True)
    host._after_track_finished()
    assert host.started == ["A", "B"]
    press(host, "Z", ctrl=True)
    assert host._playlist[host._playlist_index][0] == "B"


def test_book_saves_its_last_seconds_on_close(host, quill_data_dir):
    from quill.apps import player_close

    del host._save_resume
    host._up_next.add([UpNextEntry(str(quill_data_dir / "book.m4b"), "Long")])
    host._play_up_next_row(0)
    host.elapsed = 87654
    host.duration = 4_500_000
    event = SimpleNamespace(Skip=Mock())
    player_close.on_player_close(host, event)
    event.Skip.assert_called_once()
    assert load_up_next(quill_data_dir)[0][0].position_ms == host.elapsed


@pytest.mark.parametrize("mode", ["queue", "play-next"])
def test_second_launch_queue_reaches_player_without_raising_window(host, mode, quill_data_dir):
    from quill.apps.player_address import hand_over, launch_arguments, launch_mode
    from quill.core.ipc import enqueue_open_request

    paths = [quill_data_dir / f"{name}.mp3" for name in ("One", "Two")]
    for path in paths:
        path.touch()
    argv = [f"--{mode}", *map(str, paths), "https://example.org/Three.mp3"]
    host._restore_from_tray = Mock()
    queue(host, 0)
    host.said.clear()
    hand_over(launch_arguments(argv), enqueue_open_request, slot="player", mode=launch_mode(argv))
    host._on_handover_timer()
    host._on_handover_timer()
    titles = ["One", "Two", "Three.mp3"]
    assert host._up_next.titles() == (["A", *titles] if mode == "queue" else [*titles, "A"])
    assert len(host.said) == 1
    host._restore_from_tray.assert_not_called()
    assert not host.started


@pytest.mark.parametrize("repeat", ["off", "all", "one"])
def test_stop_after_overrides_manual_queue_then_returns_to_shuffled_order(host, repeat):
    host._play_row(0)
    queue(host, 3, 4)
    order = [0, 2, 1, 4, 3]
    host._queue.order = order[:]
    host._queue.shuffle = True
    host._queue.repeat = repeat
    host._queue.stop_after_current = True
    host._after_track_finished()
    assert host.started == ["A"]
    assert not host._queue.stop_after_current
    assert host._up_next.titles() == ["D", "E"]
    for _ in range(3):
        host._after_track_finished()
    assert host.started == ["A", "D", "E", "C"]
    assert host._queue.order == order


def test_multi_cut_paste_before_other_list_redo_keeps_playlist_playing(host):
    host._play_row(1)
    host._playlist_view.select_rows([0, 3])
    press(host, "X", ctrl=True)
    host._active_list = "up_next"
    press(host, "V", ctrl=True, shift=True)
    assert host._up_next.titles() == ["A", "D"]
    assert host._playlist[host._playlist_index][0] == "B"
    press(host, "Z", ctrl=True)
    assert [i[0] for i in host._playlist] == list("ABCDE")
    assert not host._up_next.entries
    press(host, "Y", ctrl=True)
    assert host._up_next.titles() == ["A", "D"]
    assert host.started == ["B"]


def test_undo_clear_redo_and_grab_cancel(host):
    queue(host, 0, 1, 2)
    press(host, "M", shift=True)
    press(host, wx.WXK_END)
    press(host, wx.WXK_ESCAPE)
    assert host._up_next.titles() == list("ABC")
    host._on_clear_up_next()
    assert not host._up_next.entries
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == list("ABC")
    press(host, "Y", ctrl=True)
    assert not host._up_next.entries


@pytest.mark.parametrize("side", ["playlist", "up_next"])
def test_select_with_space_and_read_with_slash_never_starts_audio(host, side):
    queue(host, 0, 1, 2)
    host._active_list = side
    view = host._view_of(side)
    view.select_rows([0])
    view.focus = 2
    press(host, wx.WXK_SPACE)
    press(host, "/")
    assert host.said[-1] == "2 selected: A, C"
    press(host, "A", ctrl=True)
    assert len(view.marked_rows()) == len(host._items_of(side))
    for i in view.marked_rows():
        view.focus = i
        press(host, wx.WXK_SPACE)
    press(host, "/")
    assert host.said[-1] == "Nothing selected."
    assert not host.started


@pytest.mark.parametrize("side", ["playlist", "up_next"])
@pytest.mark.parametrize("before", [True, False])
def test_files_from_clipboard_land_beside_focus_with_one_undo(
    host, side, before, monkeypatch, quill_data_dir
):
    queue(host, 0, 1, 2)
    host._active_list = side
    view = host._view_of(side)
    view.select_rows([0, 2])
    view.focus = 1
    original = host._titles_of(side)
    files = [quill_data_dir / f"{name}.mp3" for name in "XY"]
    for file in files:
        file.touch()
    clipboard = Mock()
    monkeypatch.setattr(wx, "TheClipboard", clipboard)
    monkeypatch.setattr(
        wx, "FileDataObject", lambda: SimpleNamespace(GetFilenames=lambda: list(map(str, files)))
    )
    press(host, "V", ctrl=True, shift=before)
    slot = 1 if before else 2
    assert host._titles_of(side) == original[:slot] + ["X", "Y"] + original[slot:]
    assert view.selected_rows() == [slot, slot + 1]
    assert not host._queue.stop_after_current
    clipboard.Close.assert_called_once()
    press(host, "Z", ctrl=True)
    assert host._titles_of(side) == original


def test_empty_clipboard_never_arms_stop_after_current(host, monkeypatch):
    clipboard = Mock()
    clipboard.Open.return_value = False
    monkeypatch.setattr(wx, "TheClipboard", clipboard)
    press(host, "V", ctrl=True)
    assert host.said == ["Nothing to paste"]
    assert not host._queue.stop_after_current


def test_drag_preserves_block_and_interrupting_playback_cannot_move_an_unrelated_item(host):
    queue(host, 0, 1, 2, 3, 4)
    host._up_next_view.select_rows([0, 2])
    assert host._begin_drag("up_next", b"local", 2)
    assert not host._drop_rows(b"unknown", "playlist", 0)
    assert host._drop_rows(b"local", "up_next", 5)
    assert host._up_next.titles() == list("BDEAC")
    assert host._up_next_view.selected_rows() == [3, 4]
    press(host, "Z", ctrl=True)
    assert host._up_next.titles() == list("ABCDE")
    assert host._begin_drag("up_next", b"other", 0)
    host._after_track_finished()
    assert not host._drop_rows(b"other", "playlist", 1)
    assert host._up_next.titles() == list("BCDE")


def test_drop_between_lists_is_one_undo(host):
    host._playlist_view.select_rows([1, 2])
    assert host._begin_drag("playlist", b"ticket", 1)
    assert host._drop_rows(b"ticket", "up_next", 0)
    assert host._up_next.titles() == ["B", "C"]
    assert host._titles_of("playlist") == ["A", "D", "E"]
    press(host, "Z", ctrl=True)
    assert host._titles_of("playlist") == list("ABCDE")
    assert not host._up_next.entries


@pytest.mark.parametrize(("y", "slot"), [(0, 0), (8, 0), (18, 1), (29, 1), (33, 2), (50, 2)])
def test_visible_drop_line_matches_insertion_position(y, slot):
    from quill.ui.media.player_drag import insertion

    view = SimpleNamespace(
        GetItemCount=lambda: 2,
        HitTest=lambda p: (p[1] // 20 if p[1] < 40 else -1, 0),
        GetTopItem=lambda: 0,
        GetCountPerPage=lambda: 2,
        GetItemRect=lambda i: SimpleNamespace(top=i * 20, bottom=(i + 1) * 20, height=20),
    )
    assert insertion(view, 10, y) == (slot, slot * 20)


def test_j_filters_duplicates_live_and_enter_plays_the_chosen_row(host, monkeypatch):
    from quill.ui import searchable_picker

    host._playlist[4] = ("B", host._playlist[4][1])
    host.frame = Mock()

    def choose(*args, search_callback, **kwargs):
        assert search_callback("b") == ["2. B", "5. B"]
        assert search_callback("b 5.") == ["5. B"]
        assert search_callback("no match") == []
        return "5. B"

    monkeypatch.setattr(searchable_picker, "choose_searchable_option", choose)
    press(host, "J")
    assert host._playlist_index == 4
    assert host._playlist_view.focus == 4
    assert host.started == ["B"]


def test_command_line_opens_a_cue_once_with_chapter_navigation(host, quill_data_dir):
    path = quill_data_dir / "Disc.cue"
    (quill_data_dir / "Album.flac").touch()
    path.write_text(
        'FILE "Album.flac" WAVE\nTRACK 01 AUDIO\nTITLE "North"\nINDEX 01 00:00:00\n'
        'TRACK 02 AUDIO\nTITLE "South"\nINDEX 01 03:00:00\n'
    )
    host._player.set_chapters = Mock()
    host._refresh_chapters = Mock()
    host.duration = 600000
    assert host._open_launch_arguments([str(path)])
    assert host.started == ["Album"]
    assert host._chapter_nodes == [("North", ("seek", 0), 1), ("South", ("seek", 180000), 1)]
    assert host._chapters[-1].end_ms == 600000
    host._player.set_chapters.assert_called_once()


@pytest.mark.parametrize("answer", ["yes", "no", "cancel"])
def test_add_folder_asks_once_and_reports_skips(host, monkeypatch, quill_data_dir, answer):
    from pathlib import Path

    folder = Path(quill_data_dir) / "folder"
    folder.mkdir()
    (folder / "track.wv").touch()
    (folder / "notes.txt").touch()
    child = folder / "child"
    child.mkdir()
    (child / "part 2.mka").touch()
    host._show_message_box = Mock(
        return_value={"yes": wx.YES, "no": wx.NO, "cancel": wx.CANCEL}[answer]
    )
    host._task_manager = SimpleNamespace(
        submit=lambda name, work, **kwargs: kwargs["on_success"](name, work())
    )
    host._playlist_view.select_rows([1])
    host._add_folder_contents(folder)
    host._show_message_box.assert_called_once()
    titles = host._titles_of("playlist")
    if answer == "cancel":
        assert titles == list("ABCDE")
        return
    assert titles[2:-3] == (["part 2", "track"] if answer == "yes" else ["track"])
    assert "notes.txt" in host.said[-1]
    press(host, "Z", ctrl=True)
    assert host._titles_of("playlist") == list("ABCDE")


def test_shift_enter_queues_folder_without_stopping_track(host, quill_data_dir, monkeypatch):
    from unittest.mock import MagicMock

    host._play_row(1)
    folder = quill_data_dir / "Book"
    folder.mkdir()
    for file in ("2.aif", "1.dts"):
        (folder / file).touch()
    picker = MagicMock()
    picker.__enter__.return_value = picker
    picker.GetPath.return_value = str(folder)
    picker.ShowModal.return_value = wx.ID_OK
    host.frame = Mock()
    monkeypatch.setattr(wx, "DirDialog", lambda *_a, **_k: picker)
    monkeypatch.setattr("quill.apps.player_open.queue_held", lambda: True)
    host._on_open_folder()
    assert host._up_next.titles() == ["1", "2"]
    assert host.started == ["B"]
