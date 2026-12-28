"""Clipman's snapshot formats, its clipboard format, discovery file and command line."""

from __future__ import annotations

import gzip
import hashlib
import hmac
import json
import os

import pytest

from quill.core.clipboard_history import clipman
from quill.core.clipboard_history.clipman import (
    ClipmanFormatError,
    ClipmanPasswordRequiredError,
    parse_entries_clipboard,
    parse_snapshot,
)

DATABASE = {
    "Version": 1,
    "UpdatedUnixMs": 1,
    "Entries": [
        {
            "Id": "a" * 32,
            "Text": "Kind regards, Sam",
            "Name": "Sign-off",
            "Group": "Mail",
            "Pinned": True,
            "IsTemplate": False,
            "CreatedUnixMs": 10,
            "LastUsedUnixMs": 20,
            "RichText": None,
        },
        {"Id": "b" * 32, "Text": "", "Name": "empty is skipped"},
        {"Id": "c" * 32, "Text": "plain history"},
        "not an entry",
    ],
    "DeletedEntries": [],
}
RAW = json.dumps(DATABASE).encode("utf-8")


def _clipdb2(plain_json: bytes, password: str) -> bytes:
    """Clipman's CLIPDB2 container, built from clipman-cli-spec.md section 5.3."""
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

    salt, iv = os.urandom(16), os.urandom(16)
    derived = hashlib.pbkdf2_hmac("sha1", password.encode("utf-8"), salt, 150_000, dklen=64)
    padder = padding.PKCS7(128).padder()
    padded = padder.update(gzip.compress(plain_json)) + padder.finalize()
    encryptor = Cipher(algorithms.AES(derived[:32]), modes.CBC(iv)).encryptor()
    body = b"CLIPDB2" + b"\x01" + salt + iv + encryptor.update(padded) + encryptor.finalize()
    return body + hmac.new(derived[32:], body, hashlib.sha256).digest()


def _check(entries: list[clipman.ClipmanEntry]) -> None:
    assert [e.text for e in entries] == ["Kind regards, Sam", "plain history"]
    first = entries[0]
    assert (first.name, first.group, first.pinned, first.created_ms) == (
        "Sign-off",
        "Mail",
        True,
        10,
    )


@pytest.mark.parametrize(
    "data",
    [RAW, b"\xef\xbb\xbf" + RAW, b"CLIPDB1" + gzip.compress(RAW), gzip.compress(RAW)],
    ids=["json", "json-bom", "clipdb1", "bare-gzip"],
)
def test_every_unencrypted_snapshot_shape(data: bytes) -> None:
    _check(parse_snapshot(data))


def test_an_encrypted_snapshot_needs_the_password_once() -> None:
    data = _clipdb2(RAW, "correct horse")
    with pytest.raises(ClipmanPasswordRequiredError):
        parse_snapshot(data)
    with pytest.raises(ClipmanPasswordRequiredError):
        parse_snapshot(data, password="wrong")
    _check(parse_snapshot(data, password="correct horse"))


@pytest.mark.parametrize(
    "data",
    [
        b"not json",
        b'{"Version": 1}',
        b"CLIPDB1notgzip",
        b"CLIPDB2\x01short",
        json.dumps([1]).encode(),
    ],
)
def test_unknown_shapes_fail_by_saying_so(data: bytes) -> None:
    with pytest.raises(ClipmanFormatError):
        parse_snapshot(data)


def test_size_caps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(clipman, "MAX_SNAPSHOT_BYTES", 10)
    with pytest.raises(ClipmanFormatError):
        parse_snapshot(RAW)
    monkeypatch.setattr(clipman, "MAX_SNAPSHOT_BYTES", 10**9)
    monkeypatch.setattr(clipman, "MAX_UNPACKED_BYTES", 50)
    with pytest.raises(ClipmanFormatError):
        parse_snapshot(gzip.compress(RAW))
    monkeypatch.setattr(clipman, "MAX_ENTRIES", 1)
    with pytest.raises(ClipmanFormatError):
        parse_snapshot(RAW)


