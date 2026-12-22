"""KiwiSDR audio, tuning and relay, against the fake loopback Kiwi only."""

import math
import struct
import threading
import time
from decimal import Decimal as D

import httpx
import pytest

from quill.io import kiwisdr_audio
from quill.io.fmdx_audio import ReceiverAudioRelay
from quill.io.kiwisdr_audio import (
    ImaAdpcmDecoder,
    KiwiAudioError,
    KiwiConnection,
    KiwiStream,
    parse_msg,
    parse_snd,
    refusal_sentence,
    wav_header,
)
from tests.unit.io.kiwi_fixture import FakeKiwi, adpcm_encode


@pytest.fixture
def kiwi():
    server = FakeKiwi()
    address = server.start()
    yield server, address
    server.stop()


def _open(address, **kw):
    return KiwiConnection.open(
        address, mode="am", freq_khz=D("7200"), low_hz=-4900, high_hz=4900, **kw
    )


def _pcm(chunks, wanted):
    data = b""
    for chunk in chunks:
        data += chunk
        if len(data) >= wanted:
            break
    return data


# -- frame and codec units ---------------------------------------------------


def test_adpcm_round_trips_within_quantisation_error():
    samples = [int(6000 * math.sin(n * 0.05)) for n in range(400)]
    decoded = ImaAdpcmDecoder().decode(adpcm_encode(samples))
    values = struct.unpack(f"<{len(decoded) // 2}h", decoded)
    assert len(values) == len(samples)
    assert max(abs(a - b) for a, b in zip(samples, values, strict=True)) < 1200


def test_snd_frame_header_and_big_endian_pcm_become_little_endian():
    frame = b"SND" + struct.pack("<BI", 0, 7) + struct.pack(">H", 540) + struct.pack(">2h", 1, -2)
    parsed = parse_snd(frame, ImaAdpcmDecoder())
    assert parsed is not None
    assert parsed.sequence == 7
    assert parsed.signal_dbm == D("-73.0")
    assert parsed.pcm == struct.pack("<2h", 1, -2)


def test_stereo_short_and_foreign_frames_are_not_audio():
    stereo = b"SND" + struct.pack("<BI", 0x08, 1) + struct.pack(">H", 0) + b"\x00" * 8
    assert parse_snd(stereo, ImaAdpcmDecoder()) is None
    assert parse_snd(b"SND\x00", ImaAdpcmDecoder()) is None
    assert parse_snd(b"XYZ" + b"\x00" * 20, ImaAdpcmDecoder()) is None
    assert parse_snd(b"SND" + b"\x00" * 70000, ImaAdpcmDecoder()) is None


def test_msg_parsing_and_refusal_sentences():
    assert parse_msg(b"MSG too_busy=4 foo") == {"too_busy": "4", "foo": ""}
    assert parse_msg(b"SND whatever") == {}
    assert "All 4 listener slots" in refusal_sentence({"too_busy": "4"})
    assert "password" in refusal_sentence({"badp": "1"})
    assert "down" in refusal_sentence({"down": "1"})
    assert refusal_sentence({"audio_rate": "12000"}) == ""


def test_wav_header_is_a_streaming_16_bit_mono_header():
    header = wav_header(12000)
    assert header[:4] == b"RIFF" and header[8:12] == b"WAVE"
    channels, rate = struct.unpack_from("<HI", header, 22)
    assert (channels, rate) == (1, 12000)
    assert header[36:40] == b"data" and header[40:44] == b"\xff\xff\xff\xff"


# -- one connection ------------------------------------------------------------


def test_connection_logs_in_as_a_guest_tunes_and_streams_pcm(kiwi):
    server, address = kiwi
    connection = _open(address)
    try:
        stop = threading.Event()
        chunks = connection.chunks(stop)
        header = next(chunks)
        assert header[:4] == b"RIFF"
        body = _pcm(chunks, 512)
        stop.set()
        assert len(body) >= 512
        assert connection.signal_dbm == D("-73.0")
    finally:
        connection.close()
    assert server.commands[0] == "SET auth t=kiwi p=#"
    assert "SET AR OK in=12000 out=44100" in server.commands
    assert "SET mod=am low_cut=-4900 high_cut=4900 freq=7200.000" in server.commands
    assert server.paths[0].endswith("/SND") and server.paths[0].count("/") == 2


