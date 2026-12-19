"""C216 (#4695): the radio player opens only stream locations.

Station directories already pass every address through ``url_guard.web_url``.
What remained was the player itself: mpv will open ``file:``, ``smb:`` and
friends if handed one, and a stream's own playlist or HLS manifest can name
nested resources mpv then fetches. The engine now refuses any scheme but
http(s) at load, keeps mpv's unsafe-playlist guard on, and gives ffmpeg a
protocol whitelist on both the stream and the demuxer, so a redirect or an
inner playlist cannot reach the local disk or a network share.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.radio import mpv_radio_engine as me


def _engine():
    sets: list[tuple[str, str]] = []
    commands: list[tuple[str, ...]] = []
    errors: list[str] = []
    engine = SimpleNamespace(
        _volume=80,
        _mpv=SimpleNamespace(
            set_str=lambda name, value: sets.append((name, value)),
            command=lambda *a: commands.append(a),
        ),
        _timeshift=SimpleNamespace(prepare=lambda: None),
        live_extras=SimpleNamespace(on_load=lambda: None),
        _timer=SimpleNamespace(Start=lambda _ms: None),
        _on_error=errors.append,
    )
    return engine, sets, commands, errors


@pytest.mark.parametrize(
    "url",
    [
        "file:///C:/Windows/win.ini",
        "FILE:///etc/passwd",
        "smb://server/share/a.mp3",
        "data:audio/mpeg;base64,AAAA",
        "javascript:alert(1)",
        "ftp://example.com/a.mp3",
        "rtmp://example.com/live",
        "concat:http://a|file:///b",
        "subfile,,start,0,end,1,,:file:///b",
        "lavf://file:///b",
        "\\\\server\\share\\stream.mp3",
        "//server/share/stream.mp3",
        "\uff48ttp://example.com/a.mp3",  # full-width h
        "memory://x",
        "",
    ],
)
def test_load_refuses_anything_but_a_web_stream(url: str) -> None:
    engine, _sets, commands, errors = _engine()
    assert me.MpvRadioEngine.load(engine, url) is False
    assert commands == []  # mpv never saw it
    assert errors == ["That stream could not be opened."]


@pytest.mark.parametrize(
    "url",
    [
        "https://ice1.somafm.com/groovesalad-128-mp3",
        "HTTP://stream.example.com:8000/live",
        "https://stream.revma.ihrhls.com/zc177/hls.m3u8",
    ],
)
def test_load_accepts_web_streams_with_the_whitelist(url: str) -> None:
    engine, sets, commands, errors = _engine()
    assert me.MpvRadioEngine.load(engine, url) is True
    assert errors == []
    assert commands == [("loadfile", url, "replace")]
    lavf = [value for name, value in sets if name == "stream-lavf-o"]
    assert lavf and all(me._PROTOCOL_WHITELIST in value for value in lavf)


def test_the_whitelist_names_only_network_protocols() -> None:
    allowed = me._PROTOCOL_WHITELIST.removeprefix("protocol_whitelist=[").removesuffix("]")
    names = set(allowed.split(","))
    assert names <= {"http", "https", "tcp", "tls", "crypto", "httpproxy"}
    assert {"http", "https", "tcp", "tls"} <= names


def test_the_engine_keeps_mpvs_playlist_guard_and_whitelists_the_demuxer(monkeypatch) -> None:
    sets: list[tuple[str, str]] = []

    class _Client:
        def __init__(self, _dll) -> None:
            pass

        def set_str(self, name: str, value: str) -> None:
            sets.append((name, value))

    monkeypatch.setattr(me, "find_libmpv", lambda: "libmpv-2.dll")
    monkeypatch.setattr(me, "_MpvClient", _Client)
    with pytest.raises(Exception):  # noqa: B017 - stop once the options are set
        me.MpvRadioEngine(
            None,
            on_loaded=lambda _n: None,
            on_finished=lambda: None,
            on_error=lambda _m: None,
        )
    options = dict(sets)
    assert options.get("load-unsafe-playlists") == "no"
    assert me._PROTOCOL_WHITELIST in options.get("demuxer-lavf-o", "")
    assert me._PROTOCOL_WHITELIST in options.get("stream-lavf-o", "")
