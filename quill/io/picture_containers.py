"""Put a picture's words into a TIFF or a WebP file without touching its pixels.

The sibling of :mod:`quill.io.picture_metadata` (JPEG and PNG), for the two
other kinds of picture QUILL writes a description into. Both splice metadata
into the file's own structure; neither decodes nor re-encodes an image, so
every page of a TIFF and every frame of an animated WebP is copied as it was.

* **TIFF**: a new first directory (IFD0) is written at the end of the file,
  holding every entry the old one had plus ``ImageDescription`` (ASCII, as the
  standard says), ``XPComment`` (UTF-16, Windows' Comments) and the XMP packet
  (tag 700). The header points at it; the old directory, and the image data
  every entry points to, stay where they were. BigTIFF is refused in words.
* **WebP**: an ``XMP `` chunk at the end, as the container specification
  places it, and the ``VP8X`` header's XMP flag set (a ``VP8X`` header is
  added, with the canvas size, to a simple WebP that has none).

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import struct
from collections.abc import Callable

from quill.io.picture_xmp import DescribedCopyError

__all__ = [
    "is_tiff",
    "is_webp",
    "tiff_xmp",
    "tiff_with_words",
    "webp_xmp",
    "webp_with_words",
]

_IMAGE_DESCRIPTION = 0x010E
_XMP_TAG = 700
_XP_COMMENT = 0x9C9C
_ASCII, _BYTE = 2, 1
_TYPE_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 6: 1, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4}


def is_tiff(data: bytes) -> bool:
    return data[:4] in (b"II*\x00", b"MM\x00*")


def is_webp(data: bytes) -> bool:
    return data[:4] == b"RIFF" and data[8:12] == b"WEBP"


# -- TIFF ------------------------------------------------------------------------- #


def _tiff_entries(data: bytes) -> tuple[str, int, list[bytes], int]:
    """The byte order, IFD0's offset, its 12-byte entries and its next-IFD offset."""
    if data[:4] in (b"II+\x00", b"MM\x00+"):
        raise DescribedCopyError(
            "That is a BigTIFF picture, which QUILL cannot write a description into yet."
        )
    if not is_tiff(data):
        raise DescribedCopyError("That file is not a TIFF picture.")
    order = "<" if data[:2] == b"II" else ">"
    (offset,) = struct.unpack(order + "I", data[4:8])
    if offset + 2 > len(data):
        raise DescribedCopyError("That TIFF picture is damaged: its first page cannot be found.")
    (count,) = struct.unpack(order + "H", data[offset : offset + 2])
    end = offset + 2 + 12 * count
    if end + 4 > len(data):
        raise DescribedCopyError("That TIFF picture is damaged: its first page is cut short.")
    entries = [data[offset + 2 + 12 * n : offset + 14 + 12 * n] for n in range(count)]
    (following,) = struct.unpack(order + "I", data[end : end + 4])
    return order, offset, entries, following


def tiff_xmp(data: bytes) -> bytes | None:
    """The XMP packet in a TIFF's first directory, if it has one."""
    try:
        order, _offset, entries, _next = _tiff_entries(data)
    except DescribedCopyError:
        return None
    for entry in entries:
        tag, kind, count = struct.unpack(order + "HHI", entry[:8])
        if tag == _XMP_TAG:
            size = count * _TYPE_SIZES.get(kind, 1)
            if size <= 4:
                return entry[8 : 8 + size]
            (where,) = struct.unpack(order + "I", entry[8:12])
            return data[where : where + size]
    return None


