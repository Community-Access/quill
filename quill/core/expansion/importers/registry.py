"""Which importers exist, what each is called, and which one a file needs.

:data:`IMPORTERS` is the list a File > Import menu is built from, in the order
it should read. Every row says plainly what it is: ``supported`` (choose a
file), ``adapter`` (no file; the app asks another program, as with Word's
AutoCorrect), or ``needs_sample`` -- a program whose export format is not
publicly documented, which Inkwell does not guess at. Those rows exist so the
menu can say "needs a sample file" instead of pretending the program does not
exist, and :attr:`ImporterInfo.sample_note` says what would unblock it.

:func:`detect` picks the importer for a file from its name and, when the name
is not enough (``.json`` is three different formats), its content.
:func:`import_file` reads a file within :data:`MAX_FILE_BYTES` and runs it.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.expansion.importers import autohotkey, beeftext, clipman, espanso, raycast
from quill.core.expansion.importers._text import check_size, decode_text, load_json, too_large
from quill.core.expansion.importers.model import (
    MAX_FILE_BYTES,
    ImportRefusedError,
    ImportReport,
)

Parser = Callable[..., ImportReport]

SUPPORTED = "supported"
ADAPTER = "adapter"
NEEDS_SAMPLE = "needs_sample"

_SAMPLE_NOTE = (
    "This program's export format is not publicly documented. Inkwell can learn "
    "it from a sample export containing a few entries of each kind you use."
)


@dataclass(frozen=True, slots=True)
class ImporterInfo:
    key: str
    #: The program's name as a menu would show it.
    name: str
    #: What to choose, in words: "Espanso match file (.yml)".
    file_description: str
    extensions: tuple[str, ...] = ()
    status: str = SUPPORTED
    parse: Parser | None = None
    sample_note: str = ""

    @property
    def available(self) -> bool:
        return self.status == SUPPORTED and self.parse is not None

    def menu_label(self) -> str:
        if self.status == NEEDS_SAMPLE:
            return f"{self.name} (needs a sample file)"
        return self.name


IMPORTERS: tuple[ImporterInfo, ...] = (
    ImporterInfo(
        "espanso",
        "Espanso",
        "Espanso match file (.yml)",
        (".yml", ".yaml"),
        parse=espanso.parse,
    ),
    ImporterInfo(
        "autohotkey",
        "AutoHotkey",
        "AutoHotkey script with hotstrings (.ahk)",
        (".ahk", ".ah2"),
        parse=autohotkey.parse,
    ),
    ImporterInfo(
        "beeftext",
        "Beeftext",
        "Beeftext backup or combo list (.json)",
        (".json",),
        parse=beeftext.parse,
    ),
    ImporterInfo(
        "raycast",
        "Raycast",
        "Raycast snippet export (.json)",
        (".json",),
        parse=raycast.parse,
    ),
    ImporterInfo(
        "clipman",
        "Clipman",
        "Clipman export (.clipdb or .json)",
        (".clipdb", ".json"),
        parse=clipman.parse,
    ),
    ImporterInfo(
        "word_autocorrect",
        "Microsoft Word AutoCorrect",
        "Asks Microsoft Word for its AutoCorrect list",
        status=ADAPTER,
    ),
    *(
        ImporterInfo(key, name, f"{name} export", status=NEEDS_SAMPLE, sample_note=_SAMPLE_NOTE)
        for key, name in (
            ("phraseexpress", "PhraseExpress"),
            ("atext", "aText"),
            ("typinator", "Typinator"),
            ("breevy", "Breevy"),
            ("alfred", "Alfred"),
        )
    ),
)

_BY_KEY = {info.key: info for info in IMPORTERS}


def importer(key: str) -> ImporterInfo:
    """The importer called *key*; ``KeyError`` when there is none."""
    return _BY_KEY[key]


def menu_entries() -> list[ImporterInfo]:
    """Every importer in menu order, file importers first."""
    return list(IMPORTERS)


def _sniff_json(data: bytes, source_name: str) -> ImporterInfo | None:
    try:
        text, _warning = decode_text(data, source_name)
        document = load_json(text, source_name)
    except ImportRefusedError:
        return None
    if beeftext.looks_like(document):
        return _BY_KEY["beeftext"]
    if clipman.looks_like(document):
        return _BY_KEY["clipman"]
    if raycast.looks_like(document):
        return _BY_KEY["raycast"]
    return None


def detect(source_name: str, data: bytes) -> ImporterInfo | None:
    """The importer for a file called *source_name* holding *data*, if any."""
    check_size(data, source_name)
    suffix = Path(source_name).suffix.lower()
    if suffix in {".yml", ".yaml"}:
        return _BY_KEY["espanso"]
    if suffix in {".ahk", ".ah2"}:
        return _BY_KEY["autohotkey"]
    if suffix == ".clipdb" or data.startswith((b"CLIPDB1", b"CLIPDB2", b"\x1f\x8b")):
        return _BY_KEY["clipman"]
    if suffix == ".json":
        return _sniff_json(data, source_name)
    # No telling extension: look at the content.
    stripped = data.lstrip(b"\xef\xbb\xbf \t\r\n")
    if stripped.startswith((b"{", b"[")):
        return _sniff_json(data, source_name)
    try:
        text, _warning = decode_text(data, source_name)
    except ImportRefusedError:
        return None
    if espanso.looks_like(text):
        return _BY_KEY["espanso"]
    if autohotkey.looks_like(text):
        return _BY_KEY["autohotkey"]
    return None


def import_bytes(source_name: str, data: bytes, *, key: str | None = None) -> ImportReport:
    """Run the importer *key* (or the detected one) over *data*."""
    check_size(data, source_name)
    info = importer(key) if key else detect(source_name, data)
    if info is None:
        raise ImportRefusedError(
            f"Inkwell does not recognise {source_name} as a library it can import."
        )
    if not info.available or info.parse is None:
        reason = info.sample_note or "it is not imported from a file"
        raise ImportRefusedError(f"{info.name} cannot be imported from a file yet: {reason}")
    return info.parse(data, source_name=source_name)


def read_capped(path: Path) -> bytes:
    """The bytes of *path*, refused before reading when it is too large."""
    try:
        size = os.stat(path).st_size
    except OSError as exc:
        raise ImportRefusedError(f"{path.name} could not be opened: {exc.strerror}.") from exc
    if size > MAX_FILE_BYTES:
        raise too_large(path.name)
    try:
        with open(path, "rb") as handle:
            data = handle.read(MAX_FILE_BYTES + 1)
    except OSError as exc:
        raise ImportRefusedError(f"{path.name} could not be read: {exc.strerror}.") from exc
    check_size(data, path.name)
    return data


def import_file(path: Path, *, key: str | None = None) -> ImportReport:
    """Read *path* (never more than :data:`MAX_FILE_BYTES`) and import it."""
    return import_bytes(path.name, read_capped(path), key=key)
