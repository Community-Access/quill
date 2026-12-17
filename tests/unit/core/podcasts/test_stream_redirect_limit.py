"""Long redirect chains, offline: what the player does, and what Cast does instead.

A loopback server answers ``/r/N`` with a 302 to ``/r/N-1`` and ``/r/0`` with a
short MP3. Measured on 2026-12-14 against this server: FFmpeg (and libmpv,
which streams through it) plays at 8 redirects and fails at 9, 12 and 15
("I/O error", "loading failed") -- the same failure the field check found on a
real 10-hop podtrac chain. Cast's own episode connection follows 15, so
:func:`stream_address.final_address` hands the player an address with none.

The connection's public-address check is the only thing replaced (loopback
is refused by design); every hop is still followed by ``feed_auth``'s own
loop. The FFmpeg half runs only where FFmpeg is installed.
"""

from __future__ import annotations

import http.server
import socketserver
import subprocess
import threading
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from quill.core import net_public
from quill.core.podcasts import feed_auth, stream_address

_AUDIO = b"ID3" + b"\x00" * 1021


class _Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    audio = _AUDIO
    seen: list[tuple[str, str, str | None]]


class _Handler(http.server.BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, *_args: object) -> None:
        return None

    def do_GET(self) -> None:  # noqa: N802 - http.server's name
        host = self.headers.get("Host", "")
        self.server.seen.append((host, self.path, self.headers.get("Authorization")))
        parts = self.path.strip("/").split("/")
        if len(parts) == 3 and parts[0] == "x":  # /x/<port>/<n>: cross to another origin
            location = f"http://localhost:{parts[1]}/r/{parts[2]}"
            self.send_response(302)
            self.send_header("Location", location)
            self.end_headers()
            return
        if parts[0] == "r" and int(parts[1]) > 0:
            self.send_response(302)
            self.send_header("Location", f"/r/{int(parts[1]) - 1}")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(self.server.audio)))
        self.end_headers()
        self.wfile.write(self.server.audio)


@pytest.fixture
def server() -> Iterator[_Server]:
    srv = _Server(("127.0.0.1", 0), _Handler)
    srv.seen = []
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        yield srv
    finally:
        srv.shutdown()
        srv.server_close()


class _NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None  # every redirect comes back as an HTTPError, as from net_public


@pytest.fixture
def loopback_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    opener = urllib.request.build_opener(_NoFollow)
    monkeypatch.setattr(net_public, "check_url", lambda url: urllib.parse.urlsplit(url))
    monkeypatch.setattr(
        net_public,
        "open_public_once",
        lambda request, *, timeout: opener.open(request, timeout=timeout),
    )
    monkeypatch.setattr(feed_auth, "_redirect_limit_source", None)  # the default, 15


def _url(server: _Server, hops: int) -> str:
    return f"http://127.0.0.1:{server.server_address[1]}/r/{hops}"


@pytest.mark.parametrize("hops", [8, 9, 12, 15])
def test_cast_follows_the_chain_a_player_gives_up_on(
    server: _Server, loopback_allowed: None, hops: int
) -> None:
    final = stream_address.final_address(_url(server, hops))
    assert final == _url(server, 0)  # no redirect left for the player to follow
    assert len(server.seen) == hops + 1


def test_past_its_own_limit_cast_says_it_could_not(server: _Server, loopback_allowed: None) -> None:
    assert stream_address.final_address(_url(server, 16)) == ""


def test_a_sign_in_never_follows_the_chain_to_another_host(
    server: _Server, loopback_allowed: None
) -> None:
    port = server.server_address[1]
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/x/{port}/3",
        headers={"Authorization": "Basic bWVtYmVyOnNlY3JldA==", "Range": "bytes=0-1023"},
    )
    with feed_auth.urlopen_auth_safe(request, timeout=10, enclosure=True) as response:
        assert response.read(3) == b"ID3"
    first, *rest = server.seen
    assert first[2] is not None  # the feed's own host got it
    assert rest and all(host.startswith("localhost") for host, _p, _a in rest)
    assert all(auth is None for _h, _p, auth in rest)  # another host never did


def _ffmpeg() -> str:
    from quill.core.speech.ffmpeg import find_ffmpeg

    found = find_ffmpeg()
    if found is None:
        pytest.skip("FFmpeg is not installed")
    return str(found)


def _plays(ffmpeg: str, url: str) -> bool:
    done = subprocess.run(
        [ffmpeg, "-v", "error", "-i", url, "-t", "1", "-f", "null", "-"],
        capture_output=True,
        timeout=60,
        check=False,
    )
    return done.returncode == 0


def test_ffmpeg_stops_after_eight_redirects_and_plays_the_final_address(
    server: _Server, loopback_allowed: None, tmp_path: Path
) -> None:
    ffmpeg = _ffmpeg()
    tone = tmp_path / "tone.mp3"
    subprocess.run(
        [
            ffmpeg,
            "-v",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "64k",
            str(tone),
        ],
        capture_output=True,
        timeout=60,
        check=True,
    )
    server.audio = tone.read_bytes()
    assert _plays(ffmpeg, _url(server, 8))
    assert not _plays(ffmpeg, _url(server, 9))  # the player's limit, not Cast's
    assert _plays(ffmpeg, stream_address.final_address(_url(server, 12)))
