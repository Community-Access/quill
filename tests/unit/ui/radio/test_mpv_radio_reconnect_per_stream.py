"""YouTube live streams get no streamed-reconnect options; radio stations keep them.

Reported 2026-12-08 (Quill Radio 3.0.4, a YouTube live event played from
Favorites): "buffering" every few seconds, the buffering longer than the
playing. ``reconnect_streamed=1`` made ffmpeg treat the normal end of each
five-second googlevideo segment as a dropped connection and wait up to half a
minute. See ``quill.core.radio.stream_headers._NO_STREAMED_RECONNECT``.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.radio.stream_headers import wants_streamed_reconnect
from quill.ui.radio import mpv_radio_engine as me

YOUTUBE_LIVE = (
    "https://manifest.googlevideo.com/api/manifest/hls_playlist/expire/1/id/uCPQqvLC20w"
    "/itag/234/playlist/index.m3u8"
)
SEGMENT = "https://rr3---sn-abc.googlevideo.com/videoplayback?itag=234&sq=81472"
KFI = "https://stream.revma.ihrhls.com/zc177/hls.m3u8"
ICY = "https://ice1.somafm.com/groovesalad-128-mp3"


@pytest.mark.parametrize(
    ("url", "wanted"),
    [
        (YOUTUBE_LIVE, False),
        (SEGMENT, False),
        ("https://www.youtube.com/watch?v=uCPQqvLC20w", False),
        (KFI, True),  # the HLS station the options were added for keeps them
        (ICY, True),
        ("https://notgooglevideo.com/live.mp3", True),
        ("not a url", True),
    ],
)
def test_which_streams_get_the_reconnect_options(url, wanted):
    assert wants_streamed_reconnect(url) is wanted


def _engine():
    sets: list[tuple[str, str]] = []
    engine = SimpleNamespace(
        _volume=80,
        _mpv=SimpleNamespace(
            set_str=lambda name, value: sets.append((name, value)), command=lambda *a: None
        ),
        _timeshift=SimpleNamespace(prepare=lambda: None),
        live_extras=SimpleNamespace(on_load=lambda: None),
        _timer=SimpleNamespace(Start=lambda _ms: None),
        _on_error=lambda message: pytest.fail(f"load failed: {message}"),
    )
    return engine, sets


def _lavf(sets):
    return [value for name, value in sets if name == "stream-lavf-o"]


def test_each_load_sets_the_options_for_its_own_stream():
    engine, sets = _engine()
    assert me.MpvRadioEngine.load(engine, YOUTUBE_LIVE)
    # No reconnect options -- only the protocol whitelist (C216), which every
    # load carries.
    assert _lavf(sets) == [me._PROTOCOL_WHITELIST]

    # A station after the YouTube stream gets them back: the option is
    # client-wide, so it must never carry over from the last stream.
    sets.clear()
    assert me.MpvRadioEngine.load(engine, KFI)
    assert _lavf(sets) == [f"{me._STREAM_LAVF_OPTIONS},{me._PROTOCOL_WHITELIST}"]
    assert "reconnect_streamed=1" in me._STREAM_LAVF_OPTIONS
