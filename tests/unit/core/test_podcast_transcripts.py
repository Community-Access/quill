"""Tests for podcast transcripts: parsing plain/VTT/SRT/Podcasting-2.0-JSON
transcript bodies and the Safe Mode gate (no real network)."""

from __future__ import annotations

import json

import pytest

from quill.core.podcasts import feed_auth
from quill.core.podcasts.transcripts import (
    TranscriptError,
    fetch_and_parse_transcript,
    parse_transcript,
    refuse_in_safe_mode,
)


def test_refuse_in_safe_mode_raises() -> None:
    with pytest.raises(TranscriptError):
        refuse_in_safe_mode(True)
    refuse_in_safe_mode(False)  # no raise


def test_parse_transcript_plain_text() -> None:
    text = parse_transcript(b"  Hello, this is the show.  ", "text/plain")
    assert text == "Hello, this is the show."


def test_parse_transcript_unrecognized_type_falls_back_to_plain_text() -> None:
    text = parse_transcript(b"Some readable content", "application/x-mystery")
    assert text == "Some readable content"


def test_parse_transcript_vtt_strips_header_timing_and_blanks() -> None:
    vtt = (
        "WEBVTT\n\n"
        "00:00:00.000 --> 00:00:02.000\n"
        "Hello there.\n\n"
        "00:00:02.000 --> 00:00:04.000\n"
        "Welcome to the show.\n"
    )
    text = parse_transcript(vtt.encode(), "text/vtt")
    assert text == "Hello there.\nWelcome to the show."


def test_parse_transcript_srt_strips_index_and_timing() -> None:
    srt = (
        "1\n"
        "00:00:00,000 --> 00:00:02,000\n"
        "Hello there.\n\n"
        "2\n"
        "00:00:02,000 --> 00:00:04,000\n"
        "Welcome to the show.\n"
    )
    text = parse_transcript(srt.encode(), "application/srt")
    assert text == "Hello there.\nWelcome to the show."


def test_parse_transcript_podcast_json_with_speakers() -> None:
    data = {
        "segments": [
            {"speaker": "Host", "body": "Welcome back."},
            {"speaker": "", "body": "No speaker on this one."},
            {"body": "Missing speaker key entirely."},
        ]
    }
    text = parse_transcript(json.dumps(data).encode(), "application/json")
    assert text == ("Host: Welcome back.\nNo speaker on this one.\nMissing speaker key entirely.")


def test_parse_transcript_podcast_json_ignores_blank_segments() -> None:
    data = {"segments": [{"speaker": "Host", "body": "   "}, {"speaker": "Host", "body": "Real."}]}
    text = parse_transcript(json.dumps(data).encode(), "application/json")
    assert text == "Host: Real."


def test_parse_transcript_malformed_json_raises() -> None:
    with pytest.raises(TranscriptError):
        parse_transcript(b"not json", "application/json")


def test_parse_transcript_json_without_segments_returns_empty() -> None:
    assert parse_transcript(b'{"other": true}', "application/json") == ""


def test_fetch_and_parse_transcript_blank_url_returns_empty() -> None:
    assert fetch_and_parse_transcript("", "text/plain") == ""


def test_fetch_and_parse_transcript_refuses_in_safe_mode() -> None:
    with pytest.raises(TranscriptError):
        fetch_and_parse_transcript("https://example.com/t.vtt", "text/vtt", safe_mode=True)


class TestTranscriptCache:
    def test_save_load_round_trip(self, tmp_path, monkeypatch) -> None:
        from quill.core.podcasts import transcripts as t

        monkeypatch.setattr(t, "_cache_dir", lambda: tmp_path / "cache")
        t.save_cached_transcript("show-1", "guid-1", "Hello transcript world.")
        assert t.load_cached_transcript("show-1", "guid-1") == "Hello transcript world."
        assert t.load_cached_transcript("show-1", "other") == ""

    def test_iter_cached_transcripts(self, tmp_path, monkeypatch) -> None:
        from quill.core.podcasts import transcripts as t

        monkeypatch.setattr(t, "_cache_dir", lambda: tmp_path / "cache")
        t.save_cached_transcript("s1", "g1", "alpha")
        t.save_cached_transcript("s2", "g2", "beta")
        entries = sorted(t.iter_cached_transcripts())
        assert ("s1", "g1", "alpha") in entries
        assert ("s2", "g2", "beta") in entries

    def test_empty_text_is_not_cached(self, tmp_path, monkeypatch) -> None:
        from quill.core.podcasts import transcripts as t

        monkeypatch.setattr(t, "_cache_dir", lambda: tmp_path / "cache")
        t.save_cached_transcript("s1", "g1", "   ")
        assert t.iter_cached_transcripts() == []


def test_fetch_transcript_bytes_sends_auth_header(monkeypatch) -> None:
    import socket

    from quill.core.podcasts import transcripts

    # The test intercepts the request. Keep the earlier host lookup local too.
    def lookup(host, _port, **_options):
        assert host == "h.example.com"
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 0))]

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    captured: dict[str, str] = {}

    class _Resp:
        def read(self, _n: int = -1) -> bytes:
            return b"WEBVTT"

        def __enter__(self) -> _Resp:
            return self

        def __exit__(self, *_a: object) -> None:
            return None

    def _fake_urlopen(request: object, **_k: object) -> _Resp:
        captured["auth"] = dict(request.headers).get("Authorization", "MISSING")
        return _Resp()

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", _fake_urlopen)
    transcripts._fetch_transcript_bytes("https://h.example.com/t.vtt", auth_header="Basic xyz")
    assert captured["auth"] == "Basic xyz"
    transcripts._fetch_transcript_bytes("https://h.example.com/t.vtt")
    assert captured["auth"] == "MISSING"
