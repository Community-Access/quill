"""Synthetic HLS transport: no external audio or public host is contacted."""

from __future__ import annotations

import io
import threading
import urllib.error

import pytest

from quill.io.public_radio_audio import PublicAudioError, open_audio
from quill.io.public_radio_hls import Session, parse_manifest

BASE = "https://radio.example.org/live/index.m3u8"
MANIFEST = "application/vnd.apple.mpegurl"
MP3 = b"\xff\xfb\x90\x00" + bytes(413)
AAC = b"\xff\xf1\x50\x80\x02\x9f\xfc" + bytes(13)
ID3 = b"ID3\x04\x00\x00\x00\x00\x00\x03tag"


def media(*uris, start=0, ended=True, extra=""):
    segments = "".join(f"#EXTINF:6.0,\n{uri}\n" for uri in uris)
    return (
        f"#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:6\n#EXT-X-MEDIA-SEQUENCE:{start}\n{extra}{segments}".encode()
        + (b"#EXT-X-ENDLIST\n" if ended else b"")
    )


class Reply(io.BytesIO):
    status = 200

    def __init__(self, body, mime, **headers):
        super().__init__(body)
        self.headers = {"Content-Type": mime, **headers}


def opener(routes, calls):
    def request(req, **kwargs):
        assert kwargs["require_pinned"] and not req.has_header("Authorization")
        calls.append(req.full_url)
        response = routes[req.full_url]
        if isinstance(response, list):
            return response.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    return request


def test_master_redirect_and_relative_packed_audio_segments():
    master = (
        b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=192000,CODECS="mp4a.40.2"\n'
        b'variants/fast.m3u8\n#EXT-X-STREAM-INF:BANDWIDTH=64000,CODECS="mp4a.40.2"\n'
        b"variants/slow.m3u8\n"
    )
    target = "https://radio.example.org/live/variants/slow.m3u8"
    redirected = "https://cdn.example.org/public/index.m3u8"
    first = "https://cdn.example.org/public/one.aac"
    second = "https://cdn.example.org/public/two.aac"
    responses = {
        BASE: Reply(master, MANIFEST),
        target: urllib.error.HTTPError(
            target, 302, "Redirect", {"Location": redirected}, io.BytesIO()
        ),
        redirected: Reply(media("one.aac", "two.aac"), MANIFEST),
        first: Reply(ID3 + AAC * 2, "audio/aac"),
        second: Reply(AAC * 3, "application/octet-stream"),
    }
    calls = []
    with open_audio(BASE, threading.Event(), opener=opener(responses, calls)) as (kind, frames):
        assert kind == "aac"
        assert tuple(frames) == (AAC * 2, AAC * 3)
    assert calls == [BASE, target, redirected, first, second]
    assert all(value.closed for value in responses.values() if isinstance(value, Reply))


@pytest.mark.parametrize(
    "extra",
    [
        '#EXT-X-KEY:METHOD=AES-128,URI="key"\n',
        '#EXT-X-KEY:METHOD=NONE,URI="key"\n',
        '#EXT-X-MAP:URI="init.mp4"\n',
        "#EXT-X-BYTERANGE:16@0\n",
        '#EXT-X-PART:DURATION=1,URI="part.aac"\n',
        '#EXT-X-FOO:URI="other"\n',
    ],
)
def test_unsupported_manifest_rejected_before_segment_or_key(extra):
    calls = []
    with pytest.raises(PublicAudioError):
        with open_audio(
            BASE,
            threading.Event(),
            opener=opener({BASE: Reply(media("one.aac", extra=extra), MANIFEST)}, calls),
        ):
            pytest.fail("unsafe media manifest accepted")
    assert calls == [BASE]


@pytest.mark.parametrize(
    "uri",
    [
        "http://127.0.0.1/secret",
        "segment.aac?auth=secret",
        "segment.m3u8",
        "https://user:pass@radio.example.org/aac",
    ],
)
def test_private_nested_or_credential_segment_fails_before_fetch(uri):
    calls = []
    with pytest.raises((PublicAudioError, OSError)):
        with open_audio(
            BASE, threading.Event(), opener=opener({BASE: Reply(media(uri), MANIFEST)}, calls)
        ):
            pytest.fail("unsafe segment accepted")
    assert calls == [BASE]


def test_live_sliding_window_starts_latest_three_and_uses_only_new_sequences():
    calls = []
    wait = []
    initial = parse_manifest(media("0.mp3", "1.mp3", "2.mp3", "3.mp3", "4.mp3", ended=False), BASE)
    resources = {
        f"https://radio.example.org/live/{index}.mp3": Reply(MP3 * 2, "audio/mpeg")
        for index in range(5)
    }
    resources["https://radio.example.org/live/5.mp3"] = Reply(MP3 * 3, "audio/mpeg")
    resources[BASE] = Reply(media("3.mp3", "4.mp3", "5.mp3", start=3), MANIFEST)
    session = Session(
        threading.Event(),
        opener(resources, calls),
        wait=lambda seconds: wait.append(seconds) or False,
    )
    assert [payload for kind, payload in session.chunks(initial, BASE)] == [MP3 * 2] * 3 + [MP3 * 3]
    assert wait == [3.0]
    assert calls == [
        "https://radio.example.org/live/2.mp3",
        "https://radio.example.org/live/3.mp3",
        "https://radio.example.org/live/4.mp3",
        BASE,
        "https://radio.example.org/live/5.mp3",
    ]


