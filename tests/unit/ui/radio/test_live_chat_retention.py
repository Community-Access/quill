"""Radio chat keeps native selection on surviving rows through feed eviction."""

from unittest.mock import Mock

import pytest

from quill.core.radio import youtube_live_chat as lc
from quill.ui.radio.youtube_live_chat_window import YouTubeLiveChatWindow
from tests.unit.ui.report_list_fake import FakeReportList


def _messages(*authors):
    return [lc.ChatMessage(str(index), author, "hello") for index, author in enumerate(authors)]


@pytest.fixture
def chat():
    chat = YouTubeLiveChatWindow.__new__(YouTubeLiveChatWindow)
    chat._feed = lc.ChatFeed(cap=3)
    chat._shown = []
    chat._closed = False
    chat._list = FakeReportList()
    chat._list.Freeze = Mock()
    chat._list.Thaw = Mock()
    chat._filter = Mock(GetValue=lambda: "")
    chat._applied_filter = ""
    chat._filter_timer = Mock()
    chat._follow = Mock(GetValue=lambda: False)
    chat._pause = Mock()
    chat._announce = Mock()
    chat._announcer = Mock()
    chat._full = Mock()
    chat._title = "Live"
    chat._status = Mock()
    return chat


def test_live_rows_match_the_capped_feed_without_rebuilding(chat):
    chat.receive(_messages("A", "B", "C"))
    chat._select(1)
    selected = chat._list.item(1)
    chat._list.events.clear()
    chat.receive(_messages("D"))
    assert chat._shown == chat._feed.messages
    assert chat._list.GetItemCount() == 3
    assert chat._list.item(0) == selected
    assert chat._list.GetFocusedItem() == chat._list.GetFirstSelected() == 0
    assert chat._selected().author == "B"
    assert not chat._list.events
    assert not chat._list.delete_all


def test_expired_filtered_row_clears_details_even_when_no_new_row_matches(chat):
    chat._filter.GetValue = lambda: "sun"
    chat.apply_filter()
    chat.receive(_messages("Sun", "Moon", "Earth"))
    chat._select(0)
    chat.receive(_messages("Star"))
    assert not chat._shown and not chat._list.GetItemCount()
    assert chat._selected() is None
    chat._full.SetValue.assert_called_with("")


def test_oversized_batch_only_inserts_survivors_and_keeps_follow(chat):
    chat._follow.GetValue = lambda: True
    chat._list_has_focus = lambda: True
    chat.receive(_messages("Before"))
    chat._select(0)
    chat.receive(_messages("A", "B", "C", "D"))
    assert chat._selected().author == "D"
    assert chat._list.GetItemCount() == 3
    assert len(chat._list.inserts) == 4
    assert chat._shown == chat._feed.messages


def test_paused_backlog_keeps_total_but_only_retains_newest_rows(chat):
    chat.receive(_messages("Before"))
    chat.set_paused(True)
    chat.receive(_messages("A", "B", "C", "D"))
    chat.receive(_messages("E"))
    assert chat._feed.unseen == 5
    assert len(chat._feed.held) == 3
    assert chat._list.GetItemCount() == 1
    chat.set_paused(False)
    assert [m.author for m in chat._shown] == ["C", "D", "E"]
    assert chat._shown == chat._feed.messages
    assert chat._feed.unseen == 0
    chat._announce.assert_called_with("Resumed. 5 new messages while paused.")


def test_filter_coalesces_edits_and_keeps_arrivals_on_the_displayed_query(chat):
    chat.receive(_messages("Sun", "Moon", "Earth"))
    for word in ("s", "su", "sun"):
        chat._filter.GetValue = Mock(return_value=word)
        chat._queue_filter(None)
    assert not chat._list.delete_all
    chat.receive(_messages("Star"))
    assert chat._shown == chat._feed.messages
    assert chat._filter_timer.StartOnce.call_count == 3
    chat.apply_filter()
    assert chat._list.delete_all == 1
    assert chat._shown == []
    chat._closed = True
    chat.apply_filter()
    assert chat._list.delete_all == 1


