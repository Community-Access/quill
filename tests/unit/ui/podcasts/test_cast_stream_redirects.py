"""A public episode whose redirect chain is too long for the player still plays.

FFmpeg (and libmpv, which streams through it) follows at most 8 redirects;
the December 2026 field check found a 10-hop podtrac chain that failed in
both and played from its final address. No network here: the connection and
the task manager are faked.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.podcasts import feed_auth, stream_address
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import stream_redirects

LONG = "https://www.podtrac.com/pts/redirect.mp3/pdst.fm/e/chain/episode.mp3"
FINAL = "https://dcs-cached.megaphone.fm/episode.mp3?key=signed"


class _Now:
    def __init__(self) -> None:
        self.names: list[str] = []

    def submit(self, name: str, func: Any, *, on_success: Any, on_failure: Any) -> None:
        self.names.append(name)
        try:
            result = func(cancellation_token=None)
        except Exception as error:  # noqa: BLE001
            on_failure("op", error)
        else:
            on_success("op", result)


class _Controller:
    def __init__(self, source: str, show_id: str = "s1") -> None:
        self._state = SimpleNamespace(show_id=show_id)
        self._enhanced_source = source
        self._resume_ms = 42_000
        self._pending_play_after_load = False
        self.loads: list[tuple[str, int]] = []
        self.errors: list[str] = []

    def _start_load(self, source: str, *, start_ms: int) -> None:
        self.loads.append((source, start_ms))

    def _on_error(self, message: str) -> None:
        if not stream_redirects.retry_resolved(self, message, resolve=lambda url: url):
            self.errors.append(message)


def _host(**show: Any) -> SimpleNamespace:
    library = PodcastLibrary(shows=[PodcastShow(id="s1", title="Strange Encounters", **show)])
    return SimpleNamespace(_podcast_library=library, _task_manager=_Now())


def test_a_long_chain_is_followed_once_and_plays_from_where_it_ends() -> None:
    controller = _Controller(LONG)
    stream_redirects.attach(controller, _host(feed_url="https://feeds.example/s1"))
    asked: list[str] = []

    started = stream_redirects.retry_resolved(
        controller,
        "That episode could not be opened.",
        resolve=lambda url: asked.append(url) or FINAL,
    )

    assert started
    assert asked == [LONG]
    assert controller.loads == [(FINAL, 42_000)]  # the same place in the episode
    assert controller._enhanced_source == FINAL
    assert controller._pending_play_after_load
    # The final address failing too is reported, not followed again.
    assert not stream_redirects.retry_resolved(controller, "x", resolve=lambda url: FINAL)


def test_nothing_further_to_follow_reports_the_error_as_before() -> None:
    controller = _Controller(LONG)
    stream_redirects.attach(controller, _host(feed_url="https://feeds.example/s1"))
    assert stream_redirects.retry_resolved(controller, "Could not open.", resolve=lambda url: "")
    assert controller.loads == []
    assert controller.errors == ["Could not open."]


def test_a_private_show_is_never_resolved() -> None:
    controller = _Controller(LONG)
    stream_redirects.attach(
        controller, _host(feed_url="https://feeds.example/s1", feed_username="member")
    )
    asked: list[str] = []
    assert not stream_redirects.retry_resolved(controller, "x", resolve=asked.append)
    assert asked == []


def test_an_address_with_a_sign_in_never_leaves() -> None:
    controller = _Controller("https://member:secret@feeds.example/ep.mp3")
    stream_redirects.attach(controller, _host(feed_url="https://feeds.example/s1"))
    asked: list[str] = []
    assert not stream_redirects.retry_resolved(controller, "x", resolve=asked.append)
    assert asked == []


def test_a_listener_who_moved_on_is_not_interrupted() -> None:
    controller = _Controller(LONG)
    host = _host(feed_url="https://feeds.example/s1")
    stream_redirects.attach(controller, host)

    def resolve(url: str) -> str:
        controller._enhanced_source = "https://other.example/next.mp3"  # played something else
        return FINAL

    assert stream_redirects.retry_resolved(controller, "x", resolve=resolve)
    assert controller.loads == []
    assert controller.errors == []


def test_without_a_host_the_player_reports_as_before() -> None:
    assert not stream_redirects.retry_resolved(_Controller(LONG), "x", resolve=lambda url: FINAL)


def test_the_player_asks_after_the_cache_recovery(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui.podcasts.player_controller import PodcastPlayerController

    controller = PodcastPlayerController.__new__(PodcastPlayerController)
    controller._local_fallback = None
    controller._enhanced_source = LONG
    controller._state = SimpleNamespace(show_id="s1")
    asked: list[str] = []
    monkeypatch.setattr(
        stream_redirects, "retry_resolved", lambda ctrl, message: asked.append(message) or True
    )
    controller._on_error("That episode could not be opened.")
    assert asked == ["That episode could not be opened."]


class _Response:
    def __init__(self, final: str) -> None:
        self.final = final

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def read(self, _n: int) -> bytes:
        return b"ID3"

    def geturl(self) -> str:
        return self.final


def test_final_address_uses_the_episode_connection_without_a_sign_in(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[Any] = []

    def opener(request: Any, *, timeout: float, enclosure: bool = False) -> _Response:
        seen.append((request, enclosure))
        return _Response(FINAL)

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", opener)
    assert stream_address.final_address(LONG) == FINAL
    request, enclosure = seen[0]
    assert enclosure  # the checked episode connection, with its 15-hop limit
    assert request.get_header("Authorization") is None
    assert request.get_header("Range") == "bytes=0-1023"


@pytest.mark.parametrize(
    "url", ["", "ftp://files.example/ep.mp3", "https://user:pw@feeds.example/ep.mp3"]
)
def test_final_address_refuses_before_the_network(
    monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    monkeypatch.setattr(
        feed_auth, "urlopen_auth_safe", lambda *a, **k: pytest.fail("touched the network")
    )
    assert stream_address.final_address(url) == ""


def test_final_address_that_cannot_be_followed_is_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    def opener(*_a: Any, **_k: Any) -> _Response:
        raise OSError("reset")

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", opener)
    assert stream_address.final_address(LONG) == ""
