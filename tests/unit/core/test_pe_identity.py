"""A binary's identity is the same signed or unsigned, and changes with its content."""

from __future__ import annotations

import hashlib
import struct

from quill.core.pe_identity import content_sha256, content_sha256_of


def _image(body: bytes = b"\x90" * 257) -> bytes:
    """A minimal PE32+ image: DOS stub, headers with 16 data directories, a body."""
    dos = b"MZ" + b"\x00" * 58 + struct.pack("<I", 64)
    optional = bytearray(240)
    optional[0:2] = struct.pack("<H", 0x20B)
    optional[108:112] = struct.pack("<I", 16)  # NumberOfRvaAndSizes
    return dos + b"PE\x00\x00" + b"\x00" * 20 + bytes(optional) + body


def _signed(image: bytes, signature: bytes = b"\x30\x82" + b"\x5a" * 510) -> bytes:
    """What signing does: pad to 8, set the checksum, point at and append a signature."""
    data = bytearray(image + b"\x00" * (-len(image) % 8))
    optional = 64 + 24
    data[optional + 64 : optional + 68] = b"\x12\x34\x56\x78"
    entry = optional + 112 + 4 * 8
    data[entry : entry + 8] = struct.pack("<II", len(data), len(signature))
    return bytes(data) + signature


def test_signing_a_binary_does_not_change_what_it_is() -> None:
    image = _image()
    assert content_sha256_of(_signed(image)) == content_sha256_of(image)
    assert content_sha256_of(_signed(image, b"\x01" * 64)) == content_sha256_of(image)


def test_changing_the_code_changes_it_signed_or_not() -> None:
    image = _image()
    patched = bytearray(image)
    patched[-10] ^= 0xFF
    assert content_sha256_of(bytes(patched)) != content_sha256_of(image)
    assert content_sha256_of(_signed(bytes(patched))) != content_sha256_of(image)
    # Code appended after the signature is not hidden by it.
    assert content_sha256_of(_signed(image) + b"\xcc" * 8) != content_sha256_of(image)


def test_a_signature_pointer_outside_the_file_matches_nothing_trusted() -> None:
    image = bytearray(_image())
    entry = 64 + 24 + 112 + 4 * 8
    image[entry : entry + 8] = struct.pack("<II", len(image) + 4096, 512)
    assert content_sha256_of(bytes(image)) == hashlib.sha256(bytes(image)).hexdigest()
    assert content_sha256_of(bytes(image)) != content_sha256_of(_image())


def test_a_file_that_is_not_a_binary_is_its_plain_hash(tmp_path) -> None:
    path = tmp_path / "notes.txt"
    path.write_bytes(b"not a real dll")
    assert content_sha256(path) == hashlib.sha256(b"not a real dll").hexdigest()
    assert content_sha256_of(b"MZ") == hashlib.sha256(b"MZ").hexdigest()
