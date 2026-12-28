"""Clipman's formats and command line, read from Clipman's own source (Part 3).

Clipman stays its own app. Inkwell never writes into Clipman's history file
(Clipman saves its whole history at once, so anything written in between is
lost); everything here either **reads** a copy Clipman made, or builds the
command line that asks Clipman to do its own writing. Read from Clipman's
``Program.cs``, ``ClipDatabaseFile.cs``, ``ClipStore.cs``, ``Models.cs``,
``InstanceStateStore.cs`` and ``clipman-cli-spec.md`` section 5:

* ``clipman.exe --export <file>`` writes a snapshot of the history, using
  Clipman's own saved password if it has one, and refuses a file that already
  exists. The extension decides the container: ``.clipdb`` is ``CLIPDB1`` +
  gzip with no password and ``CLIPDB2`` (encrypted) with one; anything else is
  plain JSON whatever the password. **Answering the plan's question**: an
  encrypted history exports encrypted only to ``.clipdb``. Inkwell exports to
  ``.clipdb`` so a protected history is never put on disk readable, and asks
  for the password once when it meets ``CLIPDB2`` (:func:`parse_snapshot`'s
  *password*, never kept).
* ``clipman.exe <file>`` imports a supported text file (``.txt`` among them)
  as one entry; whether the history window then opens follows Clipman's own
  "Show history after Send To" setting.
* ``clipman.exe --import <file>`` merges a Clipman-format file (here plain
  JSON, :func:`import_document`) and opens the window.
* ``clipman.exe --add <text>`` adds text and always opens the window.
* ``--show``, ``--pause`` and ``--resume`` signal the running copy.
* ``%LOCALAPPDATA%\\Clipman\\running-instance.json`` names the running copy.
* Copying entries inside Clipman also puts ``Clipman.Entries.Json`` on the
  clipboard: a JSON list of entries, which a .NET Framework ``DataObject``
  stores as a serialised string (:func:`parse_entries_clipboard`).

If Clipman's format changes, only these readers are affected, and they fail
by saying so (:class:`ClipmanFormatError`), never by losing anything.

Pure and wx-free. No network.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.error_codes import CodedError

__all__ = [
    "CLIPBOARD_FORMAT",
    "ClipmanEntry",
    "ClipmanFormatError",
    "ClipmanInstance",
    "ClipmanPasswordRequiredError",
    "add_argv",
    "export_argv",
    "import_argv",
    "import_document",
    "parse_entries_clipboard",
    "parse_instance_state",
    "parse_snapshot",
    "send_file_argv",
    "signal_argv",
]

#: The registered clipboard format Clipman puts beside plain text.
CLIPBOARD_FORMAT = "Clipman.Entries.Json"

_COMPRESSED_MAGIC = b"CLIPDB1"
_ENCRYPTED_MAGIC = b"CLIPDB2"
_GZIP_MAGIC = b"\x1f\x8b"

#: A snapshot file is refused past this size, and its JSON past the second.
MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024
MAX_UNPACKED_BYTES = 256 * 1024 * 1024
#: Clipman's own ceiling on entries in one database.
MAX_ENTRIES = 100_000

#: ``--add`` puts the text on a command line, which Windows caps near 32,000
#: characters; past this, the text goes as a file instead.
MAX_ADD_CHARS = 8000

#: The .NET Framework serialised-object marker a ``DataObject`` writes first.
_SERIALIZED_OBJECT_ID = bytes.fromhex("96a79efd133b7043a67956106bb288fb")

_SIGNALS = frozenset({"--show", "--pause", "--resume"})


class ClipmanFormatError(CodedError):
    """A Clipman snapshot or clipboard payload is not in a shape Inkwell knows."""

    code = "QUILL-CORE-CLIPHIST-CLIPMAN-FORMAT"
    user_hint = "Nothing was changed in Clipman or in Inkwell."


class ClipmanPasswordRequiredError(CodedError):
    """The snapshot is protected with Clipman's history password."""

    code = "QUILL-CORE-CLIPHIST-CLIPMAN-PASSWORD"
    user_hint = "Enter Clipman's history password to read it. Inkwell does not keep it."


@dataclass(frozen=True, slots=True)
class ClipmanEntry:
    """One Clipman entry, as much of it as Inkwell uses."""

    entry_id: str
    text: str
    name: str = ""
    group: str = ""
    pinned: bool = False
    is_template: bool = False
    created_ms: int = 0
    last_used_ms: int = 0

    def __repr__(self) -> str:
        return f"ClipmanEntry(id={self.entry_id!r}, <{len(self.text)} characters>)"


@dataclass(frozen=True, slots=True)
class ClipmanInstance:
    """The running Clipman, from its discovery file."""

    executable: str
    process_id: int
    app_directory: str = ""


