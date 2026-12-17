"""Validate fresh local OCR per page before publishing a new PDF."""

import os
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event

from pypdf import PdfReader, PdfWriter  # type: ignore[import-not-found,unused-ignore]

from quill.io.picture_clean_copy import publish_new_file
from quill.io.scanning.recognition import Preferences, searchable_page
from quill.io.scanning.working_page import working_image


def export_pdf(
    pages: tuple[tuple[Path, int], ...],
    target: Path,
    prefs: Preferences,
    stop: Event,
    *,
    overwrite: bool = False,
    title: str = "",
) -> None:
    """Publish a searchable PDF at *target*; *overwrite* replaces an agreed existing file.

    *title* becomes the PDF's title, which a viewer shows (and a screen reader
    says) instead of the file name; empty leaves the PDF untitled.
    """
    if not pages or target.suffix.lower() != ".pdf":
        raise ValueError("Choose pages and a file name ending in .pdf.")
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. The destination already exists.")
    texts = []
    total = 0
    with PdfWriter() as writer:
        for index, (source, turns) in enumerate(pages, 1):
            with working_image(source, turns) as oriented:
                data = searchable_page(oriented, prefs, stop)
            total += len(data)
            if total > 128 * 1024 * 1024:
                raise ValueError("PDF exceeds the document size limit. Export fewer pages.")
            reader = PdfReader(BytesIO(data), strict=True)
            if len(reader.pages) != 1:
                raise ValueError("Unexpected number of pages from recognition.")
            page = reader.pages[0]
            text = page.extract_text().strip()
            if not text:
                raise ValueError(f"Page {index} has no searchable text. Review it and retry.")
            texts.append(text)
            writer.add_page(page)
        if title:
            writer.add_metadata({"/Title": title, "/Creator": "QUILL Scan"})
        with NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
            staged = Path(temporary.name)
        try:
            writer.write(staged)
            with staged.open("rb") as stream:
                check = PdfReader(stream, strict=True)
                if [p.extract_text().strip() for p in check.pages] != texts:
                    raise ValueError("Exported page text or order failed verification.")
            if stop.is_set():
                raise ValueError("Saving was cancelled.")
            if overwrite:
                os.replace(staged, target)
            else:
                publish_new_file(staged, target)
        finally:
            staged.unlink(missing_ok=True)
