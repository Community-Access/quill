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
    assert not chat._list.delete_all