def _text(value: object) -> str:
    return value if isinstance(value, str) else ""


def _number(value: object) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return 0


def _gunzip(data: bytes) -> bytes:
    inflater = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = inflater.decompress(data, MAX_UNPACKED_BYTES + 1)
    except zlib.error as exc:
        raise ClipmanFormatError("The Clipman snapshot is damaged.") from exc
    if len(out) > MAX_UNPACKED_BYTES or inflater.unconsumed_tail:
        raise ClipmanFormatError("The Clipman snapshot unpacks to more than Clipman itself allows.")
    return out


def _check_encrypted(data: bytes) -> None:
    """The ``CLIPDB2`` container's shape (spec 5.2 steps 1-3), before any password."""
    ciphertext = data[40:-32]
    if len(data) < 88 or data[7] != 0x01 or not ciphertext or len(ciphertext) % 16:
        raise ClipmanFormatError("The encrypted Clipman snapshot is damaged.")


def _decrypt(data: bytes, password: str) -> bytes:
    """``CLIPDB2``: PBKDF2-SHA1 keys, HMAC-SHA256 checked first, then AES-256-CBC."""
    _check_encrypted(data)
    salt, iv = data[8:24], data[24:40]
    ciphertext, tag = data[40:-32], data[-32:]
    derived = hashlib.pbkdf2_hmac("sha1", password.encode("utf-8"), salt, 150_000, dklen=64)
    expected = hmac.new(derived[32:], data[:-32], hashlib.sha256).digest()
    if not hmac.compare_digest(expected, tag):
        raise ClipmanPasswordRequiredError(
            "That is not the Clipman history password, or the snapshot is damaged."
        )
    try:
        from cryptography.hazmat.primitives import padding  # noqa: PLC0415
        from cryptography.hazmat.primitives.ciphers import (  # noqa: PLC0415
            Cipher,
            algorithms,
            modes,
        )
    except ImportError as exc:  # pragma: no cover - cryptography is a dependency
        raise ClipmanFormatError("This build cannot read encrypted Clipman snapshots.") from exc
    decryptor = Cipher(algorithms.AES(derived[:32]), modes.CBC(iv)).decryptor()
    padded = decryptor.update(ciphertext) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    try:
        return _gunzip(unpadder.update(padded) + unpadder.finalize())
    except ValueError as exc:
        raise ClipmanFormatError("The encrypted Clipman snapshot is damaged.") from exc


def _entries_from(rows: object) -> list[ClipmanEntry]:
    if not isinstance(rows, list):
        raise ClipmanFormatError("The Clipman data has no list of entries.")
    if len(rows) > MAX_ENTRIES:
        raise ClipmanFormatError("The Clipman data has more entries than Clipman itself keeps.")
    entries: list[ClipmanEntry] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        text = _text(row.get("Text"))
        if not text:
            continue
        entries.append(
            ClipmanEntry(
                entry_id=_text(row.get("Id")),
                text=text,
                name=" ".join(_text(row.get("Name")).split()),
                group=_text(row.get("Group")),
                pinned=row.get("Pinned") is True,
                is_template=row.get("IsTemplate") is True,
                created_ms=_number(row.get("CreatedUnixMs")),
                last_used_ms=_number(row.get("LastUsedUnixMs")),
            )
        )
    return entries


def _json(data: bytes) -> object:
    try:
        return json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise ClipmanFormatError("The Clipman data is not readable JSON.") from exc


def parse_snapshot(data: bytes, *, password: str | None = None) -> list[ClipmanEntry]:
    """Every entry in a ``--export`` snapshot, in Clipman's order.

    Raises :class:`ClipmanPasswordRequiredError` for an encrypted snapshot
    when *password* is missing or wrong, and :class:`ClipmanFormatError` for
    anything else that is not a Clipman database.
    """
    if len(data) > MAX_SNAPSHOT_BYTES:
        raise ClipmanFormatError("The Clipman snapshot is larger than Inkwell reads.")
    if data.startswith(_ENCRYPTED_MAGIC):
        _check_encrypted(data)
        if not password:
            raise ClipmanPasswordRequiredError("Clipman's history is protected with a password.")
        raw = _decrypt(data, password)
    elif data.startswith(_COMPRESSED_MAGIC):
        raw = _gunzip(data[len(_COMPRESSED_MAGIC) :])
    elif data.startswith(_GZIP_MAGIC):
        raw = _gunzip(data)
    else:
        raw = data
    document = _json(raw)
    if not isinstance(document, dict) or "Entries" not in document:
        raise ClipmanFormatError("That is not a Clipman history snapshot.")
    return _entries_from(document["Entries"])


