"""Offline YouTube Comments paging with deliberately reordered task replies."""

from types import SimpleNamespace

import pytest

from quill.core.radio import youtube_comments as yc
from quill.ui.radio.youtube_comments_window import YouTubeCommentsWindow


@pytest.fixture
def comments():
    window = object.__new__(YouTubeCommentsWindow)
    r = SimpleNamespace(window=window, choice=0, tasks=[], requests=[], failures=[], said=[])
    window._busy = False
    window._limit = yc.MAX_COMMENTS - yc.PAGE_SIZE
    window._sort = yc.TOP
    window._generation = 0
    window._comments = [yc.Comment("one", "Reader", "Original")]
    window._shown = list(window._comments)
    window._page_url = "https://example.invalid/page"
    window.frame = SimpleNamespace(IsBeingDeleted=lambda: False)
    window._sort_choice = SimpleNamespace(
        SetSelection=lambda i: setattr(r, "choice", i), GetSelection=lambda: r.choice
    )
    window._announce = r.said.append
    window._on_failure = r.failures.append
    window._copy = SimpleNamespace(Enable=lambda value: None)
    window._more = SimpleNamespace(Enable=lambda enabled: setattr(r, "enabled", enabled))
    window._list = SimpleNamespace(GetSelection=lambda: 0)
    window.apply_filter = lambda **kw: setattr(window, "_shown", list(window._comments))
    window._task_manager = SimpleNamespace(
        submit=lambda name, work, **kw: r.tasks.append((work, kw))
    )

    def fetch(_url, options):
        request = options["extractor_args"]["youtube"]
        r.requests.append((request["comment_sort"][0], int(request["max_comments"][0])))
        return {"comments": [{"id": "two", "text": "Next", "author": "Viewer"}]}

    def deliver(index, error=False):
        work, callbacks = r.tasks[index]
        data = work()
        if error:
            callbacks["on_failure"]("op", RuntimeError("Please try again."))
        else:
            callbacks["on_success"]("op", data)

    window._fetch = fetch
    r.deliver = deliver
    return r


def test_failed_last_page_can_retry_the_same_limit(comments):
    r = comments
    w = r.window
    w.load_more()
    w.load_more()
    assert len(r.tasks) == 1 and not r.enabled
    r.deliver(0, error=True)
    assert r.enabled and w._selected().text == "Original"
    assert w._limit == yc.MAX_COMMENTS - yc.PAGE_SIZE
    w.load_more()
    r.deliver(1)
    assert r.requests == [(yc.TOP, yc.MAX_COMMENTS)] * 2
    assert w._limit == yc.MAX_COMMENTS and not r.enabled


def test_failed_sort_keeps_previous_order_page_and_selection_for_retry(comments):
    r = comments
    w = r.window
    r.choice = 1
    w._on_sort()
    r.deliver(0, error=True)
    assert (w._sort, r.choice, w._limit) == (yc.TOP, 0, yc.MAX_COMMENTS - yc.PAGE_SIZE)
    assert r.enabled and w._selected().text == "Original"
    assert r.failures == ["Please try again."]
    r.choice = 1
    w._on_sort()
    r.deliver(1)
    assert r.requests == [(yc.NEWEST, yc.PAGE_SIZE)] * 2
    assert (w._sort, r.choice, w._limit) == (yc.NEWEST, 1, yc.PAGE_SIZE)
    assert w._selected().text == "Next"


def test_replaced_page_failure_cannot_undo_a_successful_sort(comments):
    r = comments
    w = r.window
    w.load_more()
    r.choice = 1
    w._on_sort()
    r.deliver(1)
    r.deliver(0, error=True)
    assert not r.failures
    assert (w._sort, r.choice, w._limit) == (yc.NEWEST, 1, yc.PAGE_SIZE)
    assert w._selected().text == "Next"


def test_failed_sort_does_not_roll_back_to_an_unfinished_page(comments):
    r = comments
    w = r.window
    w.load_more()
    r.choice = 1
    w._on_sort()
    r.deliver(1, error=True)
    r.deliver(0)
    assert (w._sort, r.choice, w._limit) == (yc.TOP, 0, yc.MAX_COMMENTS - yc.PAGE_SIZE)
    assert r.enabled and w._selected().text == "Original"


def test_reselecting_displayed_order_cancels_the_pending_change(comments):
    r = comments
    w = r.window
    r.choice = 1
    w._on_sort()
    r.choice = 0
    w._on_sort()
    r.deliver(0)
    assert len(r.tasks) == 1
    assert (w._sort, r.choice, w._limit) == (yc.TOP, 0, yc.MAX_COMMENTS - yc.PAGE_SIZE)
    assert r.enabled and w._selected().text == "Original"


def test_failure_during_submission_keeps_retry_available(comments):
    def fail(*args, **kwargs):
        raise RuntimeError("Cannot start the request.")

    r = comments
    w = r.window
    w._task_manager.submit = fail
    w.load_more()
    assert not w._busy and r.enabled
    assert r.failures == ["Cannot start the request."]
    assert w._limit == yc.MAX_COMMENTS - yc.PAGE_SIZE


def test_response_after_disposal_cannot_change_sort_or_report_failure(comments):
    r = comments
    w = r.window
    r.choice = 1
    w._on_sort()
    w.frame.IsBeingDeleted = lambda: True
    r.deliver(0, error=True)
    assert not r.failures
    assert w._sort == yc.TOP and w._selected().text == "Original"
