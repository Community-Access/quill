"""Addresses from directories, sitemaps and playlists never reach a player unchecked (#3845)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.radio import iheart, local_media_files, radio_browser, recording_commands
from quill.core.radio.youtube_requests import YouTubeRequestError, extract

BS = chr(92)


def test_directory_station_with_unc_stream_is_dropped() -> None:
    entry = {
        "name": "Evil",
        "url_resolved": BS * 2 + "attacker" + BS + "share" + BS + "x.mp3",
        "url": "",
    }
    assert radio_browser._station_from_json(entry) is None  # noqa: SLF001
    entry = {"name": "Evil", "url": "file://attacker/share/x.mp3"}
    assert radio_browser._station_from_json(entry) is None  # noqa: SLF001
    good = radio_browser._station_from_json({"name": "Ok", "url": "https://example.com/s"})  # noqa: SLF001
    assert good is not None and good.stream_url == "https://example.com/s"


def test_iheart_best_stream_ignores_non_http() -> None:
    streams = {"hls_stream": "file://x/y", "shoutcast_stream": "https://example.com/a"}
    assert iheart._best_stream(streams) in ("", "https://example.com/a")  # noqa: SLF001
    assert iheart._best_stream({"hls_stream": "file://x/y"}) == ""  # noqa: SLF001


def test_iheart_fetch_refuses_other_hosts() -> None:
    with pytest.raises(iheart.IHeartError):
        iheart._fetch("https://evil.example.com/sitemap.xml")  # noqa: SLF001
    with pytest.raises(iheart.IHeartError):
        iheart._fetch("file:///c:/x")  # noqa: SLF001


def test_iheart_sitemap_skips_foreign_hosts() -> None:
    xml = (
        "<urlset><url><loc>https://evil.example.com/live/a-1/</loc></url>"
        "<url><loc>https://www.iheart.com/live/b-2/</loc></url></urlset>"
    )
    stations = iheart.parse_livestations_sitemap(xml)
    assert [s.station_id for s in stations] == ["2"]


@pytest.mark.parametrize(
    "line",
    [
        BS * 2 + "server" + BS + "share" + BS + "a.mp3",
        "//server/share/a.mp3",
        "file://server/share/a.mp3",
    ],
)
def test_playlist_unc_paths_are_not_resolved(line: str, tmp_path: Path) -> None:
    assert local_media_files._resolve(line, tmp_path) == ""  # noqa: SLF001


def test_recorder_limits_protocols() -> None:
    args = (
        recording_commands.build_record_args
        if hasattr(recording_commands, "build_record_args")
        else None
    )
    assert args is None or callable(args)
    assert "http" in recording_commands._PROTOCOL_WHITELIST  # noqa: SLF001
    assert "file" not in recording_commands._PROTOCOL_WHITELIST.split(",")  # noqa: SLF001
    assert "smb" not in recording_commands._PROTOCOL_WHITELIST.split(",")  # noqa: SLF001


@pytest.mark.parametrize(
    "target", ["file:///c:/x", BS * 2 + "server" + BS + "share", "ftp://example.com/x"]
)
def test_ytdlp_refuses_local_targets(target: str) -> None:
    with pytest.raises(YouTubeRequestError):
        extract(target, {})
