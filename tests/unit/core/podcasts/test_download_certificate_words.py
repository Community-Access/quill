"""An episode whose server's certificate has expired says so, in Cast's words.

The 2026-12-14 field check found Seminars@Hadley's NASA episode on an expired
certificate. Cast said "The download connection dropped:" and then Windows'
own text as a Python tuple. It is a certificate, not a dropped line, and the
sentence is the one Cast already says for a feed. No network.
"""

from __future__ import annotations

import ssl
import threading
import urllib.error
from pathlib import Path

import pytest

from quill.core.podcasts import download_queue, feed_auth, feed_problems

_EXPIRED = (
    "A required certificate is not within its validity period when verifying "
    "against the current system clock or the timestamp in the signed file."
)


def _fetch(tmp_path: Path) -> None:
    download_queue._fetch_chunked(
        "https://hwcdn.example/episode.mp3",
        tmp_path / "episode.mp3",
        pause_event=threading.Event(),
        cancel_event=threading.Event(),
        on_progress=lambda _done, _total: None,
    )


def _fail_with(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    def opener(*_a: object, **_k: object) -> None:
        raise error

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", opener)


def test_an_expired_certificate_is_said_as_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _fail_with(monkeypatch, urllib.error.URLError(ssl.SSLCertVerificationError(_EXPIRED)))
    with pytest.raises(download_queue.DownloadError) as caught:
        _fetch(tmp_path)
    said = str(caught.value)
    assert feed_problems.sentence_for(feed_problems.CERTIFICATE) in said
    assert "connection dropped" not in said
    assert "validity period" not in said  # never Windows' own words


def test_a_reset_line_is_still_a_dropped_connection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _fail_with(monkeypatch, ConnectionResetError(10054, "reset"))
    with pytest.raises(download_queue.DownloadError) as caught:
        _fetch(tmp_path)
    assert "The download connection dropped" in str(caught.value)
