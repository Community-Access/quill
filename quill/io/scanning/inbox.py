"""Local still-image ingestion and evidence for the batch review list."""

import shutil
from pathlib import Path

from PIL import Image, ImageOps

from quill.core.atomic_io import atomic_output
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import MAX_IMAGE


def import_image(source: Path, target: Path, remaining: int) -> str:
    if source.stat().st_size > MAX_IMAGE:
        raise ValueError("Source exceeds the per-page size limit.")
    with Image.open(source) as image:
        if image.format not in ("PNG", "JPEG") or getattr(image, "n_frames", 1) != 1:
            raise ValueError("Choose a single-frame PNG or JPEG.")
        if image.width * image.height > 40_000_000:
            raise ValueError("Page exceeds 40 million pixels.")
        image.load()
        evidence = []
        if image.getexif().get(274, 1) in range(2, 9):
            evidence.append("Source orientation tag applied. Check reading direction.")
        with image.convert("RGB") as rgb:
            if rgb.getcolors(maxcolors=1) is not None:
                evidence.append("Uniform pixel values; page may be blank.")
        with atomic_output(target, require_nonempty=True) as temporary:
            if image.format == "PNG" and image.getexif().get(274, 1) == 1:
                shutil.copyfile(source, temporary)
            else:
                ImageOps.exif_transpose(image).convert("RGB").save(temporary, format="PNG")
            size = temporary.stat().st_size
            if size > min(remaining, MAX_IMAGE):
                raise ValueError("Page exceeds the remaining document size limit.")
    return " ".join(evidence)


def needs_ocr(page: ScanPage) -> bool:
    return bool(page.problem) or not page.attempted


def _recognition_state(page: ScanPage) -> str:
    if page.problem:
        return "Needs attention. " + page.problem
    if not page.attempted:
        return "Waiting for OCR."
    text = page.candidate if page.candidate is not None else page.original
    count = len(text.split())
    if count == 0:
        return "Needs attention. OCR returned no words."
    if count < 5:
        return f"Needs attention. Sparse OCR: {count} words. Check reading orientation."
    return f"Ready. {count} recognized words."


def review_state(page: ScanPage) -> str:
    state = _recognition_state(page)
    if page.import_evidence:
        reason = state.removeprefix("Ready. ").removeprefix("Needs attention. ")
        return f"Needs attention. {page.import_evidence} {reason}"
    return state
