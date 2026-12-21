"""FM-DX audio relay and control, against a fake loopback server only."""

import threading
import time
from decimal import Decimal as D

import httpx
import pytest

from quill.io import fmdx_audio
from quill.io.fmdx_audio import FmDxAudioRelay, fm_dx_audio_chunks
from quill.io.radio_receivers import (
    fm_dx_guest_access,
    fm_dx_live_state,
    fm_dx_static_data,
    fm_dx_tune,
)
from tests.unit.io.fmdx_fixture import FakeFmDx


@pytest.fixture
def fake():
    server = FakeFmDx()
    address = server.start()
    yield server, address
    server.stop()


def test_http_audio_is_read_in_order(fake):
    server, address = fake
    data = b"".join(fm_dx_audio_chunks(address, threading.Event()))
    assert data == b"".join(server.audio)
    assert server.audio_opens == 1


def test_websocket_audio_is_the_fallback_and_drops_text_frames():
    server = FakeFmDx(http_audio=False)
    address = server.start()
    try:
        data = b"".join(fm_dx_audio_chunks(address, threading.Event()))
    finally:
        server.stop()
    assert data == b"".join(server.audio)  # the JSON hello frame was not forwarded


def test_stop_event_ends_the_stream_early(fake):
    _server, address = fake
    stop = threading.Event()
    stop.set()
    assert b"".join(fm_dx_audio_chunks(address, stop)) == b""


def test_relay_serves_the_stream_to_a_player_behind_a_token(fake):
    server, address = fake
    relay = FmDxAudioRelay()
    url = relay.start(address)
    try:
        assert url.startswith("http://127.0.0.1:")
        response = httpx.get(url, timeout=10)
        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/mpeg"
        assert response.content == b"".join(server.audio)
        # Another local program guessing the port gets nothing without the token.
        base = url.rsplit("/", 2)[0]
        assert httpx.get(f"{base}/wrong/receiver.mp3", timeout=10).status_code == 404
    finally:
        relay.stop()
    assert not relay.active


def test_relay_connects_only_when_the_player_asks(fake):
    server, address = fake
    relay = FmDxAudioRelay()
    relay.start(address)
    try:
        time.sleep(0.2)
        assert server.audio_opens == 0
    finally:
        relay.stop()


def test_relay_never_loops_against_an_operator(fake):
    _server, address = fake
    now = [0.0]
    relay = FmDxAudioRelay(clock=lambda: now[0])
    url = relay.start(address)
    try:
        codes = [httpx.get(url, timeout=10).status_code for _ in range(fmdx_audio.MAX_OPENS + 2)]
        assert codes[: fmdx_audio.MAX_OPENS] == [200] * fmdx_audio.MAX_OPENS
        assert codes[fmdx_audio.MAX_OPENS :] == [503, 503]
        assert "reconnected too often" in relay.last_problem
        now[0] += fmdx_audio.WINDOW_SECONDS + 1  # a minute later it may try once more
        assert httpx.get(url, timeout=10).status_code == 200
    finally:
        relay.stop()


def test_a_dead_receiver_is_reported_not_retried(tmp_path):
    relay = FmDxAudioRelay()
    url = relay.start("http://127.0.0.1:9")  # nothing listens on the discard port
    try:
        assert httpx.get(url, timeout=30).status_code == 502
        assert relay.last_problem
    finally:
        relay.stop()


def test_stop_releases_the_upstream_connection():
    opened = threading.Event()
    closed = threading.Event()

    def opener(stop):
        opened.set()
        try:
            while not stop.is_set():
                yield b"x" * 256
                time.sleep(0.02)
        finally:
            closed.set()

    relay = FmDxAudioRelay(opener=opener)
    url = relay.start("https://r.example")
    reader = threading.Thread(target=lambda: httpx.get(url, timeout=10).read(), daemon=True)
    reader.start()
    assert opened.wait(5)
    relay.stop()
    assert closed.wait(5)


def test_status_band_access_and_tune_use_the_servers_own_answers(fake):
    server, address = fake
    assert fm_dx_guest_access(address) == "allowed"
    state = fm_dx_live_state(address)
    assert state.frequency_mhz == D("98.5") and state.station_name == "KTEST"
    band = fm_dx_static_data(address)
    assert band is not None and band.maximum_mhz == D("108")
    tuned = fm_dx_tune(address, D("101.1"))
    assert tuned.frequency_mhz == D("101.1")
    assert server.commands == ["T101100"]


def test_a_locked_receiver_is_never_sent_a_tune():
    server = FakeFmDx(tuning_allowed=False)
    address = server.start()
    try:
        with pytest.raises(RuntimeError):
            fm_dx_tune(address, D("101.1"))
        assert server.commands == []
    finally:
        server.stop()


def test_missing_static_data_is_not_an_error():
    server = FakeFmDx()
    server.static = {}
    address = server.start()
    try:
        assert fm_dx_static_data(address) is None
    finally:
        server.stop()
