"""Stream settings stay literal and well-typed (#4697 row 15)."""

from __future__ import annotations

import math

import pytest

from quill.core.streaming import (
    StreamingError,
    StreamSettings,
    StreamSource,
    settings_from_dict,
    settings_to_dict,
    shoutcast_handshake,
    validate,
)


def test_a_line_break_in_the_show_details_cannot_add_a_shoutcast_header() -> None:
    settings = StreamSettings(
        kind="shoutcast",
        host="radio.example.org",
        title="My show\r\nicy-pub:1",
        genre="Talk\nX-Injected: yes",
        website="https://example.org/\r\n\r\nbody",
    )
    with pytest.raises(StreamingError, match="web address"):
        validate(settings)
    _login, headers = shoutcast_handshake(settings, "pw")
    lines = headers.decode("utf-8").split("\r\n")
    assert lines[:3] == [
        "icy-name:My show icy-pub:1",
        "icy-genre:Talk X-Injected: yes",
        # A website with a break in it is refused by validate() (#4715 E1-8); a caller
        # that skipped that check still sends it empty, never spliced into the header.
        "icy-url:",
    ]
    assert sum(line.startswith("icy-pub:") for line in lines) == 1
    assert headers.endswith(b"\r\n\r\n") and headers.count(b"\r\n\r\n") == 1


def test_wrong_typed_saved_scalars_read_as_their_defaults() -> None:
    default = StreamSettings()
    loaded = settings_from_dict({
        "host": "radio.example.org",
        "port": "8000",
        "public": "yes",
        "channels": True,
        "bitrate": 1e999,
        "format": "wma",
        "kind": "rtmp",
        "archive_format": 3,
        "title": ["not", "text"],
    })
    assert loaded.host == "radio.example.org"
    assert loaded.port == default.port and loaded.public is default.public
    assert loaded.channels == default.channels and loaded.bitrate == default.bitrate
    assert loaded.format == default.format and loaded.kind == default.kind
    assert loaded.archive_format == default.archive_format and loaded.title == default.title
    assert loaded.effective.format == "mp3"  # "wma" used to fail here, in FORMATS[...]


def test_unreadable_source_rows_are_skipped_and_the_rest_kept() -> None:
    loaded = settings_from_dict({
        "sources": [
            {"source_id": "mic", "label": "Microphone", "on": True, "level_db": math.nan},
            {"label": "no id"},
            "junk",
            {"source_id": 5, "label": "wrong type"},
        ],
        "destinations": "not a list",
    })
    assert loaded.sources == (StreamSource("mic", "Microphone", on=True),)
    assert loaded.destinations == ()


def test_good_settings_still_round_trip() -> None:
    settings = StreamSettings(
        host="radio.example.org",
        title="Show",
        sources=(StreamSource("mic", "Microphone", on=True, level_db=-3.0),),
    )
    assert settings_from_dict(settings_to_dict(settings)) == settings
