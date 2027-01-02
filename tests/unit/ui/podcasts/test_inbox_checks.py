"""The Inbox is reviewed first: Space checks, and only a chosen command queues."""

from __future__ import annotations

import ctypes
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from quill.core.podcasts.inbox import inbox_pairs  # noqa: E402
from quill.core.podcasts.models import PodcastEpisode, PodcastShow  # noqa: E402
from quill.ui import undo_last_ui  # noqa: E402
from quill.ui.podcasts import (  # noqa: E402
    clear_inbox,
    inbox_checked_queue,
    inbox_checks,
    mark_episodes,
)
from tests.unit.apps.cast_menu_rows import real_cast_frame  # noqa: E402

pytestmark = pytest.mark.skipif(not mark_episodes.available(wx), reason="native checkboxes")


@pytest.fixture
def cast(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    with real_cast_frame(monkeypatch) as frame:
        library = frame._podcast_library
        library.settings.inbox_mode = "exclude"
        library.shows.append(
            PodcastShow(
                id="s",
                title="Daily",
                feed_url="https://a.test/f",
                episodes=[
                    PodcastEpisode(
                        guid=f"e{n}",
                        title=f"Episode {n}",
                        audio_url=f"https://a.test/{n}.mp3",
                        published=f"2026-12-{10 + n:02d}T08:00:00+00:00",
                    )
                    for n in range(4)
                ],
            )
        )
        # Queuing may download; no test may reach the network.
        monkeypatch.setattr(frame._podcast_download_queue, "enqueue", lambda *_a, **_k: None)
        frame.said = []
        frame.asked = []
        frame.answer = wx.YES
        monkeypatch.setattr(frame, "_announce", lambda text, *_a, **_k: frame.said.append(text))
        monkeypatch.setattr(frame, "_save_podcast_library", lambda *_a, **_k: None)

        def ask(message, *_a, **_k):
            frame.asked.append(message)
            return frame.answer

        monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", ask)
        frame.undo = []
        monkeypatch.setattr(
            undo_last_ui, "remember", lambda verb, *a, **_k: frame.undo.append((verb, a[2]))
        )
        frame.show_place("inbox", focus=True)
        yield frame


class _Key:
    """A key press, as the list's own handler sees it."""

    def __init__(self, code: int, *, ctrl: bool = False) -> None:
        self.code, self.ctrl, self.skipped = code, ctrl, False

    def GetKeyCode(self) -> int:  # noqa: N802
        return self.code

    def ControlDown(self) -> bool:  # noqa: N802
        return self.ctrl

    def ShiftDown(self) -> bool:  # noqa: N802
        return False

    def AltDown(self) -> bool:  # noqa: N802
        return False

    def HasAnyModifiers(self) -> bool:  # noqa: N802
        return self.ctrl

    def Skip(self) -> None:  # noqa: N802
        self.skipped = True


def _space(cast, *guids: str) -> None:
    listing = cast._episodes
    rows = [cast._list_rows.index(("episode", f"s\x00{guid}")) for guid in guids]
    for row in range(listing.GetItemCount()):
        listing.Select(row, on=row in rows)
    listing.Focus(rows[-1])
    cast._on_content_list_key(_Key(wx.WXK_SPACE))


def _checked(cast) -> list[str]:
    return [episode.guid for _show, episode in inbox_checks.checked_pairs(cast)]


def _waiting(cast) -> set[str]:
    return {episode.guid for _show, episode in inbox_pairs(cast._podcast_library)}


def _queue(cast) -> list[str]:
    return [item.episode_guid for item in cast._podcast_library.queue]


def _native_state(cast, guid: str) -> int:
    """What Windows, and so a screen reader, is told: 0 none, 1 unchecked, 2 checked."""
    row = cast._list_rows.index(("episode", f"s\x00{guid}"))
    send = ctypes.windll.user32.SendMessageW
    send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    return send(int(cast._episodes.GetHandle()), 0x102C, row, 0xF000) >> 12


def test_space_checks_and_unchecks_and_does_nothing_else(cast) -> None:
    assert _native_state(cast, "e1") == 1
    _space(cast, "e1")
    assert _checked(cast) == ["e1"] and _native_state(cast, "e1") == 2
    assert _queue(cast) == [] and len(_waiting(cast)) == 4
    assert cast.said == []  # the control says it; Cast does not say it again
    _space(cast, "e1")
    assert _checked(cast) == [] and _native_state(cast, "e1") == 1


def test_space_sets_every_selected_row_to_the_same_state(cast) -> None:
    _space(cast, "e0")
    _space(cast, "e0", "e1", "e2")  # the focused row, e2, was unchecked
    assert set(_checked(cast)) == {"e0", "e1", "e2"}
    _space(cast, "e0", "e1")
    assert _checked(cast) == ["e2"]


def test_ctrl_space_is_left_to_the_list(cast) -> None:
    key = _Key(wx.WXK_SPACE, ctrl=True)
    cast._on_content_list_key(key)
    assert key.skipped and _checked(cast) == []


def test_other_places_have_no_boxes_and_space_still_queues(cast) -> None:
    _space(cast, "e1")
    cast.show_place("new_episodes", focus=True)
    assert not cast._episodes.HasCheckBoxes() and _native_state(cast, "e1") == 0
    _space(cast, "e2")
    assert _queue(cast) == ["e2"]
    cast.show_place("inbox", focus=True)
    assert cast._episodes.HasCheckBoxes() and _native_state(cast, "e1") == 2


def test_checks_follow_the_episode_not_the_row(cast) -> None:
    _space(cast, "e1")
    cast._podcast_library.shows[0].episodes.insert(
        0,
        PodcastEpisode(
            guid="new",
            title="Brand new",
            audio_url="https://a.test/new.mp3",
            published="2026-12-30T08:00:00+00:00",
        ),
    )
    cast._refresh_place(keep=True)
    assert _checked(cast) == ["e1"]
    assert _native_state(cast, "e1") == 2 and _native_state(cast, "new") == 1


def test_an_episode_that_leaves_the_inbox_is_no_longer_checked(cast) -> None:
    _space(cast, "e1")
    episode = cast._podcast_library.shows[0].find_episode("e1")
    episode.played = True
    assert _checked(cast) == []
    episode.played = False
    assert _checked(cast) == []


def test_add_checked_queues_in_inbox_order_and_leaves_the_inbox(cast) -> None:
    order = [row[1].split("\x00")[1] for row in cast._list_rows]
    for guid in reversed(order[:2]):
        _space(cast, guid)
    inbox_checked_queue.add_checked(cast)
    assert _queue(cast) == order[:2]
    assert len(_waiting(cast)) == 4 and _checked(cast) == [] and cast.asked == []
    assert cast.said[-1].startswith("Added 2 episodes to the Play Queue.")
    cast.undo[0][1]()
    assert _queue(cast) == []


def test_add_checked_takes_them_out_when_that_setting_is_on(cast) -> None:
    cast._podcast_library.extra_settings["inbox_leave_when_queued"] = True
    _space(cast, "e1")
    inbox_checked_queue.add_checked(cast)
    assert _waiting(cast) == {"e0", "e2", "e3"}
    assert len(cast.undo) == 1
    cast.undo[0][1]()
    assert len(_waiting(cast)) == 4 and _queue(cast) == []


def test_add_and_clear_asks_once_and_is_one_undo(cast) -> None:
    _space(cast, "e1", "e2")
    inbox_checked_queue.add_checked_and_clear(cast)
    assert len(cast.asked) == 1
    assert "Add 2 episodes to the Play Queue and clear the other 2" in cast.asked[0]
    assert set(_queue(cast)) == {"e1", "e2"} and _waiting(cast) == set()
    assert not any(e.played for e in cast._podcast_library.shows[0].episodes)
    assert [verb for verb, _run in cast.undo] == ["Add Checked and Clear the Rest"]
    cast.undo[0][1]()
    assert len(_waiting(cast)) == 4 and _queue(cast) == []


def test_answering_no_keeps_the_checks(cast) -> None:
    _space(cast, "e1")
    cast.answer = wx.NO
    inbox_checked_queue.add_checked_and_clear(cast)
    assert _checked(cast) == ["e1"] and _queue(cast) == [] and len(_waiting(cast)) == 4


def test_the_question_mentions_what_a_filter_hides(cast, monkeypatch) -> None:
    _space(cast, "e1")
    monkeypatch.setattr(cast, "_episode_show_filter", lambda: "downloaded")
    inbox_checked_queue.add_checked_and_clear(cast)
    assert "1 episode you checked is not shown now." in cast.asked[0]
    assert "3 episodes to be cleared are not shown now." in cast.asked[0]
    assert _waiting(cast) == set() and _queue(cast) == ["e1"]


def test_clearing_afterwards_can_open_the_queue(cast) -> None:
    cast._podcast_library.extra_settings["inbox_clear_opens_queue"] = True
    _space(cast, "e1")
    inbox_checked_queue.add_checked_and_clear(cast)
    assert cast._current_place == "queue"
    assert cast.said[-1].count("Now in the Play Queue.") == 1


def test_clear_inbox_warns_about_checked_but_unqueued(cast) -> None:
    _space(cast, "e1", "e2")
    cast._podcast_library.queue_episode("s", "e1", "test")
    cast.answer = wx.NO
    clear_inbox.clear_inbox(cast)
    assert "Warning: 1 episode you checked is not in the Play Queue" in cast.asked[0]


def test_with_nothing_checked_the_commands_are_dimmed_with_a_reason(cast) -> None:
    assert all(reason for _label, _run, reason in inbox_checked_queue.menu_rows(cast))
    inbox_checked_queue.add_checked(cast)
    assert cast.said[-1].startswith("No episodes are checked.")
    _space(cast, "e1")
    assert not any(reason for _label, _run, reason in inbox_checked_queue.menu_rows(cast))


def test_uncheck_all(cast) -> None:
    _space(cast, "e1", "e2")
    inbox_checks.uncheck_all(cast)
    assert _checked(cast) == [] and _native_state(cast, "e1") == 1
    assert cast.said[-1] == "Unchecked 2 episodes."


def test_enter_still_plays(cast, monkeypatch) -> None:
    opened = []
    monkeypatch.setattr(cast, "_activate_content_row", opened.append)
    cast._episodes.Focus(0)
    cast._on_content_list_key(_Key(wx.WXK_RETURN))
    assert len(opened) == 1 and _checked(cast) == []
