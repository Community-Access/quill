r"""Playlist sniffing and SHOUTcast status reading stay linear (#4713 R27).

Each body is large enough that the old patterns (``^\s*`` across newlines,
``(.+?)\s*$``, ``.*?`` between two tags) took many seconds; the ceiling is far
above what the linear patterns need, so it does not flake on a slow machine.
"""

from __future__ import annotations

import time

import pytest

from quill.core.radio import playlist_formats as pf
from quill.core.radio.my_servers import parse_shoutcast
from quill.core.radio.playlist_import import parse_playlist_file
from quill.core.radio.station_status import parse_shoutcast_v1_status

_CEILING_SECONDS = 2.0
_ROOT = "http://h.example:8000"


def _timed(fn, *args):
    started = time.perf_counter()
    result = fn(*args)
    assert time.perf_counter() - started < _CEILING_SECONDS
    return result


@pytest.mark.parametrize(
    "filler",
    ["\n" * 40_000, "\n ".join([""] * 40_000), " \t" * 100_000],
    ids=["newlines", "indented-blank-lines", "spaces"],
)
def test_blank_line_bodies_are_read_in_linear_time(filler: str) -> None:
    body = filler + "x"
    assert _timed(pf.classify_m3u, body) == "playlist"
    assert _timed(pf.parse_pls, body) == []
    assert _timed(pf.parse_shortcut, body) == []
    assert _timed(pf.parse_wpl, "<media " * 20_000) == []
    assert _timed(pf.parse_asx, "<ref " * 20_000) == []
    assert _timed(pf.sniff, body) in {"unknown", "m3u", "stream"}


def test_a_long_run_of_trailing_spaces_is_linear() -> None:
    body = "[playlist]\nFile1=http://a.example/s" + " " * 200_000 + "x\n"
    assert _timed(pf.parse_pls, body)[0].stream_url.startswith("http://a.example/s")


def test_pls_and_shortcut_values_still_read_the_same() -> None:
    pls = (
        "[playlist]\r\n  File2 = http://b.example/two  \r\nTitle2= Two \r\n"
        "File1=http://a.example/one\r\n"
    )
    assert [(s.name, s.stream_url) for s in pf.parse_pls(pls)] == [
        ("a.example", "http://a.example/one"),
        ("Two", "http://b.example/two"),
    ]
    shortcut = pf.parse_shortcut("[InternetShortcut]\r\nURL=http://c.example/x \r\n")
    assert [s.stream_url for s in shortcut] == ["http://c.example/x"]
    assert pf.classify_m3u("  #EXT-X-VERSION:3\n") == "hls"


def test_status_readers_are_linear_and_still_accurate() -> None:
    v1 = "<" * 100_000 + "a,b,c,d,e,f,Song, Part Two"
    assert _timed(parse_shoutcast_v1_status, v1) == "Song, Part Two"
    assert _timed(parse_shoutcast, "<SERVERTITLE>x</SERVERTITLE>" * 20_000, _ROOT) == []
    v2 = "<SERVERTITLE>Show</SERVERTITLE><SONGTITLE>Hello</SONGTITLE>"
    station = parse_shoutcast(v2, _ROOT)[0]
    assert (station.name, station.tags) == ("Show", ("Hello",))


def test_an_incomplete_v1_reply_is_not_a_station() -> None:
    assert parse_shoutcast("1,1,5,10\n2,3", _ROOT) == []
    assert parse_shoutcast("1,1,5,10,3,128,Song", _ROOT)[0].tags == ("Song",)


def test_importing_a_playlist_full_of_blank_lines_returns_promptly() -> None:
    body = "[playlist]\n" + "\n" * 40_000 + "File1=http://a.example/one\n"
    stations = _timed(parse_playlist_file, body, "list.pls")
    assert [s.stream_url for s in stations] == ["http://a.example/one"]
