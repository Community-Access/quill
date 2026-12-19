"""#4694 row 5: the iTunes, Podcast Index, Mastodon and Scribe JSON reads are capped.

Each client used to call ``resp.read()`` with no ceiling, so a server that kept
sending was held whole in memory, and a body cut short against its
Content-Length was parsed as if it were the whole answer. Each now reads through
:func:`quill.core.download.read_bounded` and says so in its own error type.
"""

from __future__ import annotations

import io
from typing import Any

import pytest

from quill.core.mastodon import client as mastodon_client
from quill.core.podcasts import itunes_search, podcast_index
from quill.core.scribe.client import ScribeClient
from quill.core.scribe.errors import ScribeError, ScribeOfflineError


class _Body:
    """A urlopen result: ``read(n)`` honoured, Content-Length optional."""

    def __init__(self, payload: bytes, *, length: int | None = None) -> None:
        self._stream = io.BytesIO(payload)
        self.headers = {} if length is None else {"Content-Length": str(length)}
        self.status = 200

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)

    def close(self) -> None:
        return None

    def __enter__(self) -> _Body:
        return self

    def __exit__(self, *args: object) -> None:
        return None


def _serve(monkeypatch: pytest.MonkeyPatch, module: Any, body: _Body) -> None:
    monkeypatch.setattr(module.urllib.request, "urlopen", lambda *a, **k: body)


def test_itunes_refuses_a_reply_past_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(itunes_search, "_MAX_REPLY_BYTES", 16)
    _serve(monkeypatch, itunes_search, _Body(b'{"results": []}' + b" " * 64))
    with pytest.raises(itunes_search.ITunesSearchError, match="too large"):
        itunes_search._http_json("https://itunes.apple.com/search?term=x")


def test_itunes_reports_a_short_body_as_incomplete(monkeypatch: pytest.MonkeyPatch) -> None:
    _serve(monkeypatch, itunes_search, _Body(b'{"results": []}', length=500))
    with pytest.raises(itunes_search.ITunesSearchError, match="incomplete"):
        itunes_search._http_json("https://itunes.apple.com/search?term=x")


def test_podcast_index_refuses_a_reply_past_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(podcast_index, "_MAX_REPLY_BYTES", 16)
    _serve(monkeypatch, podcast_index, _Body(b'{"feeds": []}' + b" " * 64))
    with pytest.raises(podcast_index.PodcastIndexError, match="too large"):
        podcast_index._http_json("https://api.podcastindex.org/api/1.0/x", {})


def test_podcast_index_reports_a_short_body_as_incomplete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _serve(monkeypatch, podcast_index, _Body(b'{"feeds": []}', length=500))
    with pytest.raises(podcast_index.PodcastIndexError, match="incomplete"):
        podcast_index._http_json("https://api.podcastindex.org/api/1.0/x", {})


def test_mastodon_refuses_a_reply_past_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mastodon_client, "_MAX_REPLY_BYTES", 16)
    _serve(monkeypatch, mastodon_client, _Body(b"[]" + b" " * 64))
    with pytest.raises(mastodon_client.MastodonError, match="too large"):
        mastodon_client.http_json_list("GET", "https://mastodon.test/api/v1/lists")


def test_mastodon_error_body_is_read_only_as_far_as_the_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import urllib.error

    asked: list[int] = []

    class _Endless(io.RawIOBase):
        def read(self, size: int = -1) -> bytes:
            asked.append(size)
            return b"x" * (size if size >= 0 else 10)

        def readable(self) -> bool:
            return True

    error = urllib.error.HTTPError("https://mastodon.test", 500, "boom", {}, _Endless())  # type: ignore[arg-type]
    assert mastodon_client._describe_http_error(error) == "Server error 500"
    assert asked and all(0 <= n <= mastodon_client._MAX_ERROR_BODY_BYTES for n in asked)


class _Tokens:
    def access_token(self) -> str:
        return "t"

    def force_refresh(self) -> str:
        return "t"


def _scribe(body: _Body) -> ScribeClient:
    return ScribeClient(_Tokens(), base_url="https://scribe.test", transport=lambda _r, _t: body)


def test_scribe_json_refuses_a_reply_past_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.scribe import forms

    monkeypatch.setattr(forms, "MAX_REPLY_BYTES", 16)
    with pytest.raises(ScribeError) as caught:
        _scribe(_Body(b"{}" + b" " * 64)).account()
    assert caught.value.reason == "reply_too_large"


def test_scribe_json_short_body_is_a_drop_not_an_answer() -> None:
    with pytest.raises(ScribeOfflineError):
        _scribe(_Body(b"{}", length=500)).account()


def test_scribe_voice_sample_is_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.scribe import forms

    monkeypatch.setattr(forms, "MAX_REPLY_BYTES", 16)
    with pytest.raises(ScribeError):
        _scribe(_Body(b"ID3" + b"\0" * 64)).voice_sample("en-US-Aria")