def _read_7bit_length(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    for shift_index in range(5):
        if offset >= len(data):
            raise ClipmanFormatError("The Clipman clipboard data is cut short.")
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << (7 * shift_index)
        if not byte & 0x80:
            return value, offset
    raise ClipmanFormatError("The Clipman clipboard data is not in a known shape.")


def _serialised_string(data: bytes) -> str:
    """The one string in a .NET BinaryFormatter stream (header, string record, end)."""
    # SerializedStreamHeader: record type 0, then four 32-bit numbers.
    if len(data) < 23 or data[0] != 0x00 or data[17] != 0x06:
        raise ClipmanFormatError("The Clipman clipboard data is not in a known shape.")
    length, start = _read_7bit_length(data, 22)
    end = start + length
    if end > len(data):
        raise ClipmanFormatError("The Clipman clipboard data is cut short.")
    try:
        return data[start:end].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ClipmanFormatError("The Clipman clipboard data is not readable text.") from exc


def parse_entries_clipboard(raw: bytes) -> list[ClipmanEntry]:
    """The entries in a ``Clipman.Entries.Json`` clipboard payload.

    Accepts the shape Clipman for Windows writes (the serialised-object marker
    and a serialised string) and, for other Clipman builds, the JSON as plain
    UTF-8 or UTF-16 text.
    """
    if len(raw) > MAX_SNAPSHOT_BYTES:
        raise ClipmanFormatError("The Clipman clipboard data is larger than Inkwell reads.")
    if raw.startswith(_SERIALIZED_OBJECT_ID):
        text = _serialised_string(raw[len(_SERIALIZED_OBJECT_ID) :])
    elif len(raw) >= 2 and raw[1] == 0 and raw[0] != 0:
        text = raw.decode("utf-16-le", errors="strict").rstrip("\x00")
    else:
        text = raw.rstrip(b"\x00").decode("utf-8-sig", errors="strict")
    try:
        document = json.loads(text)
    except ValueError as exc:
        raise ClipmanFormatError("The Clipman clipboard data is not readable JSON.") from exc
    return _entries_from(document)


def import_document(entries: Sequence[tuple[str, str]], *, group: str = "") -> bytes:
    """A Clipman-format JSON file of *entries* (``(text, name)``) for ``--import``.

    Clipman merges it through its own store, skipping text it already holds,
    so sending the same entries twice adds nothing twice.
    """
    import secrets
    import time

    now = int(time.time() * 1000)
    rows = [
        {
            "Id": secrets.token_hex(16),
            "Text": text,
            "Name": name,
            "Group": group,
            "SourceMachine": "",
            "CreatedUnixMs": now,
            "LastUsedUnixMs": now,
            "ModifiedUnixMs": now,
            "Pinned": False,
            "IsTemplate": False,
            "ManualOrder": 0,
        }
        for text, name in entries
        if text
    ]
    document = {"Version": 1, "UpdatedUnixMs": now, "Entries": rows, "DeletedEntries": []}
    return json.dumps(document, ensure_ascii=False).encode("utf-8")


def parse_instance_state(data: bytes) -> ClipmanInstance | None:
    """The running Clipman from ``running-instance.json``, or None."""
    try:
        document = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(document, dict):
        return None
    executable = _text(document.get("ExecutablePath"))
    process_id = _number(document.get("ProcessId"))
    if not executable or process_id <= 0:
        return None
    return ClipmanInstance(executable, process_id, _text(document.get("AppDirectory")))


def _exe(executable: str | Path) -> str:
    path = str(executable)
    if Path(path).name.lower() != "clipman.exe":
        raise ValueError("Only clipman.exe is started by the Clipman bridge.")
    return path


def signal_argv(executable: str | Path, verb: str) -> list[str]:
    """``--show``, ``--pause`` or ``--resume`` for the running Clipman."""
    if verb not in _SIGNALS:
        raise ValueError(f"Not a Clipman signal: {verb!r}")
    return [_exe(executable), verb]


def send_file_argv(executable: str | Path, file_path: str | Path) -> list[str]:
    """Import one text file as an entry (Clipman's own Send To route)."""
    return [_exe(executable), str(file_path)]


def import_argv(executable: str | Path, file_path: str | Path) -> list[str]:
    return [_exe(executable), "--import", str(file_path)]


def export_argv(executable: str | Path, file_path: str | Path) -> list[str]:
    return [_exe(executable), "--export", str(file_path)]


def add_argv(executable: str | Path, text: str) -> list[str]:
    """``--add <text>``; refused past :data:`MAX_ADD_CHARS` (send a file instead)."""
    if not text or len(text) > MAX_ADD_CHARS:
        raise ValueError("Text for --add must be between 1 and 8,000 characters.")
    return [_exe(executable), "--add", text]
