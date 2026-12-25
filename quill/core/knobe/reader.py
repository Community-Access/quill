"""Opening a ``.knobe.md`` for reading: the half both editors share (#4155).

A KNOBE file is opened **read-only, showing only its Markdown body**. The
frontmatter and the Base64 metadata block stay out of the reading flow, and the
bytes on disk are never rewritten by an editor: a file saved back as edited text
would keep a seal that no longer describes it. What each editor adds is only
its own window; the result, the words and the refusals all come from here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from quill.core.knobe.describe import integrity_sentence
from quill.core.knobe.verify import MAX_FILE_BYTES, KnobeReport, inspect_bytes

__all__ = [
    "COPY_OPENED",
    "NOT_A_KNOBE",
    "ORIGINAL_NOT_TEXT",
    "ORIGINAL_OPENED",
    "PROVENANCE_TITLE",
    "KnobeOpened",
    "open_note",
    "read_knobe",
    "save_refusal",
    "target_refusal",
]

PROVENANCE_TITLE = "Document Provenance"

#: Said when the command is run on anything else, rather than a disabled row a
#: listener has to wonder about.
NOT_A_KNOBE = (
    "This document is not a KNOBE file. Document Provenance works on a file whose "
    "name ends in .knobe.md."
)
COPY_OPENED = (
    "Opened the document text as a new untitled document. It is a copy with no "
    "KNOBE metadata, so nothing about it is verified."
)
ORIGINAL_OPENED = (
    "Opened the whole file as a new untitled document: the frontmatter, the text "
    "and the metadata block, exactly as they are stored."
)
ORIGINAL_NOT_TEXT = "The file is not UTF-8 text, so the original cannot be shown."


@dataclass(frozen=True, slots=True)
class KnobeOpened:
    """One ``.knobe.md`` read from disk: its report and what an editor shows."""

    report: KnobeReport
    #: The Markdown body when it is unambiguous; otherwise the whole file, so a
    #: reader is never shown less than is there (several blocks, no block).
    text: str
    #: Whether ``text`` is the whole file rather than the body alone.
    whole_file: bool
    note: str


def open_note(report: KnobeReport, *, whole_file: bool) -> str:
    """What is said once as the file opens: the result, then what was opened."""
    shown = (
        "The whole file is shown, read-only."
        if whole_file
        else "The document text is shown, read-only."
    )
    return f"{integrity_sentence(report)} {shown} Document Provenance has the details."


def read_knobe(path: Path) -> KnobeOpened:
    """Read and verify *path*. ``OSError`` only when it cannot be read at all.

    One byte past the limit is read at most, so an enormous file named
    ``.knobe.md`` costs a bounded read and is reported, not loaded.
    """
    with Path(path).open("rb") as handle:
        data = handle.read(MAX_FILE_BYTES + 1)
    report = inspect_bytes(data)
    if report.body_text is not None:
        text, whole = report.body_text, False
    else:
        text, whole = report.original_text or "", True
    return KnobeOpened(
        report=report, text=text, whole_file=whole, note=open_note(report, whole_file=whole)
    )


def save_refusal(name: str) -> str:
    """Why Save went to Save As for an opened KNOBE file, in either editor."""
    return (
        f"{name} is a KNOBE file, and its metadata describes the text exactly as it was "
        "sealed. Saving over it would leave that seal describing different text, so the "
        "file is never changed here. Choose a new name to save your text as an ordinary "
        "document"
    )


def target_refusal(app_name: str) -> str:
    """Why a Save As name ending ``.knobe.md`` is refused."""
    return (
        f"{app_name} does not save ordinary text under a .knobe.md name: the file would "
        "claim to be a KNOBE and carry no metadata. Choose a name ending in .md instead."
    )