def test_changed_sequence_refuses_and_stop_never_fetches_more():
    first = "https://radio.example.org/live/one.aac"
    stop = threading.Event()
    initial = parse_manifest(media("one.aac", ended=False), BASE)
    calls = []
    resources = {
        first: Reply(AAC * 2, "audio/aac"),
        BASE: Reply(media("changed.aac", "two.aac", ended=False), MANIFEST),
    }
    session = Session(stop, opener(resources, calls), wait=lambda _seconds: False)
    stream = session.chunks(initial, BASE)
    assert next(stream) == ("aac", AAC * 2)
    with pytest.raises(PublicAudioError):
        next(stream)
    assert calls == [first, BASE]
    calls.clear()
    session = Session(
        stop,
        opener({first: Reply(AAC * 2, "audio/aac")}, calls),
        wait=lambda _seconds: pytest.fail("wait after cancellation"),
    )
    stream = session.chunks(initial, BASE)
    assert next(stream) == ("aac", AAC * 2)
    stop.set()
    assert list(stream) == []
    assert calls == [first]


def test_no_wrong_mime_or_late_manifest_bytes_can_reach_decoder():
    calls = []
    first = "https://radio.example.org/live/one.aac"
    second = "https://radio.example.org/live/two.aac"
    routes = {
        BASE: Reply(media("one.aac", "two.aac"), MANIFEST),
        first: Reply(AAC * 2, "audio/aac"),
        second: Reply(AAC * 2 + b"#EXTM3U\nhttp://127.0.0.1/x", "audio/aac"),
    }
    with open_audio(BASE, threading.Event(), opener=opener(routes, calls)) as (kind, frames):
        assert kind == "aac"
        assert next(frames) == AAC * 2
        with pytest.raises(PublicAudioError):
            next(frames)
    assert calls == [BASE, first, second]


def test_hls_relay_serves_only_validated_audio_not_manifest_or_metadata():
    import http.client
    import urllib.parse

    from quill.io.public_radio_audio import GuardedPublicAudioRelay

    calls = []
    segment = "https://radio.example.org/live/one.aac"
    relay = GuardedPublicAudioRelay(
        BASE,
        opener=opener(
            {BASE: Reply(media("one.aac"), MANIFEST), segment: Reply(ID3 + AAC * 3, "audio/aac")},
            calls,
        ),
    )
    local = urllib.parse.urlsplit(relay.start())
    try:
        connection = http.client.HTTPConnection(local.hostname, local.port, timeout=2)
        connection.request("GET", local.path)
        result = connection.getresponse()
        assert result.status == 200 and result.getheader("Content-Type") == "audio/aac"
        assert result.read() == AAC * 3
        connection.close()
        assert calls == [BASE, segment]
    finally:
        relay.stop()
        relay._thread.join(timeout=2)
        assert not relay._thread.is_alive()


def test_segment_redirect_to_private_host_is_refused_before_connection():
    segment = "https://radio.example.org/live/one.aac"
    routes = {
        BASE: Reply(media("one.aac"), MANIFEST),
        segment: urllib.error.HTTPError(
            segment, 302, "Redirect", {"Location": "http://169.254.169.254/private"}, io.BytesIO()
        ),
    }
    calls = []
    with pytest.raises((OSError, PublicAudioError)):
        with open_audio(BASE, threading.Event(), opener=opener(routes, calls)):
            pytest.fail("private segment redirect reached decoder")
    assert calls == [BASE, segment]


def test_nested_master_does_not_trigger_deeper_fetch():
    child = "https://radio.example.org/live/child.m3u8"
    master = b'#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=64000,CODECS="mp4a.40.2"\nchild.m3u8\n'
    routes = {BASE: Reply(master, MANIFEST), child: Reply(master, MANIFEST)}
    calls = []
    with pytest.raises(PublicAudioError):
        with open_audio(BASE, threading.Event(), opener=opener(routes, calls)):
            pytest.fail("nested master accepted")
    assert calls == [BASE, child]


def test_oversized_or_truncated_object_is_refused():
    for length in ("9999999999", "12345"):
        manifest = Reply(media("one.aac"), MANIFEST, **{"Content-Length": length})
        calls = []
        with pytest.raises(PublicAudioError):
            with open_audio(BASE, threading.Event(), opener=opener({BASE: manifest}, calls)):
                pytest.fail("incorrect manifest length accepted")
        assert manifest.closed and calls == [BASE]
