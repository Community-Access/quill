"""Podcast directory failures and deeply nested OPML (#4697 rows 29 and 70)."""

from __future__ import annotations

import logging
from typing import Any

import pytest

from quill.core.podcasts import directory_search, podcast_index
from quill.core.podcasts.itunes_search import ITunesSearchError
from quill.core.podcasts.opml import (
    MAX_OUTLINE_DEPTH,
    OpmlError,
    parse_opml,
    parse_opml_folders,
)

RAW = "Could not reach the podcast directory: <urlopen error [Errno 11001] getaddrinfo failed>"


# --- Row 29: speak a plain failure, log the raw one ---------------------------------


def test_a_failed_directory_is_said_plainly_and_logged_raw(
    monkeypatch: Any, caplog: pytest.LogCaptureFixture
) -> None:
    def _boom(*_a: object, **_k: object) -> list[object]:
        raise ITunesSearchError(RAW)

    monkeypatch.setattr("quill.core.podcasts.itunes_search.search_podcasts", _boom)
    with caplog.at_level(logging.WARNING, logger="quill.core.podcasts.directory_search"):
        found = directory_search.search("news", source="itunes")
    said = found.summary()
    assert said == "iTunes did not answer. Try again in a moment."
    assert "Errno" not in said and "getaddrinfo" not in said
    assert "getaddrinfo" in caplog.text


def test_the_no_key_sentence_is_still_passed_on(monkeypatch: Any) -> None:
    def _no_key(*_a: object, **_k: object) -> list[object]:
        raise podcast_index.PodcastIndexError(f"{podcast_index.NO_KEY_SENTENCE} Or search iTunes.")

    monkeypatch.setattr("quill.core.podcasts.podcast_index.search_podcasts", _no_key)
    found = directory_search.search("news", source="podcast_index")
    assert found.summary().startswith(podcast_index.NO_KEY_SENTENCE)


# --- Row 70: nesting depth is the reader's own error ---------------------------------


def _nested(depth: int) -> str:
    return (
        '<opml version="2.0"><body>'
        + '<outline text="f">' * depth
        + '<outline text="Show" xmlUrl="https://a.example/feed"/>'
        + "</outline>" * depth
        + "</body></opml>"
    )


def test_a_3000_deep_outline_is_an_opml_error_not_a_recursion_error() -> None:
    with pytest.raises(OpmlError, match="nested more than"):
        parse_opml(_nested(3000))
    assert parse_opml_folders(_nested(3000)) == []


def test_ordinary_nesting_still_reads() -> None:
    depth = MAX_OUTLINE_DEPTH - 5
    shows = parse_opml(_nested(depth))
    assert len(shows) == 1 and len(shows[0].folder_path) == depth
    assert len(parse_opml_folders(_nested(depth))) == depth