def test_adpcm_frames_from_the_server_are_decoded():
    server = FakeKiwi(adpcm=True)
    address = server.start()
    try:
        connection = _open(address)
        try:
            stop = threading.Event()
            chunks = connection.chunks(stop)
            next(chunks)
            body = _pcm(chunks, 512)
            stop.set()
        finally:
            connection.close()
    finally:
        server.stop()
    assert len(body) >= 512 and any(body)


@pytest.mark.parametrize(
    ("refuse", "words"),
    [("busy", "slots"), ("password", "password"), ("down", "down")],
)
def test_a_refusal_is_a_plain_sentence_and_releases_the_socket(refuse, words):
    server = FakeKiwi(refuse=refuse)
    address = server.start()
    try:
        with pytest.raises(KiwiAudioError) as caught:
            _open(address)
        assert words in str(caught.value)
        assert "[QUILL" not in str(caught.value)
        assert server.wait_closed()
    finally:
        server.stop()


def test_a_receiver_that_never_sends_audio_times_out():
    server = FakeKiwi(silent=True)
    address = server.start()
    try:
        with pytest.raises(KiwiAudioError, match="in time"):
            _open(address, timeout=0.6)
        assert server.wait_closed()
    finally:
        server.stop()


def test_an_unreachable_receiver_is_reported():
    with pytest.raises(KiwiAudioError, match="could not be reached"):
        _open("http://127.0.0.1:9", timeout=1)


def test_tune_sends_a_mod_command_and_reports_the_signal(kiwi):
    server, address = kiwi
    connection = _open(address)
    try:
        dbm = connection.tune("lsb", D("7100.5"), -2700, -300)
        assert dbm == D("-73.0")
        # The fake applies a command on its next poll; audio flowing is the
        # client's only evidence, so the server's own state is what is asserted.
        end = time.monotonic() + 2
        while server.mode != "lsb" and time.monotonic() < end:
            time.sleep(0.01)
        assert server.mode == "lsb" and server.freq_khz == 7100.5
    finally:
        connection.close()


def test_keepalive_is_sent_while_connected(kiwi, monkeypatch):
    monkeypatch.setattr(kiwisdr_audio, "_KEEPALIVE_EVERY", 0.1)
    server, address = kiwi
    connection = _open(address)
    try:
        time.sleep(0.6)
    finally:
        connection.close()
    assert server.commands.count("SET keepalive") >= 3


# -- the stream and the relay --------------------------------------------------


def test_stream_uses_one_slot_for_the_first_player_request(kiwi):
    server, address = kiwi
    stream = KiwiStream(address)
    stream.connect("am", D("7200"), -4900, 4900)
    stop = threading.Event()
    chunks = stream.opener(stop)
    next(chunks)
    assert server.connections == 1
    assert stream.tune("usb", D("14200"), 300, 2700) == D("-73.0")
    stop.set()
    chunks.close()
    assert server.wait_closed()
    # A reconnect opens a new connection at the last tuning.
    again = stream.opener(threading.Event())
    next(again)
    assert server.connections == 2 and server.mode == "usb"
    stream.close()
    assert server.wait_closed()
    with pytest.raises(KiwiAudioError):
        stream.tune("am", D("7200"), -4900, 4900)


def test_stream_close_releases_a_connection_nobody_read(kiwi):
    server, address = kiwi
    stream = KiwiStream(address)
    stream.connect("am", D("7200"), -4900, 4900)
    assert server.open_sockets == 1
    stream.close()
    assert server.wait_closed()


def test_relay_serves_streaming_wav_to_a_player_and_stop_frees_the_slot(kiwi):
    server, address = kiwi
    stream = KiwiStream(address)
    stream.connect("am", D("7200"), -4900, 4900)
    relay = ReceiverAudioRelay(stream.opener, content_type="audio/wav", extension="wav")
    url = relay.start(address)
    try:
        assert url.endswith("/receiver.wav")
        with httpx.stream("GET", url, timeout=10) as response:
            assert response.status_code == 200
            assert response.headers["content-type"] == "audio/wav"
            data = b""
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > 1500:
                    break
        assert data[:4] == b"RIFF"
        base = url.rsplit("/", 2)[0]
        assert httpx.get(f"{base}/wrong/receiver.wav", timeout=10).status_code == 404
    finally:
        relay.stop()
        stream.close()
    assert server.wait_closed()


