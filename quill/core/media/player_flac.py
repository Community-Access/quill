"""Rebase FLAC frame headers when copying an interior clip.

A native FLAC packet carries its original frame or sample number. Copying
that number makes direct seeks land on an earlier frame, even after fixing
STREAMINFO. RFC 9639 sections 9.1.5, 9.1.8 and 9.3 describe the integer and
checksums. Only framing changes: the encoded subframes are copied verbatim.
"""

from __future__ import annotations

import os
from pathlib import Path

from quill.core.media.ffmpeg_run import run_ffmpeg
from quill.core.speech.ffmpeg import find_ffprobe


def _entry(value: int, width: int, polynomial: int) -> int:
    n = value << (width - 8)
    mask = 1 << (width - 1)
    for _ in range(8):
        n = (n << 1) ^ (polynomial if n & mask else 0)
    return n & ((1 << width) - 1)


_CRC8 = tuple(_entry(i, 8, 0x07) for i in range(256))
_CRC16 = tuple(_entry(i, 16, 0x8005) for i in range(256))


def _header_check(data: bytes) -> int:
    crc = 0
    for value in data:
        crc = _CRC8[crc ^ value]
    return crc


def _checksum(data: bytes) -> int:
    crc = 0
    for value in data:
        crc = ((crc << 8) & 0xFFFF) ^ _CRC16[(crc >> 8) ^ value]
    return crc


def _encode(n: int) -> bytes:
    if not 0 <= n < 1 << 36:
        raise ValueError("FLAC position out of range.")
    if n < 128:
        return bytes([n])
    size = next(i for i in range(2, 8) if n < 1 << (5 * i + 1))
    code = bytearray(size)
    for j in range(size - 1, 0, -1):
        code[j] = 0x80 | (n & 63)
        n >>= 6
    code[0] = (256 - (1 << (8 - size))) | n
    return bytes(code)


def _layout(data: bytes) -> tuple[int, int, int]:
    """Return old position, first optional field and header checksum offset."""
    if len(data) < 9 or data[:2] not in (b"\xff\xf8", b"\xff\xf9"):
        raise OSError("Unrecognized FLAC frame.")
    lead = data[4]
    size = 1 if lead < 128 else 8 - (lead ^ 255).bit_length()
    if not 1 <= size <= 7 or (size == 7 and data[1] == 0xF8) or len(data) < size + 8:
        raise OSError("Invalid FLAC position.")
    number = lead if size == 1 else lead & ((1 << (7 - size)) - 1)
    for byte in data[5 : 4 + size]:
        number = (number << 6) | (byte & 63)
    if _encode(number) != data[4 : 4 + size]:
        raise OSError("Invalid FLAC frame numbering.")
    extra = 4 + size
    check = extra + {6: 1, 7: 2}.get(data[2] >> 4, 0) + {12: 1, 13: 2, 14: 2}.get(data[2] & 15, 0)
    if check >= len(data) - 2 or _header_check(data[:check]) != data[check] or _checksum(data):
        raise OSError("FLAC packet failed its checksum.")
    return number, extra, check


def _rebase(data: bytes, first: int, relative: int) -> bytes:
    number, extra, check = _layout(data)
    if number != first + relative:
        raise OSError("Missing or disordered FLAC frames.")
    header = data[:4] + _encode(relative) + data[extra:check]
    body = header + bytes([_header_check(header)]) + data[check + 1 : -2]
    return body + _checksum(body).to_bytes(2, "big")


def rebase_flac(path: Path) -> tuple[int, int]:
    """Return verified minimum and maximum packet lengths for STREAMINFO."""
    tool = find_ffprobe()
    if not tool:
        raise OSError("FLAC clips need FFprobe.")
    args = [
        tool,
        "-v",
        "error",
        "-protocol_whitelist",
        "file",
        "-f",
        "flac",
        "-show_entries",
        "packet=pos,size,duration",
        "-of",
        "compact=p=0:nk=0",
        str(path.absolute()),
    ]
    result = run_ffmpeg(args, timeout_seconds=600)
    if not result.ok or not result.stdout.strip():
        raise OSError("Could not verify FLAC frame positions.")
    work = path.with_suffix(".rebased")
    samples = 0
    smallest, largest = 1 << 24, 0
    first = 0
    variable = False
    with path.open("rb") as source, work.open("xb") as out:
        for index, line in enumerate(result.stdout.splitlines()):
            parts = dict(pair.split("=", 1) for pair in line.split("|") if "=" in pair)
            offset, size, duration = (int(parts[k]) for k in ("pos", "size", "duration"))
            if not 9 <= size < 1 << 24 or not 0 < duration <= 65535:
                raise OSError("Invalid FLAC block length.")
            if not index:
                if not 4 <= offset <= 16 * 1024 * 1024:
                    raise OSError("Invalid FLAC metadata size.")
                out.write(source.read(offset))
            if source.tell() != offset:
                raise OSError("The FLAC packet table is incomplete.")
            packet = source.read(size)
            if len(packet) != size:
                raise OSError("The FLAC clip is incomplete.")
            if not index:
                first = _layout(packet)[0]
                variable = bool(packet[1] & 1)
            if bool(packet[1] & 1) != variable:
                raise OSError("The FLAC blocking strategy changed.")
            rewritten = _rebase(packet, first, samples if variable else index)
            smallest = min(smallest, len(rewritten))
            largest = max(largest, len(rewritten))
            out.write(rewritten)
            samples += duration
        if source.read(1) or not samples:
            raise OSError("Could not verify all FLAC packets.")
    os.replace(work, path)
    return smallest, largest
