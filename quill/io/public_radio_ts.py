"""Bounded MPEG-TS demultiplexing for guarded HLS audio-only segments.

No general-purpose demuxer, subprocess, metadata parser or external protocol
is involved. A segment must be a complete 188-byte-packet MPEG transport
stream with single-program PAT, matching PMT, and one supported audio PID.
Only validated complete audio PES bodies are returned to the frame checker.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.io.public_radio_audio import PublicAudioError

TS_MIME = frozenset({"video/mp2t", "audio/mp2t"})
_PACKET = 188
_AAC = 0x0F
_MPEG_AUDIO = frozenset({0x03, 0x04})
_MAX_PACKETS = 12000


def _bad() -> PublicAudioError:
    return PublicAudioError(
        "This HLS transport stream does not contain supported complete, unencrypted audio packets."
    )


@dataclass(frozen=True, slots=True)
class Packet:
    pid: int
    start: bool
    counter: int
    data: bytes
    discontinuity: bool


def _packet(data: bytes) -> Packet:
    if len(data) != _PACKET or data[0] != 0x47 or data[1] & 0x80 or data[3] & 0xC0:
        raise _bad()
    pid = ((data[1] & 31) << 8) | data[2]
    start = bool(data[1] & 0x40)
    control = (data[3] >> 4) & 3
    counter = data[3] & 15
    if not control:
        raise _bad()
    pos = 4
    discontinuity = False
    if control & 2:
        length = data[pos]
        if length:
            discontinuity = bool(data[pos + 1] & 0x80)
        pos += 1 + length
        if pos > _PACKET:
            raise _bad()
    if control & 1:
        if pos >= _PACKET:
            raise _bad()
        return Packet(pid, start, counter, data[pos:], discontinuity)
    if pos != _PACKET:
        raise _bad()
    return Packet(pid, False, counter, b"", discontinuity)


def crc32_mpeg(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for value in data:
        crc ^= value << 24
        for _ in range(8):
            crc = ((crc << 1) ^ (0x04C11DB7 if crc & 0x80000000 else 0)) & 0xFFFFFFFF
    return crc


def _section(packet: Packet, table: int) -> bytes:
    # Audio-only PAT/PMT fits one packet. Fragmented or multi-section tables
    # are conservatively unsupported rather than guessed.
    payload = packet.data
    if not packet.start or not payload:
        raise _bad()
    pointer = payload[0]
    if pointer >= len(payload):
        raise _bad()
    if any(value != 0xFF for value in payload[1 : 1 + pointer]):
        raise _bad()
    data = payload[1 + pointer :]
    if len(data) < 8 or data[0] != table or data[1] & 0xF0 != 0xB0:
        raise _bad()
    length = ((data[1] & 15) << 8) | data[2]
    end = 3 + length
    if not 9 <= length <= 1021 or end > len(data) or any(value != 0xFF for value in data[end:]):
        raise _bad()
    section = data[:end]
    if not section[5] & 1 or section[6] or section[7] or crc32_mpeg(section):
        raise _bad()
    return section


def _pat(packet: Packet) -> tuple[int, int]:
    section = _section(packet, 0)
    entries = section[8:-4]
    if not entries or len(entries) % 4:
        raise _bad()
    programs = []
    for pos in range(0, len(entries), 4):
        entry = entries[pos : pos + 4]
        program = int.from_bytes(entry[:2], "big")
        if entry[2] & 0xE0 != 0xE0:
            raise _bad()
        pid = ((entry[2] & 31) << 8) | entry[3]
        if program:
            if not 32 <= pid < 8191:
                raise _bad()
            programs.append((program, pid))
    if len(programs) != 1:
        raise _bad()
    return programs[0]


def _pmt(packet: Packet, program: int) -> tuple[int, str]:
    section = _section(packet, 2)
    if len(section) < 16 or int.from_bytes(section[3:5], "big") != program:
        raise _bad()
    if section[8] & 0xE0 != 0xE0 or section[10] & 0xF0 != 0xF0:
        raise _bad()
    descriptors = ((section[10] & 15) << 8) | section[11]
    pos = 12 + descriptors
    end = len(section) - 4
    if pos >= end:
        raise _bad()
    tracks = []
    seen: set[int] = set()
    while pos < end:
        if end - pos < 5:
            raise _bad()
        kind = section[pos]
        if section[pos + 1] & 0xE0 != 0xE0 or section[pos + 3] & 0xF0 != 0xF0:
            raise _bad()
        pid = ((section[pos + 1] & 31) << 8) | section[pos + 2]
        descriptors = ((section[pos + 3] & 15) << 8) | section[pos + 4]
        pos += 5 + descriptors
        if pos > end or not 32 <= pid < 8191 or pid in seen:
            raise _bad()
        seen.add(pid)
        if kind == _AAC:
            tracks.append((pid, "aac"))
        elif kind in _MPEG_AUDIO:
            tracks.append((pid, "mp3"))
        elif kind != 0x15:
            # Video, private/encrypted audio, unknown stream type, LATM/fMP4:
            # this is not the one-audio-track subset.
            raise _bad()
    if len(tracks) != 1:
        raise _bad()
    return tracks[0]


def _pes(data: bytearray) -> bytes:
    if len(data) < 9 or data[:3] != b"\x00\x00\x01" or not 0xC0 <= data[3] <= 0xDF:
        raise _bad()
    length = int.from_bytes(data[4:6], "big")
    end = length + 6
    if not length or end > len(data) or any(value != 0xFF for value in data[end:]):
        raise _bad()
    if data[6] & 0xF0 != 0x80:
        raise _bad()
    pos = 9 + data[8]
    if pos >= end:
        raise _bad()
    return bytes(data[pos:end])


def demux(body: bytes) -> tuple[str, bytes]:
    """Extract complete audio PES payloads, not a container for native probing."""
    if not body or len(body) % _PACKET or len(body) // _PACKET > _MAX_PACKETS:
        raise _bad()
    program: tuple[int, int] | None = None
    track: tuple[int, str] | None = None
    pending = bytearray()
    extracted = bytearray()
    continuity: int | None = None
    for pos in range(0, len(body), _PACKET):
        packet = _packet(body[pos : pos + _PACKET])
        if packet.pid == 0 and packet.data:
            updated = _pat(packet)
            if program is not None and updated != program:
                raise _bad()
            program = updated
        elif program is not None and packet.pid == program[1] and packet.data:
            updated_track = _pmt(packet, program[0])
            if updated_track[0] == program[1] or (track is not None and updated_track != track):
                raise _bad()
            track = updated_track
        elif track is not None and packet.pid == track[0] and packet.data:
            # Require an uninterrupted audio payload. A discontinuity in the
            # middle of this segment cannot silently splice a different PES.
            if continuity is not None and (
                packet.discontinuity or packet.counter != (continuity + 1) % 16
            ):
                raise _bad()
            continuity = packet.counter
            if packet.start:
                if pending:
                    extracted.extend(_pes(pending))
                    pending.clear()
            elif not pending:
                raise _bad()
            pending.extend(packet.data)
    if track is None or not pending:
        raise _bad()
    extracted.extend(_pes(pending))
    return track[1], bytes(extracted)