def test_a_refusal_on_reconnect_ends_the_stream_with_the_reason(kiwi):
    server, address = kiwi
    stream = KiwiStream(address)
    stream.connect("am", D("7200"), -4900, 4900)
    list(_drain_one(stream))  # consumes and closes the pre-opened connection
    server.refuse = "busy"
    relay = ReceiverAudioRelay(stream.opener, content_type="audio/wav", extension="wav")
    url = relay.start(address)
    try:
        assert httpx.get(url, timeout=10).status_code == 502
        assert "slots" in relay.last_problem
    finally:
        relay.stop()
        stream.close()


def _drain_one(stream):
    stop = threading.Event()
    chunks = stream.opener(stop)
    yield next(chunks)
    stop.set()
    chunks.close()


# -- what a real Kiwi does (#5028 live check, 2026-12-22) ----------------------


def test_badp_zero_is_an_accepted_login_not_a_refusal():
    # A real Kiwi sends ``badp=0`` to every guest it lets in.  Radio read it
    # as a refusal, so no real KiwiSDR could ever be played.
    assert refusal_sentence(parse_msg(b"MSG badp=0")) == ""
    assert "password" in refusal_sentence(parse_msg(b"MSG badp=1"))


def test_the_message_order_a_real_kiwi_sends_opens_and_streams():
    server = FakeKiwi(live_order=True)
    address = server.start()
    try:
        connection = _open(address, timeout=3)
        try:
            stop = threading.Event()
            chunks = connection.chunks(stop)
            assert next(chunks)[24:28] == struct.pack("<I", 12000)
            assert len(_pcm(chunks, 512)) >= 512
            end = time.monotonic() + 2
            while "SET AR OK in=12000 out=44100" not in server.commands:
                assert time.monotonic() < end, server.commands
                time.sleep(0.01)
            stop.set()
        finally:
            connection.close()
    finally:
        server.stop()
    assert server.commands[0] == "SET auth t=kiwi p=#"
    assert "SET mod=am low_cut=-4900 high_cut=4900 freq=7200.000" in server.commands


def _drain_until_end(connection, limit):
    """Read the stream to its end on a thread; True when it ended within *limit*."""
    stop = threading.Event()
    ended = threading.Event()
    errors = []

    def read():
        try:
            for _ in connection.chunks(stop):
                pass
        except KiwiAudioError as error:
            errors.append(str(error))
        ended.set()

    threading.Thread(target=read, daemon=True).start()
    finished = ended.wait(limit)
    stop.set()
    return finished, errors


def test_a_connection_dropped_mid_stream_ends_the_stream_without_hanging():
    server = FakeKiwi(drop_after=20)
    address = server.start()
    try:
        connection = _open(address, timeout=3)
        try:
            finished, _errors = _drain_until_end(connection, 5.0)
            assert finished, "the stream kept waiting on a dead connection"
            assert connection.closed.is_set()
            with pytest.raises(KiwiAudioError):
                connection.tune("am", D("9580"), -4900, 4900, timeout=1)
        finally:
            connection.close()
    finally:
        server.stop()


def test_a_receiver_that_goes_quiet_mid_stream_is_ended_after_a_bounded_wait(monkeypatch):
    monkeypatch.setattr(kiwisdr_audio, "_STALL_SECONDS", 0.5)
    monkeypatch.setattr(kiwisdr_audio, "_KEEPALIVE_EVERY", 0.1)
    server = FakeKiwi(stall_after=10)
    address = server.start()
    try:
        connection = _open(address, timeout=3)
        try:
            finished, errors = _drain_until_end(connection, 5.0)
            assert finished, "a silent but open receiver held the stream for ever"
            assert errors == ["The receiver stopped sending audio."]
        finally:
            connection.close()
        assert server.wait_closed()
    finally:
        server.stop()


def test_a_tune_mid_stream_moves_the_receiver_and_audio_keeps_flowing(kiwi):
    server, address = kiwi
    stream = KiwiStream(address)
    try:
        stream.connect("am", D("693"), -4900, 4900)
        stop = threading.Event()
        chunks = stream.opener(stop)
        next(chunks)
        assert len(_pcm(chunks, 1024)) >= 1024
        assert stream.tune("am", D("6070"), -4900, 4900) == D("-73.0")
        end = time.monotonic() + 2
        while server.freq_khz != 6070.0 and time.monotonic() < end:
            time.sleep(0.01)
        assert server.freq_khz == 6070.0 and server.mode == "am"
        assert len(_pcm(chunks, 1024)) >= 1024
        stop.set()
        chunks.close()
    finally:
        stream.close()
    assert server.wait_closed()
    assert server.connections == 1
