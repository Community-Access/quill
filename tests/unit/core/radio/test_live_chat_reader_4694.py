"""#4694 rows 36 and 37: the YouTube live chat reader closes every attempt's
connection, gives up on an address that is not a video, de-duplicates what a
reconnect sends again, and does not reconnect forever after short connections.
"""

from __future__ import annotations

from quill.core.radio import youtube_live_chat_reader as reader_mod


def _raw(message_id: str, text: str = "hi") -> dict:
    return {
        "message_id": message_id,
        "message": text,
        "message_type": "text_message",
        "author": {"name": "Sam", "id": "UCSam", "badges": []},
    }


def _dropping(messages: list[dict]):
    """A stream that yields *messages* and then drops the connection."""
    yield from messages
    raise ConnectionError("connection reset")


# --- row 36 ------------------------------------------------------------------------


def test_a_failed_attempt_closes_its_connection_before_the_next() -> None:
    closed: list[int] = []
    attempts: list[int] = []

    def opener(_url):
        number = len(attempts)
        attempts.append(number)
        return _dropping([]), lambda: closed.append(number)

    reader = reader_mod.ChatReader("u", opener=opener, retry_waits=(0.0, 0.0))
    reader.run()
    assert attempts == [0, 1, 2]
    assert closed == [0, 1, 2], "an attempt's connection was overwritten and left open"
    assert not reader.connected


def test_an_address_that_is_not_a_video_is_not_retried() -> None:
    class URLNotProvided(Exception):
        pass

    calls: list[str] = []
    errors: list[str] = []

    def opener(url):
        calls.append(url)
        raise URLNotProvided("no")

    reader = reader_mod.ChatReader(
        "u", opener=opener, on_error=errors.append, retry_waits=(0.0, 0.0)
    )
    reader.run()
    assert calls == ["u"]
    assert reader.failed
    assert errors == [reader_mod.speakable(URLNotProvided())]


# --- row 37 ------------------------------------------------------------------------


def test_messages_a_reconnect_sends_again_are_queued_once() -> None:
    streams = [
        _dropping([_raw("m1"), _raw("m2")]),
        iter([_raw("m2"), _raw("m3")]),  # the reconnect replays m2
    ]

    def opener(_url):
        return streams.pop(0), lambda: None

    reader = reader_mod.ChatReader("u", opener=opener, retry_waits=(0.0,))
    reader.run()
    assert [m.message_id for m in reader.drain()] == ["m1", "m2", "m3"]


def test_short_lived_connections_that_deliver_messages_still_run_out_of_retries(
    monkeypatch,
) -> None:
    """A message used to reset the retry count, so a chat that delivered one
    line and dropped reconnected forever."""
    monkeypatch.setattr(reader_mod, "_monotonic", lambda: 0.0)  # every connection is short
    calls: list[int] = []
    errors: list[str] = []

    def opener(_url):
        calls.append(1)
        if len(calls) > 10:
            raise AssertionError("reconnected without limit")
        return _dropping([_raw(f"m{len(calls)}")]), lambda: None

    reader = reader_mod.ChatReader(
        "u", opener=opener, on_error=errors.append, retry_waits=(0.0, 0.0)
    )
    reader.run()
    assert len(calls) == 3  # first try + two retries
    assert reader.failed and len(errors) == 1


def test_a_long_healthy_connection_earns_a_fresh_set_of_retries(monkeypatch) -> None:
    clock = [0.0]
    monkeypatch.setattr(reader_mod, "_monotonic", lambda: clock[0])
    calls: list[int] = []

    def long_then_drop():
        yield _raw(f"m{len(calls)}")
        clock[0] += reader_mod.HEALTHY_CONNECTION_SECONDS
        raise ConnectionError("reset")

    def opener(_url):
        calls.append(1)
        if len(calls) > 4:
            raise ConnectionError("down for good")
        return long_then_drop(), lambda: None

    reader = reader_mod.ChatReader("u", opener=opener, retry_waits=(0.0,))
    reader.run()
    # Four healthy connections each reset the count, so each earns its one
    # retry; the fifth attempt fails at once with that retry already spent.
    assert len(calls) == 5
    assert reader.failed
