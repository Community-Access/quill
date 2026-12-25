"""Document reading for the editor's open flow.

This module centralizes how a path is turned into a :class:`Document` when the
user opens a file. It is deliberately wx-free so the heavy office and PDF reads
can run on a worker thread (PERF-12) without touching the UI toolkit.

The single public entry point, :func:`read_open_document`, returns the loaded
document together with any parsed EPUB book so the caller can install both on the
UI thread.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.document import Document
from quill.core.error_codes import CodedError
from quill.core.knobe import is_knobe_path, read_knobe
from quill.io.mobi_open import MOBI_SUFFIXES
from quill.io.text import read_text_document


class DocumentUnavailableError(CodedError):
    """The file the user asked to open is not there, or cannot be read.

    A OneDrive placeholder whose contents were never downloaded, a file deleted
    since it was added to Recent, a disconnected network drive: all three end in
    a bare ``FileNotFoundError`` (or ``PermissionError``) escaping the read and
    reaching the crash handler, which is how #1423 was reported -- QUILL showed
    a crash report for a file that was simply gone. Raised here, at the single
    funnel every open path goes through, so the message can say what happened in
    a sentence rather than a traceback.
    """

    code = "QUILL-IO-OPEN-UNAVAILABLE"


def _require_readable(selected_path: Path) -> None:
    """Fail with a sentence, not a stack trace, when the file is not there."""
    if selected_path.is_dir():
        raise DocumentUnavailableError(f"{selected_path.name} is a folder, not a file.")
    if not selected_path.exists():
        raise DocumentUnavailableError(
            f"{selected_path.name} is no longer there. It may have been moved, "
            "renamed, or deleted, or it may live on a drive that is not connected."
        )


# PERF-12: heavy office and PDF formats are parsed off the UI thread.
OFFICE_STREAM_SUFFIXES: frozenset[str] = frozenset({
    ".doc",
    ".docx",
    ".docm",
    ".ppt",
    ".pptx",
    ".xlsx",
    ".xls",
    ".pdf",
    ".odt",
    ".rtf",
    ".epub",
    ".mobi",  # a Kindle book (quill.io.mobi_open); .prc is the same database
    ".prc",
    ".pages",
})

# Light structured formats are cheap enough to read on the UI thread.
LIGHT_STRUCTURED_SUFFIXES: frozenset[str] = frozenset({
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".xml",
    ".ipynb",
    ".sqlite",
    ".db",
})

_CSV_SUFFIXES: frozenset[str] = frozenset({".csv", ".tsv"})

# Braille Mode (BR-004 / #226). The .brf / .brl / .pef / .ueb family is plain
# ASCII text (NABCC) with a strict byte-for-byte contract on save: form feeds
# are page breaks, trailing spaces count for layout, and line endings are
# preserved. Detection is by extension; see ``quill/core/brf_ascii.py`` for the
# character set, BOM handling, and the non-BRF-ASCII guard.
BRF_SUFFIXES: frozenset[str] = frozenset({".brf", ".brl", ".pef", ".ueb"})


def read_knobe_document(path: Path) -> Document:
    """A ``.knobe.md`` as a guarded document holding only its text.

    The integrity result rides in ``open_note``, so it is said once with
    "Opened <name>"; the guard keeps the sealed text from being typed over.
    """
    opened = read_knobe(path)
    return Document(
        text=opened.text,
        path=path,
        modified=False,
        source_metadata={
            "source_kind": "knobe",
            "engine": "knobe",
            "quality_score": 100,
            "read_only_guard": True,
            "open_note": opened.note,
            "knobe_integrity": opened.report.integrity,
        },
    )


def opened_sentence(name: str, metadata: dict[str, object]) -> str:
    """What is said as a file opens: "Opened <name>", and the reader's one note
    about it when it has one (a Kindle book's inferred headings), said once."""
    note = str(metadata.get("open_note") or "")
    return f"Opened {name}. {note}" if note else f"Opened {name}"


def read_open_document(
    selected_path: Path,
    suffix: str,
    *,
    word_mode: str | None = None,
    csv_mode: str | None = None,
    docx_engine: str = "auto",
    pdf_password: str | None = None,
) -> tuple[Document, object]:
    """Read ``selected_path`` into a document for the open flow.

    Returns the loaded :class:`Document` and any parsed EPUB book (``None`` for
    non-EPUB inputs). ``word_mode`` and ``csv_mode`` carry UI choices that must be
    resolved before calling this function so it never needs the UI toolkit;
    ``docx_engine`` carries the ``docx_read_engine`` setting the same way.
    ``pdf_password`` carries a password the UI collected for an encrypted PDF; it
    is used only for this read and never stored.

    Raises :class:`DocumentUnavailableError` when the path cannot be opened at
    all, so every caller -- the worker-thread reads and the synchronous ones --
    reports one sentence instead of the raw OSError that used to reach the crash
    handler (#1423).
    """
    _require_readable(selected_path)
    if is_knobe_path(selected_path):
        # A KNOBE (.knobe.md): its text only, read-only, verified as it opens (#4155).
        return read_knobe_document(selected_path), None
    if suffix in MOBI_SUFFIXES:
        # A Kindle book: Markdown with its pictures beside it (quill.io.mobi_open).
        from quill.io.mobi_open import read_mobi_document

        return read_mobi_document(selected_path), None
    if suffix in _CSV_SUFFIXES:
        loaded = read_text_document(selected_path)
        engine = "csv grid" if csv_mode == "grid" else "csv text"
        mode = "grid" if csv_mode == "grid" else "text"
        loaded.source_metadata = {
            "source_kind": suffix.lstrip("."),
            "engine": engine,
            "quality_score": 100,
            "csv_open_mode": mode,
        }
        return loaded, None

    if suffix in OFFICE_STREAM_SUFFIXES:
        from quill.io.structured import read_structured_document

        loaded = read_structured_document(
            selected_path, docx_engine=docx_engine, pdf_password=pdf_password
        )
        if word_mode is not None:
            loaded.source_metadata["word_open_mode"] = word_mode
        epub_book: object = None
        if suffix == ".epub":
            from quill.core.epub import load_epub_book

            epub_book = load_epub_book(selected_path)
        return loaded, epub_book

    if suffix in LIGHT_STRUCTURED_SUFFIXES:
        from quill.io.structured import read_structured_document

        return read_structured_document(selected_path), None

    if suffix in BRF_SUFFIXES:
        # Braille Mode: read raw bytes, strip a UTF-8 BOM if present, and
        # surface a non-BRF-ASCII warning in source_metadata so the UI can
        # announce it on open. The save path (quill.io.text.write_text_document
        # + the braille_sanitized_input guard added in #228) preserves form
        # feeds, trailing spaces, and line endings byte-for-byte. A
        # BRFDocument is built alongside the Document so downstream modules
        # (brf_page_map, braille_position, braille_status) can consume a
        # single, typed snapshot.
        from quill.core.brf_ascii import (
            count_unshown,
            decode_brf,
            detect_cell_width,
            find_non_brf_ascii_offsets,
            find_tab_offsets,
        )
        from quill.core.brf_document import BRFDocument

        raw_bytes = selected_path.read_bytes()
        text, had_bom, encoding = decode_brf(raw_bytes)
        non_ascii = find_non_brf_ascii_offsets(text)
        tabs = find_tab_offsets(text)
        brf_doc = BRFDocument.from_text_and_suffix(
            text,
            suffix.lstrip("."),
            had_bom=had_bom,
            non_ascii_offsets=non_ascii,
            cell_width=detect_cell_width(text),
        )
        loaded = Document(
            text=text,
            path=selected_path,
            modified=False,
            encoding=encoding,
            line_ending=brf_doc.line_ending,
            source_metadata={
                "source_kind": "brf",
                "engine": "braille text",
                "quality_score": 100,
                "brf_suffix": brf_doc.suffix,
                "brf_had_bom": had_bom,
                "brf_non_ascii_offsets": non_ascii,
                "brf_non_ascii_count": len(non_ascii),
                "brf_tab_offsets": tabs,
                "brf_tab_count": len(tabs),
                "brf_unshown_count": count_unshown(text),
                "brf_form_feed_count": brf_doc.form_feed_count,
                "brf_is_mixed_line_endings": brf_doc.is_mixed_line_endings,
                "brf_profile": brf_doc.profile,
                "brf_cell_width": brf_doc.cell_width,
                "brf_line_height": brf_doc.line_height,
            },
        )
        return loaded, None

    return read_text_document(selected_path), None
