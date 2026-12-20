"""YouTube Live and Shorts: a failed fetch is not an empty folder (#4714 row 7).

Driven through ``browse_sources.browse`` -- the Browse Stations entry point --
with a fake yt-dlp fetch; nothing touches the network.
"""

from __future__ import annotations

import pytest

from quill.core.radio import browse_sources
from quill.core.radio import browse_youtube_more as more
from quill.core.radio.browse_failure import LAST_FAILURE, _thread_key
from quill.core.radio.browse_nodes import make_id
from quill.core.radio.youtube_requests import YouTubeRequestError

CHANNEL = "https://www.youtube.com/@Rick"


def _failing(message: str):
    def fetch(_target, _options):
        raise RuntimeError(message)

    return fetch


@pytest.mark.parametrize("kind", ["ytstreams", "ytshorts"])
def test_a_generic_failure_is_reported_not_shown_as_an_empty_folder(monkeypatch, kind) -> None:
    monkeypatch.setattr(more, "FETCH", _failing("HTTP Error 429: Too Many Requests"))
    rows = browse_sources.browse(make_id(kind, CHANNEL, "1"))
    assert rows == []
    failure = LAST_FAILURE.get(_thread_key())
    assert isinstance(failure, YouTubeRequestError)
    assert "did not answer" in str(failure)


@pytest.mark.parametrize(
    ("kind", "message"),
    [
        ("ytstreams", "[youtube:tab] UCx: This channel does not have a streams tab"),
        ("ytshorts", "[youtube:tab] UCx: This channel does not have a shorts tab"),
        ("ytstreams", "This channel does not have a streams tab -- unavailable"),
    ],
)
def test_a_channel_without_the_tab_is_still_an_empty_folder(monkeypatch, kind, message) -> None:
    monkeypatch.setattr(more, "FETCH", _failing(message))
    assert browse_sources.browse(make_id(kind, CHANNEL, "1")) == []
    assert LAST_FAILURE.get(_thread_key()) is None


def test_tab_is_missing_reads_the_cause_not_the_generic_sentence() -> None:
    generic = YouTubeRequestError("YouTube did not answer the way Quill Radio expected.")
    assert not more.tab_is_missing(generic)
    try:
        try:
            raise RuntimeError("This channel does not have a shorts tab")
        except RuntimeError as cause:
            raise YouTubeRequestError("YouTube did not answer.") from cause
    except YouTubeRequestError as chained:
        assert more.tab_is_missing(chained)
