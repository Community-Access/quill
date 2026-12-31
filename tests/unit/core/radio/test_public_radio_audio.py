"""Guarded plain audio: synthetic headers/payloads and loopback only."""

from __future__ import annotations

import http.client
import io
import threading
import urllib.error
import urllib.parse

import pytest

from quill.io.public_radio_audio import GuardedPublicAudioRelay, PublicAudioError, open_audio

URL = "https://radio.example.org/live"
# Synthetic frame headers and zero payload, not recorded audio or music.
MP3 = b"\xff\xfb\x90\x00" + bytes(413)
AAC = b"\xff\xf1\x50\x80\x02\x9f\xfc" + bytes(13)


class Response(io.BytesIO):
    status = 200

    def __init__(self, body, mime="audio/mpeg", **headers):
        super().__init__(body)
        self.headers = {"Content-Type": mime, **headers}


@pytest.mark.parametrize(
    ("body", "mime", "kind"), [(MP3, "audio/mpeg", "mp3"), (AAC, "audio/aac", "aac")]
)
def test_only_valid_frames_pass(body, mime, kind):
    response = Response(body * 3, mime)

    def opener(request, *, timeout, require_pinned):
        assert request.full_url == URL and require_pinned
        assert not request.has_header("Authorization")
        assert request.get_header("Icy-metadata") == "0"
        return response

    with open_audio(URL, threading.Event(), opener=opener) as (actual, frames):
        assert actual == kind
        assert tuple(frames) == (body, body, body)
    assert response.closed


@pytest.mark.parametrize(
    "body,mime",
    [
        (b"#EXTM3U\nhttp://127.0.0.1/secret", "audio/mpeg"),
        (MP3 * 2, "application/x-mpegurl"),
        (MP3[:-2], "audio/mpeg"),
        (MP3 * 2, "audio/aac"),
    ],
)
def test_refuses_manifests_wrong_mime_truncated_or_mixed_formats(body, mime):
    response = Response(body, mime)
    with pytest.raises(PublicAudioError):
        with open_audio(URL, threading.Event(), opener=lambda *_a, **_kw: response):
            pytest.fail("invalid data reached the decoder")
    assert response.closed


def test_rechecks_each_redirect_and_refuses_private_hop():
    called = []

    def opener(request, **kwargs):
        called.append(request.full_url)
        assert kwargs["require_pinned"]
        location = (
            "https://radio2.example.org/live" if len(called) == 1 else "http://127.0.0.1/secret"
        )
        raise urllib.error.HTTPError(
            request.full_url, 302, "Redirect", {"Location": location}, io.BytesIO()
        )

    with pytest.raises(PublicAudioError, match="QUILL-RADIO-PUBLIC-AUDIO"):
        with open_audio(URL, threading.Event(), opener=opener):
            pytest.fail("redirect to private host accepted")
    assert called == [URL, "https://radio2.example.org/live"]


def test_late_manifest_not_forwarded_and_stop_closes_response():
    response = Response(MP3 * 2 + b"#EXTM3U\nhttp://127.0.0.1/a")
    stop = threading.Event()
    with open_audio(URL, stop, opener=lambda *_a, **_kw: response) as (_, frames):
        assert next(frames) == MP3 and next(frames) == MP3
        with pytest.raises(PublicAudioError):
            next(frames)
    assert response.closed
    response = Response(MP3 * 3)
    with open_audio(URL, stop, opener=lambda *_a, **_kw: response) as (_, frames):
        stop.set()
        assert not list(frames)
    assert response.closed


def test_relay_is_loopback_capability_and_never_opens_for_wrong_host():
    opened = []

    def opener(request, **kwargs):
        opened.append(request.full_url)
        assert kwargs["require_pinned"]
        return Response(MP3 * 3)

    relay = GuardedPublicAudioRelay(URL, opener=opener)
    local = urllib.parse.urlsplit(relay.start())
    assert local.hostname == "127.0.0.1"
    try:
        connection = http.client.HTTPConnection(local.hostname, local.port, timeout=2)
        connection.request("GET", local.path, headers={"Host": "evil.example.org"})
        response = connection.getresponse()
        assert response.status == 404
        response.read()
        connection.close()
        assert not opened
        connection = http.client.HTTPConnection(local.hostname, local.port, timeout=2)
        connection.request("GET", "/wrong-token")
        response = connection.getresponse()
        assert response.status == 404
        response.read()
        connection.close()
        assert not opened
        connection = http.client.HTTPConnection(local.hostname, local.port, timeout=2)
        connection.request("GET", local.path)
        response = connection.getresponse()
        assert response.status == 200
        assert response.getheader("Content-Type") == "audio/mpeg"
        assert response.read() == MP3 * 3
        connection.close()
        assert opened == [URL]
    finally:
        relay.stop()
        assert relay._thread is not None
        relay._thread.join(timeout=2)
        assert not relay._thread.is_alive()
