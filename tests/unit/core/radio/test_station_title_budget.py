"""Offline fake-clock coverage for What's Playing across both server formats."""

from contextlib import closing
from http.client import BadStatusLine
from unittest.mock import Mock

import pytest

from quill.core.radio import icy

URL = "http://radio.example/live"
BODY = b"abcd\x02" + b"StreamTitle='Music';".ljust(32, b"\0")


@pytest.fixture
def clock(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(icy, "monotonic", lambda: now[0], raising=False)
    monkeypatch.setattr(icy, "verified_ssl_context", lambda: None)
    return now


@pytest.mark.parametrize("elapsed, expected", [(0.01, "Music"), (0.4, "")])
def test_http_read_uses_one_budget_across_audio_and_metadata(monkeypatch, clock, elapsed, expected):
    response = Mock(headers={"icy-metaint": "4"})
    body = bytearray(BODY)

    def read(size):
        clock[0] += elapsed
        count = min(3, size)
        chunk = bytes(body[:count])
        del body[:count]
        return chunk

    response.read1.side_effect = response.read.side_effect = read
    opener = Mock()
    opener.open.return_value = closing(response)
    monkeypatch.setattr(icy.urllib.request, "build_opener", lambda *_: opener)
    assert icy.read_stream_title(URL, timeout=1) == expected
    response.close.assert_called_once()
    timeouts = response.fp.raw._sock.settimeout.call_args_list
    assert timeouts[0].args[0] == 1 and 0 < timeouts[-1].args[0] < 1
    if not expected:
        assert clock[0] < 1.5 and body


@pytest.mark.parametrize("elapsed, expected", [(0.01, "Music"), (0.23, "")])
def test_icy_retry_shares_http_budget_and_accounts_for_headers(
    monkeypatch, clock, elapsed, expected
):
    def status(*args, **kwargs):
        clock[0] += 0.5
        raise BadStatusLine("ICY 200 OK")

    opener = Mock()
    opener.open.side_effect = status
    monkeypatch.setattr(icy.urllib.request, "build_opener", lambda *_: opener)
    sock = Mock()
    chunks = iter([
        b"ICY 200 OK\r\n",
        b"icy-metaint: 4\r\n",
        b"\r\n",
        BODY[:2],
        BODY[2:4],
        BODY[4:5],
        BODY[5:],
    ])

    def receive(size):
        clock[0] += elapsed
        return next(chunks, b"")

    sock.recv.side_effect = receive
    connect = Mock(return_value=sock)
    monkeypatch.setattr(icy.socket, "create_connection", connect)
    assert icy.read_stream_title(URL, timeout=1) == expected
    sock.close.assert_called_once()
    assert connect.call_args.args[1] == pytest.approx(0.5)
    if not expected:
        assert sock.recv.call_count == 3
