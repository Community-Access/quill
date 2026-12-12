"""One feed against a deadline, and a stopped check (F-09).

Kept from the retired refresh-batch tests when QUILL Cast's feed checks moved to
``check_monitor`` and ``check_run``: the batch went, but the bounds on a single
fetch live in ``feed_reader`` and still need saying.
"""

from __future__ import annotations

import time

import pytest

from quill.core.podcasts import feed_reader
from quill.stability.task_manager import CancelledError


class _Dribble:
    """A response that hands back one byte per read, for ever."""

    def __init__(self) -> None:
        self.reads = 0

    def read(self, _n: int = -1) -> bytes:
        self.reads += 1
        return b"x"


def test_a_feed_that_dribbles_past_its_deadline_is_stopped() -> None:
    response = _Dribble()
    with pytest.raises(feed_reader.FeedTimeoutError) as caught:
        feed_reader._read_bounded(response, time.monotonic() + 0.05, None)
    assert caught.value.code == "QUILL-PODCASTS-FEED-TIMEOUT"
    assert response.reads > 1


def test_a_stopped_check_stops_a_fetch_between_reads() -> None:
    response = _Dribble()
    answers = iter([False, False, True])
    with pytest.raises(CancelledError):
        feed_reader._read_bounded(response, None, lambda: next(answers))
    assert response.reads == 2


def test_without_bounds_the_body_is_read_in_one_call_as_before() -> None:
    class _Whole:
        def __init__(self) -> None:
            self.sizes: list[int] = []

        def read(self, n: int = -1) -> bytes:
            self.sizes.append(n)
            return b"<rss/>"

    response = _Whole()
    assert feed_reader._read_bounded(response, None, None) == b"<rss/>"
    assert response.sizes == [feed_reader._MAX_BYTES]


def test_a_cancelled_check_does_not_parse_what_it_fetched(monkeypatch) -> None:
    monkeypatch.setattr(feed_reader, "_fetch_feed_bytes", lambda *a, **k: b"<rss/>")
    parsed: list[bytes] = []
    monkeypatch.setattr(feed_reader, "parse_feed", parsed.append)
    with pytest.raises(CancelledError):
        feed_reader.fetch_and_parse_feed("https://example.invalid/f", is_cancelled=lambda: True)
    assert parsed == []


class _Stream:
    def __init__(self, parts: list[bytes]) -> None:
        self.parts = iter(parts)
        self.requests: list[int] = []
        self.closed = False

    def __enter__(self):
        return self

    def __exit__(self, *_exc: object) -> None:
        self.closed = True

    def read1(self, size: int) -> bytes:
        self.requests.append(size)
        return next(self.parts, b"")

    def read(self, _size: int) -> bytes:
        pytest.fail("read() can wait for a whole buffer on a slow response")


def test_fetch_stops_a_slow_response_and_reports_a_timeout(monkeypatch) -> None:
    from types import SimpleNamespace

    stream = _Stream([b"<rss>", b"</rss>"])
    monkeypatch.setattr(feed_reader.feed_auth, "urlopen_auth_safe", lambda *a, **k: stream)
    monkeypatch.setattr(
        feed_reader, "time", SimpleNamespace(monotonic=lambda: 600.0 * len(stream.requests))
    )
    with pytest.raises(feed_reader.FeedTimeoutError) as error:
        feed_reader.fetch_and_parse_feed("https://radio.example/feed")
    assert error.value.kind == "timeout"
    assert stream.closed and len(stream.requests) == 1


def test_fetch_uses_one_lookahead_byte_even_across_short_reads(monkeypatch) -> None:
    stream = _Stream([b"ab", b"cd", b"e", b"rest"])
    monkeypatch.setattr(feed_reader, "_MAX_BYTES", 4)
    monkeypatch.setattr(feed_reader.feed_auth, "urlopen_auth_safe", lambda *a, **k: stream)
    notes = feed_reader.FetchNotes()
    assert feed_reader._fetch_feed_bytes("https://radio.example/feed", notes=notes) == b"abcd"
    assert stream.requests == [5, 3, 1]
    assert stream.closed and notes.truncated


def test_retry_cannot_restart_the_elapsed_budget(monkeypatch) -> None:
    from types import SimpleNamespace

    attempts = []

    def interrupted(*_args, **_kwargs):
        attempts.append("opened")
        raise TimeoutError

    monkeypatch.setattr(feed_reader.feed_auth, "urlopen_auth_safe", interrupted)
    monkeypatch.setattr(
        feed_reader, "time", SimpleNamespace(monotonic=lambda: 600.0 * len(attempts))
    )
    monkeypatch.setattr("quill.core.net_retry.time.sleep", lambda _delay: None)
    with pytest.raises(feed_reader.FeedTimeoutError):
        feed_reader.fetch_and_parse_feed("https://radio.example/feed")
    assert attempts == ["opened"]


def test_real_http_reader_handles_short_input_without_a_socket(monkeypatch) -> None:
    import io
    from http.client import HTTPResponse
    from types import SimpleNamespace

    data = b"<rss/>"
    file = io.BytesIO(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\n\r\n" + data)
    response = HTTPResponse(SimpleNamespace(makefile=lambda *_args: file))
    response.begin()
    monkeypatch.setattr(feed_reader.feed_auth, "urlopen_auth_safe", lambda *a, **k: response)
    monkeypatch.setattr(feed_reader, "_MAX_BYTES", len(data))
    notes = feed_reader.FetchNotes()
    assert feed_reader._fetch_feed_bytes("https://radio.example/feed", notes=notes) == data
    assert not notes.truncated and response.isclosed()
