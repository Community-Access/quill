"""Atomic all-pages export: every scan image and every text version in one ZIP."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from quill.core.atomic_io import atomic_output
from quill.core.error_codes import CodedError
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import MAX_IMAGE, MAX_PAGES, MAX_SESSION

__all__ = ["MAX_EXPORT_TEXT", "ScanExportError", "export_all_pages"]

MAX_EXPORT_TEXT = 64 * 1024 * 1024
_SAFE_MODEL = re.compile(r"[^a-zA-Z0-9_.-]+")


class ScanExportError(CodedError):
    """The all-pages archive could not be safely created."""

    code = "QUILL-IO-SCAN-EXPORT-FAILED"


def _model_slug(model_id: str, fallback: int) -> str:
    clean = _SAFE_MODEL.sub("-", model_id.strip()).strip("-._")
    return clean[:80] or f"model-{fallback}"


def export_all_pages(path: Path, pages: Sequence[ScanPage]) -> None:
    """Write all images, original/corrected text and saved model outputs.

    Member names are generated only from page numbers and sanitized model ids;
    no source path or user-entered archive name is ever used.
    """
    ordered = list(pages)
    if not 0 < len(ordered) <= MAX_PAGES:
        raise ScanExportError("There are no scanned pages to export, or there are too many.")
    text_total = 0
    image_total = 0
    manifest_pages: list[dict[str, object]] = []
    combined: list[str] = []
    for index, page in enumerate(ordered, start=1):
        try:
            image_size = page.image.stat().st_size
        except OSError as exc:
            raise ScanExportError(f"Page {index}'s image is missing.") from exc
        if not 0 < image_size <= MAX_IMAGE:
            raise ScanExportError(f"Page {index}'s image is too large or empty.")
        image_total += image_size
        text_total += len(page.original.encode("utf-8")) + len(page.corrected.encode("utf-8"))
        models: list[dict[str, object]] = []
        for attempt_index, attempt in enumerate(page.recognitions, start=1):
            text_total += len(attempt.text.encode("utf-8"))
            models.append({
                "model_id": attempt.model_id,
                "engine": attempt.engine,
                "elapsed_ms": attempt.elapsed_ms,
                "file": (
                    f"text/page-{index:03d}-{_model_slug(attempt.model_id, attempt_index)}.txt"
                ),
            })
        combined.append(f"--- Page {index} ---\n{page.corrected.rstrip()}\n")
        manifest_pages.append({
            "number": index,
            "image": f"images/page-{index:03d}.png",
            "original_text": f"text/page-{index:03d}-original.txt",
            "corrected_text": f"text/page-{index:03d}-corrected.txt",
            "model_results": models,
            "edited": page.edited,
            "last_model": page.last_model,
        })
    if image_total > MAX_SESSION or text_total > MAX_EXPORT_TEXT:
        raise ScanExportError("The scan is too large for an all-pages export.")
    manifest = json.dumps(
        {
            "format": "quill-scan-export",
            "version": 1,
            "page_count": len(ordered),
            "pages": manifest_pages,
            "privacy": "Created locally by QUILL Scan; no file is uploaded by this export.",
        },
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")
    try:
        with (
            atomic_output(path, require_nonempty=True) as output,
            ZipFile(output, "w", compression=ZIP_DEFLATED) as archive,
        ):
            archive.writestr("manifest.json", manifest, compress_type=ZIP_STORED)
            archive.writestr("all-pages-corrected.txt", "\n".join(combined).encode("utf-8"))
            for index, page in enumerate(ordered, start=1):
                archive.write(page.image, f"images/page-{index:03d}.png")
                archive.writestr(
                    f"text/page-{index:03d}-original.txt",
                    page.original.encode("utf-8"),
                )
                archive.writestr(
                    f"text/page-{index:03d}-corrected.txt",
                    page.corrected.encode("utf-8"),
                )
                for attempt_index, attempt in enumerate(page.recognitions, start=1):
                    archive.writestr(
                        (
                            f"text/page-{index:03d}-"
                            f"{_model_slug(attempt.model_id, attempt_index)}.txt"
                        ),
                        attempt.text.encode("utf-8"),
                    )
    except OSError as exc:
        raise ScanExportError(
            "The all-pages archive could not be saved. Check the destination and free space."
        ) from exc
