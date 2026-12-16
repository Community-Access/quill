"""QUILL Player's Up Next in the real window (player.md section 10).

What a listener meets: the list after the Playlist, named with its count and
never empty of words; Q and Shift+Q from either list; the moves in both lists
saying one line each, with focus on the moved item; grab mode and its Escape;
cut and paste and its Escape; moves between the lists as one undo; Up Next
playing first, then the Playlist from where it was; a queue hand-over that
leaves the window alone; and the queue kept across launches.
"""

from __future__ import annotations

import gc
import json
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")


@pytest.fixture
def player(quill_data_dir: Path, wx_session_app):
    from quill.apps.player import QuillMediaPlayerFrame

    frame = QuillMediaPlayerFrame()
    said: list[str] = []
    frame._announce = said.append  # type: ignore[method-assign]
    frame.said = said
    try:
        yield frame
    finally:
        for timer in [o for o in gc.get_objects() if isinstance(o, wx.Timer)]:
            if timer.IsRunning():
                timer.Stop()
        frame.frame.Destroy()


def _tracks(tmp_path: Path, *names: str) -> list[Path]:
    paths = []
    for name in names:
        path = tmp_path / f"{name}.mp3"
        path.write_bytes(b"")
        paths.append(path)
    return paths


def _fill(player, tmp_path: Path, *names: str) -> None:
    from quill.core.media.player_playlist import track_item

    items = [track_item(path) for path in _tracks(tmp_path, *names)]
    player._replace_playlist(items, whole_book=False, current=-1)


def _focus(monkeypatch, window) -> None:
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: window))


class _Key:
    def __init__(
        self, code: int, *, ctrl: bool = False, shift: bool = False, alt: bool = False
    ) -> None:
        self._code, self._ctrl, self._shift, self._alt = code, ctrl, shift, alt
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx API
        return self._code

    def ControlDown(self) -> bool:  # noqa: N802 - wx API
        return self._ctrl

    def ShiftDown(self) -> bool:  # noqa: N802 - wx API
        return self._shift

    def AltDown(self) -> bool:  # noqa: N802 - wx API
        return self._alt

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx API
        self.skipped = skip


def _queued(player) -> list[str]:
    return player._up_next.titles()


def _queue(player, tmp_path: Path, monkeypatch, *names: str) -> None:
    """Fill the Playlist with *names* and queue every one of them with Q."""
    _fill(player, tmp_path, *names)
    _focus(monkeypatch, player._playlist_view)
    for row in range(len(names)):
        player._playlist_view.select_rows([row])
        player._on_player_char_hook(_Key(ord("Q")))


# -- the list (10.3) -----------------------------------------------------------


def test_up_next_comes_straight_after_the_playlist(player) -> None:
    children = list(player._main_panel.GetChildren())
    assert children.index(player._playlist_view) + 1 == children.index(player._up_next_view)


def test_empty_up_next_says_what_to_do_and_selects_nothing(player) -> None:
    from quill.core.media.up_next import EMPTY_ROW

    view = player._up_next_view
    assert view.GetName() == "Up Next, empty"
    assert view.GetItemText(0) == EMPTY_ROW
    assert view.selected_rows() == []
    assert view.GetHelpText()  # F1 answers on it


def test_q_queues_and_the_status_column_says_its_place(
    player, tmp_path: Path, monkeypatch
) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    assert _queued(player) == ["Alpha", "Bravo"]
    assert player.said[-1] == "Queued, 2nd"
    assert player._playlist_view.GetItemText(1, 3).endswith("Up next, 2nd")
    assert player._up_next_view.GetName() == "Up Next, 2 items"


