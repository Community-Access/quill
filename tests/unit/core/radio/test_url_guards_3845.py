"""Radio URL guards from the redirect/SSRF family (#3845)."""

from __future__ import annotations

import io
import socket
import threading
import urllib.request

import pytest

from quill.core.net_public import NotPublicAddress
from quill.core.radio import icy
from quill.core.radio.youtube_urls import is_youtube_host_url

# --- #3574: browse ids from a favourites file never aim yt-dlp off YouTube ----


@pytest.mark.parametrize(
    "url",
    [
        "https://www.youtube.com/@someone",
        "https://youtube.com/channel/UC123",
        "https://m.youtube.com/@x",
        "https://music.youtube.com/playlist?list=1",
    ],
)
def test_youtube_hosts_pass(url: str) -> None:
    assert is_youtube_host_url(url)


@pytest.mark.parametrize(
    "url",
    ["http://192.168.1.1/admin", "https://evil.example/@x", "file:///c:/x", "", "youtube.com"],
)
def test_other_hosts_refused(url: str) -> None:
    assert not is_youtube_host_url(url)


def test_streams_and_shorts_and_videos_refuse_a_lan_url(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.radio import browse_youtube_extra, browse_youtube_more, youtube_channels

    def boom(*_a: object, **_k: object) -> object:
        raise AssertionError("yt-dlp must not be asked")

    monkeypatch.setattr(browse_youtube_more, "_flat", boom)
    monkeypatch.setattr(youtube_channels, "_flat_entries", boom)
    target = "http://192.168.1.1/admin"
    assert browse_youtube_more.browse_streams([target, "1"], safe_mode=False) == []
    assert browse_youtube_extra.browse_shorts([target, "1"], safe_mode=False) == []
    assert youtube_channels.videos(target) == ([], False)


# --- #3425: ICY v1 status line, and redirects ------------------------------------


def _serve(payload: bytes, times: int) -> tuple[str, threading.Thread]:
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    server.settimeout(5)

    def run() -> None:
        # Twice: http.client refuses an ICY status line, and the reader then
        # asks again over a plain socket.
        try:
            for _ in range(times):
                conn, _ = server.accept()
                with conn:
                    conn.recv(4096)
                    conn.sendall(payload)
        except OSError:
            pass
        finally:
            server.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return f"http://127.0.0.1:{port}/stream", thread


def _block(title: bytes) -> bytes:
    meta = b"StreamTitle='" + title + b"';"
    meta += b"\0" * (-len(meta) % 16)
    return bytes([len(meta) // 16]) + meta


def test_shoutcast_v1_status_line_is_read() -> None:
    payload = b"ICY 200 OK\r\nicy-name: Test\r\nicy-metaint: 8\r\n\r\n" + b"A" * 8
    url, thread = _serve(payload + _block(b"Artist - Song"), 2)
    assert icy.read_stream_title(url, timeout=5) == "Artist - Song"
    thread.join(5)


def test_http_answer_still_read() -> None:
    payload = b"HTTP/1.0 200 OK\r\nicy-metaint: 4\r\n\r\n" + b"B" * 4
    url, thread = _serve(payload + _block(b"Two"), 1)
    assert icy.read_stream_title(url, timeout=5) == "Two"
    thread.join(5)


def _redirect(old: str, new: str) -> object:
    handler = icy._PublicRedirects()
    request = urllib.request.Request(old)
    return handler.redirect_request(request, None, 302, "Found", {}, new)


def test_redirect_from_public_into_lan_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(icy, "host_is_private", lambda host: host != "radio.example")
    with pytest.raises(NotPublicAddress):
        _redirect("http://radio.example/s", "http://192.168.1.10/admin")


def test_redirect_to_other_scheme_refused() -> None:
    with pytest.raises(NotPublicAddress):
        _redirect("http://radio.example/s", "file:///c:/windows/win.ini")


def test_redirect_between_public_hosts_followed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(icy, "host_is_private", lambda host: False)
    assert _redirect("http://radio.example/s", "https://cdn.example/s") is not None


# --- #2349: catalogue and IPRD rows are http(s) only -------------------------


@pytest.mark.parametrize(
    "bad", ["smb://evil.example/a.mp3", "file:///C:/x.wav", r"\\evil.example\share\a.mp3"]
)
def test_iprd_and_catalog_rows_drop_non_web_streams(bad: str) -> None:
    from quill.core.radio import iprd
    from quill.core.radio.catalog.store import StationRow

    station = iprd.to_station(("Name", bad, "", (), "", 0, bad))
    assert station.stream_url == "" and station.homepage == ""
    row = StationRow(key="k", name="Name", stream_url=bad, homepage=bad, favicon=bad)
    station = row.to_station(source_label="test")
    assert station.stream_url == "" and station.homepage == "" and station.favicon == ""


def test_iprd_keeps_a_web_stream() -> None:
    from quill.core.radio import iprd

    station = iprd.to_station(("N", "https://s.example/live", "", (), "", 0, ""))
    assert station.stream_url == "https://s.example/live"


# --- #2439: the codec probe is network-only, like the recorder ---------------


def test_probe_command_carries_the_protocol_whitelist() -> None:
    from quill.core.radio.recording_commands import build_probe_codec_command

    args = build_probe_codec_command("ffprobe", "https://s.example/live")
    index = args.index("-protocol_whitelist")
    assert "file" not in args[index + 1].split(",")
    assert args.index("-protocol_whitelist") < args.index("https://s.example/live")


# --- #2479: an iHeart answer past the cap is an error, not a short directory -


def test_iheart_oversized_answer_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.radio import iheart

    class Big(io.BytesIO):
        def __enter__(self) -> Big:
            return self

        def __exit__(self, *_a: object) -> None:
            pass

    monkeypatch.setattr(iheart, "_MAX_BYTES", 10)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_k: Big(b"x" * 50))
    with pytest.raises(iheart.IHeartError):
        iheart._fetch("https://www.iheart.com/sitemap.xml")
