"""Synthetic MPEG-TS packets; no ffmpeg program or network is used by tests."""

from __future__ import annotations

import io
import threading

import pytest

from quill.io.public_radio_audio import PublicAudioError, open_audio
from quill.io.public_radio_ts import crc32_mpeg, demux

AAC = b"\xff\xf1\x50\x80\x02\x9f\xfc" + bytes(13)
MP3 = b"\xff\xfb\x90\x00" + bytes(413)
PMT = 0x1000
AUDIO = 0x100
META = 0x101
BASE = "https://radio.example.org/live/index.m3u8"
SEGMENT = "https://radio.example.org/live/audio.ts"


def packet(pid, start, counter, payload):
    assert len(payload) <= 184
    header = bytes([0x47, (0x40 if start else 0) | (pid >> 8), pid & 255, 0x30 | counter])
    if len(payload) == 184:
        return header[:3] + bytes([0x10 | counter]) + payload
    remaining = 183 - len(payload)
    adaptation = bytes([remaining]) + (b"\x00" + b"\xff" * (remaining - 1) if remaining else b"")
    return header + adaptation + payload


def section(table, data):
    length = len(data) + 4
    encoded = bytes([table, 0xB0 | (length >> 8), length & 255]) + data
    return encoded + crc32_mpeg(encoded).to_bytes(4, "big")


def program(kind=0x0F, *, meta=False):
    pat = section(0, b"\x00\x01\xc1\x00\x00\x00\x01\xf0\x00")
    pmt = b"\x00\x01\xc1\x00\x00\xe1\x00\xf0\x00" + bytes([kind, 0xE1, 0x00, 0xF0, 0])
    if meta:
        pmt += b"\x15\xe1\x01\xf0\x00"
    return packet(0, True, 0, b"\x00" + pat) + packet(PMT, True, 0, b"\x00" + section(2, pmt))


def pes(data, *, first_counter=0):
    header = b"\x00\x00\x01\xc0" + (len(data) + 3).to_bytes(2, "big") + b"\x80\x00\x00"
    content = header + data
    packets = []
    for index in range(0, len(content), 184):
        packets.append(
            packet(
                AUDIO, index == 0, (first_counter + index // 184) % 16, content[index : index + 184]
            )
        )
    return b"".join(packets)


@pytest.mark.parametrize(("kind", "frame", "name"), [(0x0F, AAC, "aac"), (0x03, MP3, "mp3")])
def test_audio_pes_demux_and_metadata_never_forwarded(kind, frame, name):
    metadata = b"#EXTM3U\nhttp://127.0.0.1/secret"
    stream = program(kind, meta=True) + packet(META, True, 0, metadata) + pes(frame * 3)
    actual, payload = demux(stream)
    assert actual == name and payload == frame * 3 and metadata not in payload


class Reply(io.BytesIO):
    status = 200

    def __init__(self, data, kind):
        super().__init__(data)
        self.headers = {"Content-Type": kind}


def hls_payload(stream):
    calls = []
    resources = {
        BASE: Reply(
            b"#EXTM3U\n#EXT-X-TARGETDURATION:6\n#EXTINF:6,\naudio.ts\n#EXT-X-ENDLIST\n",
            "application/vnd.apple.mpegurl",
        ),
        SEGMENT: Reply(stream, "video/mp2t"),
    }

    def open_one(request, **kw):
        assert kw["require_pinned"]
        calls.append(request.full_url)
        return resources[request.full_url]

    return open_audio(BASE, threading.Event(), opener=open_one), calls


def test_hls_transport_delivers_only_extracted_frames():
    secret = b"#EXTM3U\nhttp://127.0.0.1/redirection"
    context, calls = hls_payload(program(meta=True) + packet(META, True, 0, secret) + pes(AAC * 2))
    with context as (kind, frames):
        payload = b"".join(frames)
        assert kind == "aac" and payload == AAC * 2
        assert secret not in payload
    assert calls == [BASE, SEGMENT]


@pytest.mark.parametrize(
    "stream",
    [
        program(0x1B) + pes(AAC * 2),
        program() + pes(b"#EXTM3U\nhttp://127.0.0.1/secret"),
        program() + pes(AAC * 2 + b"#EXTM3U\nhttp://127.0.0.1/secret"),
        program() + pes(AAC * 2)[:-1],
    ],
)
def test_invalid_or_non_audio_ts_never_reaches_decoder(stream):
    context, calls = hls_payload(stream)
    with pytest.raises(PublicAudioError):
        with context:
            pytest.fail("malformed or non-audio TS reached decoder")
    assert calls == [BASE, SEGMENT]


def test_corrupt_tables_scrambling_and_continuity_gap_are_rejected():
    original = program(0x03) + pes(MP3 * 3)
    corrupt = bytearray(original)
    corrupt[187] ^= 1  # PAT CRC
    with pytest.raises(PublicAudioError):
        demux(bytes(corrupt))
    corrupt = bytearray(original)
    corrupt[2 * 188 + 3] |= 0x80  # transport scrambling
    with pytest.raises(PublicAudioError):
        demux(bytes(corrupt))
    corrupt = bytearray(original)
    corrupt[3 * 188 + 3] ^= 0x02  # audio continuity gap
    with pytest.raises(PublicAudioError):
        demux(bytes(corrupt))