def test_drain_stays_within_the_real_limit_across_three_full_windows(chat):
    chat._feed = lc.ChatFeed()
    chat._reader = Mock()
    chat._playback_seconds = lambda: None
    for start in range(0, 3 * lc.MAX_MESSAGES, 500):
        batch = _messages(*(str(i) for i in range(start, start + 500)))
        chat._reader.drain.return_value = batch
        chat.drain()
        assert chat._shown == chat._feed.messages
        assert chat._list.GetItemCount() == len(chat._shown) <= lc.MAX_MESSAGES
    assert chat._shown[0].author == str(2 * lc.MAX_MESSAGES)
    assert "newest messages only" in chat._status.SetLabel.call_args.args[0]
    assert not chat._list.delete_all


def test_filter_full_history_repaints_once_and_restores_selected_row(chat):
    chat._feed = lc.ChatFeed()
    chat.receive(_messages(*(f"Speaker {i}" for i in range(lc.MAX_MESSAGES))))
    chat._select(lc.MAX_MESSAGES - 1)
    keep = chat._selected()
    for query in ["s", "sp", "speaker", "speaker 49"]:
        chat._filter.GetValue = Mock(return_value=query)
        chat._queue_filter(None)
    assert not chat._list.delete_all
    chat.apply_filter()
    chat.apply_filter()
    assert chat._list.delete_all == 1
    chat._list.Freeze.assert_called_once_with()
    chat._list.Thaw.assert_called_once_with()
    assert chat._selected() is keep


def test_filter_thaws_after_interrupted_update(chat):
    chat.receive(_messages("Ada", "Bea"))
    chat._filter.GetValue = lambda: "Ada"
    chat._list.InsertItem = Mock(side_effect=RuntimeError("interrupted"))
    with pytest.raises(RuntimeError, match="interrupted"):
        chat.apply_filter()
    chat._list.Thaw.assert_called_once_with()


@pytest.fixture
def posting(chat, monkeypatch):
    from quill.ui.radio import youtube_account_ui as account
    from quill.ui.radio.youtube_live_chat_ui import _sender

    chat._send_box = Mock()
    chat._send_box.GetValue.return_value = "first draft"
    chat._send_button = Mock()
    chat._send_pending = None
    chat._send = _sender(chat, "https://www.youtube.com/watch?v=abcdefghijk")
    # Stop at the consent/task boundary. Nothing contacts YouTube.
    chat.submit = Mock(return_value=True)
    monkeypatch.setattr(account, "run_write", chat.submit)
    return chat


def test_repeated_enter_or_send_submits_once_and_preserves_next_draft(posting):
    chat = posting
    chat.send_typed()
    for _ in range(20):
        chat.send_typed()
    chat.submit.assert_called_once()
    chat._send_button.Enable.assert_called_once_with(False)
    chat._send_box.GetValue.return_value = "next draft"
    chat.submit.call_args.args[3](None)
    chat._send_box.SetValue.assert_not_called()
    chat._send_button.Enable.assert_called_with(True)
    chat.send_typed()
    assert chat.submit.call_count == 2
    chat.submit.call_args.args[3](None)
    chat._send_box.SetValue.assert_called_once_with("")


def test_failure_and_cancel_allow_manual_retry_and_outdated_success_is_ignored(posting):
    chat = posting
    chat.submit.return_value = False
    chat.send_typed()
    chat._send_button.Enable.assert_called_with(True)
    chat.submit.return_value = True
    chat.send_typed()
    stale = chat.submit.call_args.args[3]
    chat.submit.call_args.kwargs["on_failed"]("declined")
    chat._send_button.Enable.assert_called_with(True)
    chat.send_typed()
    stale(None)
    chat.send_typed()
    assert chat.submit.call_count == 3
    chat._send_box.SetValue.assert_not_called()
    chat._send_button.Enable.assert_called_with(False)


