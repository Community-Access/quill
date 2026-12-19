"""#4694 rows 6, 33 and 34: Radio clients bound their reads and catch every
transport failure.

Each client used to read a reply whole (``resp.read()``) and to catch only
``URLError``/``OSError``, so a server that kept sending held the whole body in
memory and a dropped connection (``http.client.RemoteDisconnected``,
``IncompleteRead``) escaped as a traceback. No network: ``urlopen`` is replaced.
"""

from __future__ import annotations

import http.client
import io
import urllib.error
import urllib.request
from datetime import UTC, datetime
from email.message import Message

import pytest

from quill.core.download import DownloadTooLarge


class _Response(io.BytesIO):
    def __init__(self, body: bytes, status: int = 200) -> None:
        super().__init__(body)
        self.status = status
        self.headers = Message()

    def __enter__(self) -> _Response:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def _serve(monkeypatch: pytest.MonkeyPatch, body: bytes) -> list[int]:
    """urlopen answers *body*; returns the sizes each read asked for."""
    asked: list[int] = []

    class Tracking(_Response):
        def read(self, size: int | None = -1) -> bytes:  # type: ignore[override]
            asked.append(-1 if size is None else size)
            return super().read(size)

    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Tracking(body))
    return asked


def _drop(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    def urlopen(*_a: object, **_k: object) -> object:
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)


DROPS = [
    http.client.RemoteDisconnected("Remote end closed connection without response"),
    http.client.IncompleteRead(b"partial"),
]


# --- iptv (row 6) -----------------------------------------------------------


@pytest.mark.parametrize("error", DROPS)
def test_iptv_dropped_connection_is_its_own_error(monkeypatch, error) -> None:
    from quill.core.radio import iptv

    _drop(monkeypatch, error)
    with pytest.raises(iptv.IptvError):
        iptv._fetch("channels.json", 1024)


# --- WeatherIndex (rows 6 and 34) --------------------------------------------


@pytest.mark.parametrize("error", DROPS)
def test_wxindex_dropped_connection_is_its_own_error(monkeypatch, error) -> None:
    from quill.core.radio import wxindex_http

    _drop(monkeypatch, error)
    with pytest.raises(wxindex_http.WxIndexError):
        wxindex_http._default_fetch("https://api.wxindex.org/x")


def test_wxindex_read_is_bounded(monkeypatch) -> None:
    from quill.core.radio import wxindex_http

    monkeypatch.setattr(wxindex_http, "_MAX_RESPONSE_BYTES", 10)
    asked = _serve(monkeypatch, b"[" + b"1," * 50 + b"1]")
    with pytest.raises(wxindex_http.WxIndexError):
        wxindex_http._default_fetch("https://api.wxindex.org/x")
    assert asked and all(0 <= size <= 11 for size in asked)


# --- SponsorBlock (rows 6 and 34) -------------------------------------------


@pytest.mark.parametrize("error", DROPS)
def test_sponsorblock_dropped_connection_is_its_own_error(monkeypatch, error) -> None:
    from quill.core.radio import youtube_sponsorblock as sb

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    _drop(monkeypatch, error)
    with pytest.raises(sb.SponsorBlockError):
        sb.fetch_segments("abc", ("sponsor",))


def test_sponsorblock_read_is_bounded(monkeypatch) -> None:
    from quill.core.radio import youtube_sponsorblock as sb

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    monkeypatch.setattr(sb, "_MAX_RESPONSE_BYTES", 8)
    asked = _serve(monkeypatch, b"[]" + b" " * 100)
    with pytest.raises(sb.SponsorBlockError):
        sb.fetch_segments("abc", ("sponsor",))
    assert asked and all(0 <= size <= 9 for size in asked)


# --- YouTube sign-in (rows 6 and 34) ----------------------------------------


@pytest.mark.parametrize("error", DROPS)
def test_youtube_token_dropped_connection_is_unreachable(monkeypatch, error) -> None:
    from quill.core.radio import youtube_oauth as yo

    _drop(monkeypatch, error)
    with pytest.raises(yo.YouTubeUnreachableError):
        yo._token_request({"grant_type": "refresh_token"})


@pytest.mark.parametrize("error", DROPS)
def test_youtube_revoke_dropped_connection_is_false_not_a_raise(monkeypatch, error) -> None:
    from quill.core.radio import youtube_oauth as yo

    _drop(monkeypatch, error)
    assert yo.revoke("tok") is False


class _BrokenBody(io.RawIOBase):
    def readable(self) -> bool:
        return True

    def readinto(self, _buffer) -> int:  # type: ignore[override]
        raise http.client.IncompleteRead(b"")


def test_youtube_error_body_that_fails_to_read_still_reports_the_status(monkeypatch) -> None:
    from quill.core.radio import youtube_oauth as yo

    error = urllib.error.HTTPError(
        yo.TOKEN_URL, 400, "Bad Request", Message(), io.BufferedReader(_BrokenBody())
    )
    _drop(monkeypatch, error)
    with pytest.raises(yo.YouTubeOAuthError) as caught:
        yo._token_request({"grant_type": "refresh_token"})
    assert not isinstance(caught.value, yo.YouTubeUnreachableError)


def test_youtube_token_read_is_bounded(monkeypatch) -> None:
    from quill.core.radio import youtube_oauth as yo

    monkeypatch.setattr(yo, "_MAX_RESPONSE_BYTES", 16)
    asked = _serve(monkeypatch, b'{"access_token": "' + b"x" * 200 + b'"}')
    with pytest.raises(yo.YouTubeUnreachableError):
        yo._token_request({"grant_type": "refresh_token"})
    assert asked and all(0 <= size <= 17 for size in asked)


# --- ACB Media calendar (rows 33 and 34) ------------------------------------


def test_acb_calendar_read_is_bounded(monkeypatch) -> None:
    from quill.core.radio import acb_calendar

    monkeypatch.setattr(acb_calendar, "_MAX_ICS_BYTES", 32)
    asked = _serve(monkeypatch, b"BEGIN:VCALENDAR\r\n" + b"X" * 500)
    with pytest.raises(DownloadTooLarge):
        acb_calendar._fetch_ics(datetime(2026, 12, 1, tzinfo=UTC))
    assert asked and all(0 <= size <= 33 for size in asked)
