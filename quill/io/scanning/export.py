"""All-pages export: every page image and every text version in one ZIP.

Member names come only from page numbers and sanitized model ids; no source
path and nothing the person typed is ever used as a name.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from quill.core.atomic_io import atomic_output
from quill.core.error_codes import CodedError
from quill.io.scanning.document import ScanBookmark, ScanPage
from quill.io.scanning.session import MAX_IMAGE, MAX_PAGES, MAX_SESSION

__all__ = ["MAX_EXPORT_TEXT", "ScanExportError", "export_all_pages"]

MAX_EXPORT_TEXT = 64 * 1024 * 1024
_UNSAFE = re.compile(r"[^a-zA-Z0-9_.-]+")


class ScanExportError(CodedError):
    """The all-pages archive could not be safely created."""

    code = "QUILL-IO-SCAN-EXPORT-FAILED"


def _slug(model_id: str, fallback: int) -> str:
    clean = _UNSAFE.sub("-", model_id.strip()).strip("-._")
    return clean[:80] or f"model-{fallback}"


def export_all_pages(path: Path, pages: Sequence[ScanPage]) -> None:
    """Write originals, working replacements, OCR, corrections and saved comparisons.

    The archive replaces *path* in one step; on any failure nothing is left there.
    """
    ordered = list(pages)
    if not 0 < len(ordered) <= MAX_PAGES:
        raise ScanExportError("There are no scanned pages to export, or there are too many.")
    files: list[tuple[str, Path]] = []
    texts: list[tuple[str, str]] = []
    rows: list[dict[str, object]] = []
    combined: list[str] = []
    image_total = text_total = 0
    for number, page in enumerate(ordered, start=1):
        stem = f"page-{number:03d}"
        row: dict[str, object] = {
            "number": number,
            "edited": page.edited,
            "tags": list(page.tags),
            "metadata": dict(page.metadata),
            "bookmarks": [
                bookmark.as_json() if isinstance(bookmark, ScanBookmark) else bookmark
                for bookmark in page.bookmarks
            ],
            "mail_review": page.mail_review,
            "table_review": page.table_review,
        }
        for key, member, image in (
            ("image", f"images/{stem}.png", page.image),
            ("working_image", f"images/{stem}-working.png", page.replacement),
        ):
            if image is None:
                continue
            try:
                size = image.stat().st_size
            except OSError as exc:
                raise ScanExportError(f"Page {number}'s image is missing.") from exc
            if not 0 < size <= MAX_IMAGE:
                raise ScanExportError(f"Page {number}'s image is too large or empty.")
            image_total += size
            files.append((member, image))
            row[key] = member
        versions = [("original_text", "original", page.original)]
        versions.append(("corrected_text", "corrected", page.corrected))
        for key, suffix, text in versions:
            row[key] = f"text/{stem}-{suffix}.txt"
            texts.append((f"text/{stem}-{suffix}.txt", text))
        models: list[dict[str, object]] = []
        used: set[str] = set()
        for index, attempt in enumerate(page.comparison, start=1):
            slug = _slug(attempt.model_id, index)
            if slug in used or slug in ("original", "corrected", "working"):
                slug = f"{slug}-{index}"
            used.add(slug)
            entry: dict[str, object] = {
                "model_id": attempt.model_id,
                "engine": attempt.engine,
                "elapsed_ms": attempt.elapsed_ms,
            }
            if attempt.error:
                entry["error"] = attempt.error
            else:
                entry["file"] = f"text/{stem}-{slug}.txt"
                texts.append((f"text/{stem}-{slug}.txt", attempt.text))
            models.append(entry)
        row["model_results"] = models
        rows.append(row)
        combined.append(f"--- Page {number} ---\n{page.corrected.rstrip()}\n")
    texts.append(("all-pages-corrected.txt", "\n".join(combined)))
    text_total = sum(len(text.encode("utf-8")) for _name, text in texts)
    if image_total > MAX_SESSION or text_total > MAX_EXPORT_TEXT:
        raise ScanExportError("The scan is too large for an all-pages export.")
    manifest = json.dumps(
        {
            "format": "quill-scan-export",
            "version": 1,
            "page_count": len(ordered),
            "pages": rows,
            "privacy": "Created locally by QUILL Scan; no file is uploaded by this export.",
        },
        ensure_ascii=False,
        indent=2,
    )
    try:
        with (
            atomic_output(path, require_nonempty=True) as output,
            ZipFile(output, "w", compression=ZIP_DEFLATED) as archive,
        ):
            archive.writestr("manifest.json", manifest.encode("utf-8"), compress_type=ZIP_STORED)
            for member, image in files:
                archive.write(image, member, compress_type=ZIP_STORED)
            for member, text in texts:
                archive.writestr(member, text.encode("utf-8"))
    except OSError as exc:
        raise ScanExportError(
            "The all-pages archive could not be saved. Check the destination and free space."
        ) from exc