def test_nested_consent_does_not_submit_twice_and_closed_controls_are_untouched(posting):
    chat = posting

    def confirm(*args, **kwargs):
        chat.submit.side_effect = None
        chat.send_typed()
        return True

    chat.submit.side_effect = confirm
    chat.send_typed()
    chat.submit.assert_called_once()
    chat._closed = True
    chat.submit.call_args.args[3](None)
    chat._send_button.Enable.assert_called_once_with(False)
    chat._send_box.SetValue.assert_not_called()
    chat._announce.assert_not_called()


def test_submit_error_keeps_draft_unlocks_and_does_not_speak_exception(posting):
    chat = posting
    chat.submit.side_effect = RuntimeError("private data")
    chat.send_typed()
    chat._send_box.SetValue.assert_not_called()
    chat._send_button.Enable.assert_called_with(True)
    assert "private data" not in str(chat._announce.call_args)
    chat.submit.side_effect = None
    chat.send_typed()
    assert chat.submit.call_count == 2


@pytest.fixture
def replay(chat):
    from quill.core.radio.youtube_live_chat_reader import ChatReader
    from quill.ui.radio.youtube_live_chat_ui import _playback_seconds

    player = Mock()
    url = "https://www.youtube.com/watch?v=abcdefghijk"
    player.state.station.stream_url = url
    player.is_seekable.return_value = True
    player.position_ms.return_value = 0
    chat._reader = ChatReader("offline")
    chat._playback_seconds = _playback_seconds(Mock(_radio_controller=player), url)
    return chat, player


def test_player_clock_releases_only_due_rows_stably_even_during_chat_pause(replay):
    chat, player = replay
    for name, offset in [("late", 3), ("middle", 2), ("a", 1), ("b", 1), ("live", -1)]:
        chat._reader.messages.put_nowait(lc.ChatMessage(name, name, "hi", offset_seconds=offset))
    chat.drain()
    assert [m.author for m in chat._shown] == ["live"]
    chat.set_paused(True)
    player.position_ms.return_value = 2000
    chat.drain()
    chat.drain()
    assert chat._feed.unseen == 3
    assert [m.author for m in chat._shown] == ["live"]
    chat.set_paused(False)
    assert [m.author for m in chat._shown] == ["a", "b", "middle"]
    player.position_ms.return_value = 3000
    chat.drain()
    assert [m.author for m in chat._shown] == ["b", "middle", "late"]


def test_long_replay_stops_reading_ahead_and_catches_up_in_bounded_turns(replay):
    chat, player = replay
    chat._feed = lc.ChatFeed()
    total = lc.MAX_MESSAGES + 500
    for start in range(0, total, 500):
        for i in range(start, start + 500):
            chat._reader.messages.put_nowait(
                lc.ChatMessage(str(i), "A", "hi", offset_seconds=i + 1)
            )
        chat.drain()
    for _ in range(50):
        chat.drain()
    assert chat._reader.messages.qsize() == 500
    assert not chat._shown
    player.position_ms.return_value = total * 1000
    seen = []
    for _ in range(total // 500):
        chat.drain()
        batch = chat._announcer.offer.call_args.args[0]
        assert len(batch) == 500
        seen.extend(int(m.message_id) for m in batch)
    assert seen == list(range(total))
    assert chat._reader.messages.empty()
    assert chat._shown == chat._feed.messages
    assert len(chat._shown) == lc.MAX_MESSAGES


def test_playback_stops_with_rows_pending_then_shows_everything_in_order(replay):
    chat, player = replay
    chat._reader.messages.put_nowait(lc.ChatMessage("one", "One", "hi", offset_seconds=1))
    chat.drain()
    assert not chat._shown
    player.state.station = None
    chat._reader.messages.put_nowait(lc.ChatMessage("two", "Two", "hi", offset_seconds=2))
    chat.drain()
    chat.drain()
    assert [m.author for m in chat._shown] == ["One", "Two"]
