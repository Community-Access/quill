"""YouTube sign-in listener: stray requests do not end the wait (#4711 B10).

Loopback only: the "browser" is a function that connects to the listener this
test just started. No Google account, no credential, no outside network.
"""

from __future__ import annotations

import socket
import threading
import urllib.error
import urllib.request

import pytest

from quill.core.radio import youtube_oauth
from quill.core.radio.youtube_oauth import YouTubeOAuthError


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _get(url: str) -> int:
    try:
        with urllib.request.urlopen(url, timeout=5) as reply:  # noqa: S310 - loopback
            return int(reply.status)
    except urllib.error.HTTPError as error:
        return int(error.code)


def _in_background(fn):
    """A real browser opens a tab and returns; it does not block the listener."""

    def start() -> None:
        threading.Thread(target=fn, daemon=True).start()

    return start


def test_a_favicon_request_does_not_end_the_wait() -> None:
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    seen: list[int] = []
    browser_done = threading.Event()

    def browser() -> None:
        seen.append(_get(f"{base}/favicon.ico"))
        seen.append(_get(f"{base}/callback"))  # a reload with no code
        seen.append(_get(f"{base}/callback?code=abc&state=s1"))
        browser_done.set()

    code = youtube_oauth._wait_for_redirect(
        "s1", f"{base}/callback", timeout=10, on_ready=_in_background(browser)
    )

    assert code == "abc"
    # The wait returns as soon as the server has the code; the "browser" thread
    # appends that last status only after its reply arrives, so wait for it
    # rather than race it (this failed on a loaded CI runner).
    assert browser_done.wait(10)
    assert seen == [404, 404, 200]


def test_only_stray_requests_end_in_a_plain_timeout() -> None:
    port = _free_port()
    base = f"http://127.0.0.1:{port}"

    with pytest.raises(YouTubeOAuthError, match="Timed out"):
        youtube_oauth._wait_for_redirect(
            "s1",
            f"{base}/callback",
            timeout=1.0,
            on_ready=_in_background(lambda: _get(f"{base}/favicon.ico")),
        )


def test_a_refusal_and_a_state_mismatch_are_still_reported() -> None:
    port = _free_port()
    base = f"http://127.0.0.1:{port}"
    with pytest.raises(YouTubeOAuthError, match="refused"):
        youtube_oauth._wait_for_redirect(
            "s1",
            f"{base}/callback",
            timeout=5,
            on_ready=_in_background(lambda: _get(f"{base}/callback?error=access_denied&state=s1")),
        )
    with pytest.raises(YouTubeOAuthError, match="state did not match"):
        youtube_oauth._wait_for_redirect(
            "s1",
            f"{base}/callback",
            timeout=5,
            on_ready=_in_background(lambda: _get(f"{base}/callback?code=abc&state=other")),
        )


def test_a_port_that_is_taken_is_a_plain_sign_in_error() -> None:
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen(1)
        port = holder.getsockname()[1]
        started: list[bool] = []
        with pytest.raises(YouTubeOAuthError, match=f"port {port}"):
            youtube_oauth._wait_for_redirect(
                "s1",
                f"http://127.0.0.1:{port}/callback",
                timeout=1,
                on_ready=lambda: started.append(True),
            )
    assert started == []  # the browser is never opened for a listener that is not there


def test_sign_in_reports_a_taken_port_without_opening_the_browser(monkeypatch) -> None:
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen(1)
        port = holder.getsockname()[1]
        monkeypatch.setattr(
            youtube_oauth, "DEFAULT_REDIRECT_URI", f"http://127.0.0.1:{port}/callback"
        )
        monkeypatch.setattr(youtube_oauth, "bundled_client", lambda: ("id", "secret"))
        opened: list[str] = []
        with pytest.raises(YouTubeOAuthError, match="could not listen"):
            youtube_oauth.sign_in(browser_opener=opened.append, callback_timeout=1)
    assert opened == []