def _binary_formatter_string(text: str) -> bytes:
    """What a .NET Framework DataObject stores for SetData(customFormat, string)."""
    payload = text.encode("utf-8")
    length = len(payload)
    prefix = bytearray()
    while True:
        byte = length & 0x7F
        length >>= 7
        prefix.append(byte | (0x80 if length else 0))
        if not length:
            break
    header = b"\x00" + (1).to_bytes(4, "little") + (-1).to_bytes(4, "little", signed=True)
    header += (1).to_bytes(4, "little") + (0).to_bytes(4, "little")
    record = b"\x06" + (1).to_bytes(4, "little") + bytes(prefix) + payload
    guid = bytes.fromhex("96a79efd133b7043a67956106bb288fb")
    return guid + header + record + b"\x0b"


def test_the_clipboard_format_as_clipman_for_windows_writes_it() -> None:
    entries = [{"Id": "1", "Text": "x" * 300, "Name": "Long one", "Group": "G", "Pinned": False}]
    raw = _binary_formatter_string(json.dumps(entries)) + b"\x00" * 7  # HGLOBAL slack
    (entry,) = parse_entries_clipboard(raw)
    assert entry.text == "x" * 300 and entry.name == "Long one" and entry.group == "G"


def test_the_clipboard_format_as_plain_text() -> None:
    entries = json.dumps([{"Id": "1", "Text": "hi"}])
    assert parse_entries_clipboard(entries.encode("utf-8"))[0].text == "hi"
    assert parse_entries_clipboard(entries.encode("utf-16-le") + b"\x00\x00")[0].text == "hi"


@pytest.mark.parametrize("raw", [b"", b"\x96\xa7\x9e\xfd" + b"\x00" * 30, b"[broken"])
def test_a_bad_clipboard_payload_fails_by_saying_so(raw: bytes) -> None:
    guid = bytes.fromhex("96a79efd133b7043a67956106bb288fb")
    with pytest.raises(ClipmanFormatError):
        parse_entries_clipboard(guid + raw if raw.startswith(b"\x96") else raw)


def test_import_document_is_a_clipman_database_clipman_can_merge() -> None:
    data = clipman.import_document(
        [("first", "One"), ("", "dropped"), ("second", "")], group="Inkwell"
    )
    document = json.loads(data)
    assert document["Version"] == 1 and document["DeletedEntries"] == []
    assert all(len(row["Id"]) == 32 for row in document["Entries"])
    entries = parse_snapshot(data)
    assert [(e.text, e.name, e.group) for e in entries] == [
        ("first", "One", "Inkwell"),
        ("second", "", "Inkwell"),
    ]


def test_the_discovery_file() -> None:
    good = json.dumps({
        "Schema": 1,
        "AppDirectory": "C:\\Clipman",
        "ExecutablePath": "C:\\Clipman\\clipman.exe",
        "ProcessId": 42,
    }).encode()
    instance = clipman.parse_instance_state(good)
    assert instance is not None and instance.process_id == 42
    assert clipman.parse_instance_state(b"{}") is None
    assert clipman.parse_instance_state(b"junk") is None


def test_the_command_line_only_ever_starts_clipman() -> None:
    exe = "C:\\Tools\\Clipman\\clipman.exe"
    assert clipman.export_argv(exe, "C:\\t\\s.clipdb") == [exe, "--export", "C:\\t\\s.clipdb"]
    assert clipman.import_argv(exe, "f.json") == [exe, "--import", "f.json"]
    assert clipman.send_file_argv(exe, "f.txt") == [exe, "f.txt"]
    assert clipman.add_argv(exe, "hi there") == [exe, "--add", "hi there"]
    assert clipman.signal_argv(exe, "--pause") == [exe, "--pause"]
    with pytest.raises(ValueError):
        clipman.signal_argv(exe, "--import-replace")
    with pytest.raises(ValueError):
        clipman.export_argv("C:\\Windows\\System32\\cmd.exe", "x")
    with pytest.raises(ValueError):
        clipman.add_argv(exe, "x" * (clipman.MAX_ADD_CHARS + 1))
