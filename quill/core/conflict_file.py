"""Read and write a conflicted file without changing anything the user did not.

Merge-conflict resolution used to read with ``errors="replace"`` and write with
``write_text(..., encoding="utf-8")``: every undecodable byte in the *whole*
file became U+FFFD, and Python's universal newlines plus Windows' ``\\r\\n``
write turned an LF file into CRLF -- so staging the "resolution" rewrote every
line, with no word to the person. Here the bytes round-trip: the line ending the
file used (and a UTF-8 BOM, if any) come back out, and a file that is not valid
UTF-8 is refused with a sentence rather than damaged.

A file with mixed endings is written with its dominant one; that is the one
case where lines other than the resolved hunks can change.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from quill.core.local_git import LocalGitError

__all__ = ["ConflictFile", "read_conflict_file", "write_conflict_file"]

_BOM = b"\xef\xbb\xbf"


@dataclass(frozen=True)
class ConflictFile:
    """A conflicted file's text (LF-normalised) and how to write it back."""

    text: str
    newline: str  # "\n" or "\r\n"
    bom: bool


def read_conflict_file(path: Path) -> ConflictFile:
    """Read *path* as strict UTF-8, remembering its line ending and BOM.

    Raises :class:`LocalGitError` (naming the file) when it is not UTF-8, and
    ``OSError`` when it cannot be read.
    """
    data = path.read_bytes()
    bom = data.startswith(_BOM)
    if bom:
        data = data[len(_BOM) :]
    try:
        raw = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise LocalGitError(
            f"{path.name} is not valid UTF-8, so QUILL will not rewrite it. "
            "Resolve this file in an editor that keeps its encoding."
        ) from exc
    crlf = raw.count("\r\n")
    lone_lf = raw.count("\n") - crlf
    newline = "\r\n" if crlf > lone_lf else "\n"
    return ConflictFile(raw.replace("\r\n", "\n"), newline, bom)


def write_conflict_file(path: Path, text: str, original: ConflictFile) -> None:
    """Write *text* back with *original*'s line ending and BOM, atomically."""
    body = text.replace("\n", original.newline).encode("utf-8")
    if original.bom:
        body = _BOM + body
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        temp.write_bytes(body)
        try:
            shutil.copymode(path, temp)
        except OSError:
            pass
        os.replace(temp, path)
    finally:
        try:
            temp.unlink()
        except OSError:
            pass
