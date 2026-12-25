"""What a Windows binary *is*, whether or not somebody has signed it since.

A pinned SHA-256 of a whole file stops being true the moment a release build
Authenticode-signs that file: signing fills in the header checksum, points the
Certificate Table at the new signature and appends it. Those are exactly the
bytes Authenticode itself leaves out of the hash it signs, so leaving the same
bytes out here gives one identity for the DLL as its maker published it and for
the copy a signed QUILL build ships -- and a different one for any file whose
code or data was changed.

Used where QUILL loads a third-party DLL into its own process and has to know
it is the one it installed (:mod:`quill.core.math.mathcat_engine`). A file that
is not a PE image at all is identified by its plain SHA-256.

wx-free, strict-typed.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

_PE32_PLUS = 0x20B
_CHECKSUM_OFFSET = 64  # in the optional header, PE32 and PE32+ alike
_SECURITY_INDEX = 4  # IMAGE_DIRECTORY_ENTRY_SECURITY
_ALIGNMENT = 8  # a signature is appended on an 8-byte boundary


def _u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise ValueError("truncated PE header")
    return int.from_bytes(data[offset : offset + 4], "little")


def _signature_free(data: bytes) -> bytes:
    """*data* with the three things signing changes taken out, or ValueError."""
    if data[:2] != b"MZ":
        raise ValueError("not a PE image")
    pe = _u32(data, 0x3C)
    if data[pe : pe + 4] != b"PE\x00\x00":
        raise ValueError("not a PE image")
    optional = pe + 24  # the PE signature (4) and the COFF header (20)
    if optional + 2 > len(data):
        raise ValueError("truncated PE header")
    magic = int.from_bytes(data[optional : optional + 2], "little")
    directories = optional + (112 if magic == _PE32_PLUS else 96)
    count = _u32(data, directories - 4)
    image = bytearray(data)
    image[optional + _CHECKSUM_OFFSET : optional + _CHECKSUM_OFFSET + 4] = b"\x00" * 4
    if count <= _SECURITY_INDEX:
        return bytes(image)
    entry = directories + _SECURITY_INDEX * 8
    start, size = _u32(data, entry), _u32(data, entry + 4)
    image[entry : entry + 8] = b"\x00" * 8
    if start and size:
        # The Certificate Table's "address" is a file offset. It must lie
        # inside the file, after the headers; anything else is a file somebody
        # built to confuse this, and it is hashed whole so it matches nothing.
        if start < entry + 8 or start + size > len(data):
            raise ValueError("certificate table outside the file")
        del image[start : start + size]
    return bytes(image)


def content_sha256_of(data: bytes) -> str:
    """The identity of *data*: its SHA-256 with any Authenticode signature left out."""
    try:
        image = _signature_free(data)
    except ValueError:
        return hashlib.sha256(data).hexdigest()
    # Signing pads the file to an 8-byte boundary before appending, and that
    # padding is then part of the signed file: count it for an unsigned one too.
    image += b"\x00" * (-len(image) % _ALIGNMENT)
    return hashlib.sha256(image).hexdigest()


def content_sha256(path: Path) -> str:
    """:func:`content_sha256_of` the file at *path*. Raises ``OSError`` if unreadable."""
    return content_sha256_of(Path(path).read_bytes())