def test_q_on_a_queued_item_takes_it_off_again(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha")
    player._on_player_char_hook(_Key(ord("Q")))
    assert _queued(player) == []
    assert player.said[-1] == "Taken off Up Next"


def test_shift_q_plays_next(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    player._playlist_view.select_rows([2])
    player._on_player_char_hook(_Key(ord("Q"), shift=True))
    assert _queued(player) == ["Charlie", "Alpha", "Bravo"]
    assert player.said[-1] == "Plays next"


def test_the_list_keys_outside_the_lists_are_refused_in_words(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha")
    player._playlist_view.select_rows([0])
    _focus(monkeypatch, player._deck)
    player._on_player_char_hook(_Key(ord("Q")))
    assert _queued(player) == []
    assert player.said[-1].startswith("That key works in the Playlist and Up Next")


# -- moving (10.5) -----------------------------------------------------------------


def test_a_move_in_up_next_says_one_line_and_focus_follows(
    player, tmp_path: Path, monkeypatch
) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo", "Charlie")
    view = player._up_next_view
    _focus(monkeypatch, view)
    view.select_rows([0])
    before = len(player.said)
    player._on_playlist_move_down()  # Alt+Down's menu row
    assert _queued(player) == ["Bravo", "Alpha", "Charlie"]
    assert player.said[before:] == ["2 of 3, after Bravo"]  # once, and never the title
    assert view.selected_rows() == [1]
    player._on_playlist_move_down()  # pressed again, the same item moves again
    assert _queued(player) == ["Bravo", "Charlie", "Alpha"]


def test_a_held_alt_down_speaks_its_first_and_last_place_only(
    player, tmp_path: Path, monkeypatch
) -> None:
    from quill.apps import player_list_edit

    later: list[tuple] = []

    class _Pending:
        def __init__(self, ms, call, *args) -> None:
            self.args = (call, *args)
            later.append(self.args)

        def Stop(self) -> None:  # noqa: N802 - wx API
            later.remove(self.args)

    monkeypatch.setattr(player_list_edit, "_later", _Pending)
    _fill(player, tmp_path, *(f"Track {n}" for n in range(1, 8)))
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    before = len(player.said)
    for _ in range(5):  # a held key: five moves, well inside the repeat window
        player._on_playlist_move_down()
    assert player.said[before:] == ["2 of 7, after Track 2"]  # the first, at once
    assert len(later) == 1  # and one more, the last, once the key rests
    call, words = later[0]
    assert words == "6 of 7, after Track 6"
    assert player._playlist_view.selected_rows() == [5]  # focus stayed on it


def test_alt_end_and_alt_home_and_the_edges(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo", "Charlie")
    view = player._up_next_view
    _focus(monkeypatch, view)
    view.select_rows([0])
    player._on_player_char_hook(_Key(wx.WXK_END, alt=True))
    assert _queued(player)[-1] == "Alpha"
    player._on_player_char_hook(_Key(wx.WXK_DOWN, alt=True))  # left to the menu row
    player._on_playlist_move_down()
    assert player.said[-1] == "Already at the bottom"  # edges never wrap
    player._on_player_char_hook(_Key(wx.WXK_HOME, alt=True))
    assert _queued(player)[0] == "Alpha"


def test_ten_places_in_the_playlist(player, tmp_path: Path, monkeypatch) -> None:
    names = [f"Track {n:02}" for n in range(1, 16)]
    _fill(player, tmp_path, *names)
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_player_char_hook(_Key(wx.WXK_PAGEDOWN, alt=True))
    assert player._playlist[10][0] == "Track 01"
    assert player.said[-1].startswith("11 of 15")


def test_move_to_by_title(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie", "Delta")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])

    def _answer(dialog, _title):
        dialog.type_text("after charlie")
        return wx.ID_OK

    monkeypatch.setattr(player, "_show_modal_dialog", _answer)
    player._on_player_char_hook(_Key(ord("M")))
    assert [i[0] for i in player._playlist] == ["Bravo", "Charlie", "Alpha", "Delta"]
    assert player.said[-1] == "3 of 4, after Charlie"


def test_move_to_cancelled_changes_nothing(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    monkeypatch.setattr(player, "_show_modal_dialog", lambda _d, _t: wx.ID_CANCEL)
    player._on_move_to()
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo"]


# -- grab mode (10.6) ----------------------------------------------------------------


def test_grab_walks_the_item_and_escape_puts_it_back(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_player_char_hook(_Key(ord("M"), shift=True))
    assert player.said[-1].startswith("Picked up Alpha")
    player._on_player_char_hook(_Key(wx.WXK_DOWN))
    assert [i[0] for i in player._playlist] == ["Bravo", "Alpha", "Charlie"]
    assert player.said[-1] == "after Bravo"
    player._on_player_char_hook(_Key(ord("X")))  # letters do nothing while held
    assert player._grab is not None
    player._on_player_char_hook(_Key(wx.WXK_ESCAPE))
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo", "Charlie"]
    assert player.said[-1].startswith("Put back")
    assert player._playlist_view.selected_rows() == [0]


def test_grab_enter_drops_it_as_one_change(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_grab()
    player._on_player_char_hook(_Key(wx.WXK_DOWN))
    player._on_player_char_hook(_Key(wx.WXK_DOWN))
    player._on_player_char_hook(_Key(wx.WXK_DOWN))
    assert player.said[-1] == "Already at the bottom"
    player._on_player_char_hook(_Key(wx.WXK_RETURN))
    assert player.said[-1].startswith("Dropped, 3 of 3")
    player._on_list_undo()
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo", "Charlie"]


# -- cut and paste ---------------------------------------------------------------------


def test_cut_marks_the_row_and_escape_cancels(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_player_char_hook(_Key(ord("X"), ctrl=True))
    assert player._playlist_view.GetItemText(0, 3) == "Cut"
    assert player.said[-1].startswith("Cut.")
    player._on_player_char_hook(_Key(wx.WXK_ESCAPE))
    assert player.said[-1] == "Cut cancelled"
    assert player._playlist_view.GetItemText(0, 3) == ""


def test_cut_then_paste_after(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_player_char_hook(_Key(ord("X"), ctrl=True))
    player._playlist_view.select_rows([2])
    player._on_player_char_hook(_Key(ord("V"), ctrl=True))
    assert [i[0] for i in player._playlist] == ["Bravo", "Charlie", "Alpha"]
    assert player.said[-1] == "3 of 3, after Charlie"


# -- between the lists, and undo ----------------------------------------------------------


def test_moving_to_up_next_and_back_is_one_undo_each(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_player_char_hook(_Key(wx.WXK_RIGHT, ctrl=True, shift=True))
    assert [i[0] for i in player._playlist] == ["Bravo"]
    assert _queued(player) == ["Alpha"]
    assert player.said[-1].startswith("Moved Alpha to Up Next")
    player._on_list_undo()
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo"]
    assert _queued(player) == []
    player._on_list_redo()
    assert _queued(player) == ["Alpha"]


def test_clear_up_next_then_undo(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    player._on_clear_up_next()
    assert _queued(player) == []
    assert player.said[-1] == "Up Next cleared. Ctrl+Z brings it back."
    player._on_list_undo()
    assert _queued(player) == ["Alpha", "Bravo"]


def test_delete_in_up_next_takes_it_off_and_keeps_the_playlist(
    player, tmp_path: Path, monkeypatch
) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    _focus(monkeypatch, player._up_next_view)
    player._up_next_view.select_rows([0])
    player._on_list_remove()
    assert _queued(player) == ["Bravo"]
    assert len(player._playlist) == 2


# -- play order (10.2) ----------------------------------------------------------------------


def _recording_play(player, monkeypatch) -> list[str]:
    started: list[str] = []

    def _play(payload, title, autoplay=False):
        started.append(title)
        player._note_heard(title, payload)
        return True

    monkeypatch.setattr(player, "_play_payload", _play)
    return started


def test_up_next_plays_first_then_the_playlist_carries_on(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    started = _recording_play(player, monkeypatch)
    player._play_row(0)
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([2])
    player._on_player_char_hook(_Key(ord("Q")))
    player._after_track_finished()
    assert started[-1] == "Charlie"
    assert _queued(player) == []  # it left Up Next as it started
    player._after_track_finished()
    assert started[-1] == "Bravo"  # the Playlist, after the row it was on


def test_stop_after_current_stops_before_up_next(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha")
    started = _recording_play(player, monkeypatch)
    player._play_queue().stop_after_current = True
    player._after_track_finished()
    assert started == []
    assert _queued(player) == ["Alpha"]
    assert player._play_queue().stop_after_current is False


def test_z_goes_back_through_what_was_heard(player, tmp_path: Path, monkeypatch) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    started = _recording_play(player, monkeypatch)
    player._play_row(0)
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([2])
    player._on_player_char_hook(_Key(ord("Q")))
    player._winamp_step(1)  # B: Up Next first
    assert started[-1] == "Charlie"
    player._winamp_step(-1)  # Z: back to what played before it
    assert started[-1] == "Alpha"


def test_where_am_i_ends_with_what_is_queued(player, tmp_path: Path, monkeypatch) -> None:
    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    assert player._up_next_tail() == "Then: Alpha, and 1 more queued"


# -- adding from outside (10.4) and keeping it (10.7) ----------------------------------------


def test_a_queue_hand_over_leaves_the_window_alone(player, tmp_path: Path, monkeypatch) -> None:
    from quill.core.ipc import OpenRequest

    (track,) = _tracks(tmp_path, "Alpha")
    raised: list[bool] = []
    monkeypatch.setattr(player, "_restore_from_tray", lambda: raised.append(True))
    player._take_handover([OpenRequest(path=track, action="queue")])
    assert _queued(player) == ["Alpha"]
    assert raised == []
    assert player.said == ["Queued, 1st"]


def test_up_next_is_kept_and_read_back(player, tmp_path: Path, monkeypatch) -> None:
    from quill.core.media.up_next import FILE_NAME, load_up_next
    from quill.core.paths import app_data_dir

    _queue(player, tmp_path, monkeypatch, "Alpha", "Bravo")
    saved = json.loads((app_data_dir() / FILE_NAME).read_text(encoding="utf-8"))
    assert [e["title"] for e in saved["entries"]] == ["Alpha", "Bravo"]
    entries, problem = load_up_next(app_data_dir())
    assert [e.title for e in entries] == ["Alpha", "Bravo"] and problem == ""


def test_the_book_library_queues_with_q(wx_session_app) -> None:
    from quill.core.media.librivox import LibriVoxBook
    from quill.ui.media.library_dialog import LibraryDialog

    queued: list[tuple[str, bool]] = []
    dialog = LibraryDialog(
        None, search_fn=lambda _q: [], on_queue=lambda book, nxt: queued.append((book.title, nxt))
    )
    try:
        dialog._show_results([LibriVoxBook(book_id="1", title="Emma")])
        dialog._on_results_key(_Key(ord("Q"), shift=True))
        assert queued == [("Emma", True)]
    finally:
        dialog.Destroy()


@pytest.mark.parametrize(
    ("phrase", "action"),
    [
        ("queue this", "queue"),
        ("play this next", "play_next"),
        ("what's next", "whats_next"),
        ("next chapter", "next_chapter"),
    ],
)
def test_the_voice_phrases(phrase: str, action: str) -> None:
    from quill.core.media.voice import parse_voice_command

    intent = parse_voice_command(phrase)
    assert intent is not None and intent.action == action


def test_launch_mode_and_the_queue_hand_over() -> None:
    from quill.apps.player_address import hand_over, launch_mode

    assert launch_mode(["--queue", "a.mp3"]) == "queue"
    assert launch_mode(["--play-next", "a.mp3"]) == "play-next"
    assert launch_mode(["a.mp3"]) == "open"
    sent: list[tuple] = []
    hand_over(
        ["a.mp3", "https://example.org/x.mp3"],
        lambda path, **kw: sent.append((path, kw.get("action"))),
        slot="player",
        mode="queue",
    )
    assert [action for _p, action in sent] == ["queue", "queue-address"]


# -- the accessibility review's fixes (2026-12-15) --------------------------------------


def test_a_held_item_refuses_alt_chords_and_hints_once(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    _focus(monkeypatch, player._playlist_view)
    player._playlist_view.select_rows([0])
    player._on_grab()
    player._on_player_char_hook(_Key(wx.WXK_DOWN, alt=True))  # would move it for real
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo", "Charlie"]
    assert player.said[-1].startswith("Holding Alpha.")
    before = len(player.said)
    player._on_player_char_hook(_Key(ord("Z")))
    assert len(player.said) == before  # the hint is said once, not on every key
    event = _Key(wx.WXK_F1)
    assert not player._list_keys(event)  # F1 still answers while it is held


def test_leaving_the_list_puts_a_held_item_back_and_says_so(
    player, tmp_path: Path, monkeypatch
) -> None:
    _fill(player, tmp_path, "Alpha", "Bravo", "Charlie")
    view = player._playlist_view
    _focus(monkeypatch, view)
    view.select_rows([0])
    player._on_grab()
    player._on_player_char_hook(_Key(wx.WXK_DOWN))

    class _Blur:
        def GetEventObject(self):  # noqa: N802 - wx API
            return view

        def Skip(self) -> None:  # noqa: N802 - wx API
            pass

    player._on_list_blur(_Blur())
    assert [i[0] for i in player._playlist] == ["Alpha", "Bravo", "Charlie"]
    assert player.said[-1].startswith("Put back, 1 of 3")
    assert player._grab is None


def test_commands_on_an_empty_up_next_say_it_is_empty(player, monkeypatch) -> None:
    _focus(monkeypatch, player._up_next_view)
    player._on_list_remove()
    player._on_move_to()
    player._play_up_next_row(0)
    assert player.said == ["Up Next is empty."] * 3


def test_move_to_with_no_match_says_so_and_stays_open(wx_session_app) -> None:
    from quill.ui.media.move_to_dialog import MoveToDialog

    said: list[str] = []
    dialog = MoveToDialog(None, what="Alpha", find=lambda _t: [], announce=said.append)
    try:
        ended: list[int] = []
        dialog.EndModal = ended.append  # type: ignore[method-assign]
        dialog.type_text("nowhere")
        dialog._on_enter()  # the Move button runs the same check
        assert ended == []
        assert said[-1].startswith("No place matches")
    finally:
        dialog.Destroy()