def tiff_with_words(
    data: bytes,
    packet: bytes,
    *,
    ascii_text: str = "",
    comment: str = "",
) -> bytes:
    """*data*, a TIFF, with *packet* as its XMP and, when given, the two Windows fields.

    The image data is never moved: the new directory and its values are added
    after everything that was there, so every offset the file holds still points
    where it did.
    """
    order, _offset, entries, following = _tiff_entries(data)
    ours = {_XMP_TAG: (_BYTE, packet)}
    if ascii_text:
        ours[_IMAGE_DESCRIPTION] = (_ASCII, ascii_text.encode("ascii") + b"\x00")
    if comment:
        ours[_XP_COMMENT] = (_BYTE, comment.encode("utf-16-le") + b"\x00\x00")
    if _XP_COMMENT not in ours:
        ours[_XP_COMMENT] = (0, b"")  # a stale comment would contradict the new words
    if _IMAGE_DESCRIPTION not in ours:
        ours[_IMAGE_DESCRIPTION] = (0, b"")
    kept = [e for e in entries if struct.unpack(order + "H", e[:2])[0] not in ours]
    out = bytearray(data)
    if len(out) % 2:
        out += b"\x00"
    added: list[bytes] = []
    for tag, (kind, value) in ours.items():
        if not kind:
            continue
        if len(value) <= 4:
            added.append(struct.pack(order + "HHI", tag, kind, len(value)) + value.ljust(4, b"\0"))
            continue
        where = len(out)
        out += value + (b"\x00" if len(value) % 2 else b"")
        added.append(struct.pack(order + "HHII", tag, kind, len(value), where))
    every = sorted([*kept, *added], key=lambda e: struct.unpack(order + "H", e[:2])[0])
    directory = len(out)
    out += struct.pack(order + "H", len(every)) + b"".join(every)
    out += struct.pack(order + "I", following)
    if len(out) > 0xFFFFFFFF:
        raise DescribedCopyError("That TIFF picture is too large to hold a description.")
    out[4:8] = struct.pack(order + "I", directory)
    return bytes(out)


# -- WebP ------------------------------------------------------------------------- #


def _webp_chunks(data: bytes) -> list[tuple[bytes, bytes]]:
    if not is_webp(data):
        raise DescribedCopyError("That file is not a WebP picture.")
    chunks: list[tuple[bytes, bytes]] = []
    position = 12
    while position + 8 <= len(data):
        kind = data[position : position + 4]
        (size,) = struct.unpack("<I", data[position + 4 : position + 8])
        body = data[position + 8 : position + 8 + size]
        if len(body) != size:
            raise DescribedCopyError("That WebP picture is damaged: a part of it is cut short.")
        chunks.append((kind, body))
        position += 8 + size + (size % 2)
    if not chunks:
        raise DescribedCopyError("That WebP picture has no image data.")
    return chunks


def webp_xmp(data: bytes) -> bytes | None:
    """The XMP packet in a WebP's ``XMP `` chunk, if it has one."""
    try:
        chunks = _webp_chunks(data)
    except DescribedCopyError:
        return None
    return next((body for kind, body in chunks if kind == b"XMP "), None)


def _chunk(kind: bytes, body: bytes) -> bytes:
    return kind + struct.pack("<I", len(body)) + body + (b"\x00" if len(body) % 2 else b"")


def webp_with_words(
    data: bytes, packet: bytes, *, canvas: Callable[[bytes], tuple[int, int, bool]]
) -> bytes:
    """*data*, a WebP, with *packet* as its XMP chunk.

    *canvas* gives the picture's width, height and whether it has transparency;
    it is only called for a simple WebP that needs a ``VP8X`` header made.
    """
    chunks = [(k, b) for k, b in _webp_chunks(data) if k != b"XMP "]
    if chunks[0][0] == b"VP8X":
        header = bytearray(chunks[0][1])
        header[0] |= 0x04
        chunks[0] = (b"VP8X", bytes(header))
    else:
        width, height, alpha = canvas(data)
        flags = 0x04 | (0x10 if alpha else 0)
        size = struct.pack("<I", width - 1)[:3] + struct.pack("<I", height - 1)[:3]
        chunks.insert(0, (b"VP8X", bytes([flags, 0, 0, 0]) + size))
    body = b"WEBP" + b"".join(_chunk(k, b) for k, b in chunks) + _chunk(b"XMP ", packet)
    return b"RIFF" + struct.pack("<I", len(body)) + body
