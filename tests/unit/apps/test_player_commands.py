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
