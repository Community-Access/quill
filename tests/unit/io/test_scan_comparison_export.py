"""OCR comparison and the all-pages image-plus-text archive."""

from __future__ import annotations

from base64 import b64decode
from pathlib import Path
from threading import Event
from zipfile import ZipFile

from quill.io.ocr import OcrFailedError, OcrLine, OcrResult
from quill.io.scanning.comparison import compare_page, comparison_report
from quill.io.scanning.document import ScanPage, ScanRecognition
from quill.io.scanning.export import export_all_pages
from quill.io.scanning.models import RAPIDOCR_V6_ID, WINDOWS_ID
from quill.io.scanning.recognition import Preferences
from quill.io.scanning.session import read_session, write_session

_PNG = b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aLCsAAAAASUVORK5CYII="
)


def test_comparison_preserves_success_error_confidence_and_elapsed() -> None:
    def runner(_image: Path, prefs: Preferences, _cancel: Event) -> OcrResult:
        if prefs.engine == WINDOWS_ID:
            return OcrResult(
                text="Invoice 104\n",
                engine="Windows OCR",
                lines=[OcrLine("Invoice 104", 93.0, (1, 2, 50, 20))],
            )
        raise OcrFailedError("The optional model is not ready.")

    rows = compare_page(
        Path("page.png"),
        Preferences(),
        [WINDOWS_ID, RAPIDOCR_V6_ID],
        Event(),
        runner=runner,
    )
    assert [item.model_id for item in rows] == [WINDOWS_ID, RAPIDOCR_V6_ID]
    assert rows[0].average_confidence == 93.0
    assert rows[0].elapsed_ms >= 0
    assert "Invoice 104" in rows[0].text
    assert "not ready" in rows[1].error
    report = comparison_report(rows, page_number=2)
    assert "page 2" in report
    assert "Windows OCR" in report
    assert "Not available:" in report and "The optional model is not ready" in report


def test_all_pages_export_contains_images_original_edits_and_models(tmp_path: Path) -> None:
    image = tmp_path / "page.png"
    image.write_bytes(_PNG)
    attempt = ScanRecognition(
        model_id=RAPIDOCR_V6_ID,
        engine="RapidOCR PP-OCRv6 Small",
        text="Original OCR",
        elapsed_ms=240,
    )
    pages = [
        ScanPage(
            image,
            original="Original OCR",
            corrected="A careful correction",
            recognitions=[attempt],
            last_model=RAPIDOCR_V6_ID,
        ),
        ScanPage(image, original="Page two", corrected="Page two"),
    ]
    target = tmp_path / "all-pages.zip"
    export_all_pages(target, pages)
    with ZipFile(target) as archive:
        names = set(archive.namelist())
        assert "manifest.json" in names
        assert "images/page-001.png" in names
        assert "images/page-002.png" in names
        assert archive.read("text/page-001-original.txt") == b"Original OCR"
        assert archive.read("text/page-001-corrected.txt") == b"A careful correction"
        assert archive.read(f"text/page-001-{RAPIDOCR_V6_ID}.txt") == b"Original OCR"
        combined = archive.read("all-pages-corrected.txt").decode("utf-8")
        assert "A careful correction" in combined and "Page two" in combined
        assert "../" not in "\n".join(names)


def test_session_round_trip_keeps_comparison_records(tmp_path: Path) -> None:
    image = tmp_path / "page.png"
    image.write_bytes(_PNG)
    # Construct through the normal result path so line snapshots match the
    # persisted shape rather than restating implementation details.
    result = ScanRecognition.from_result(
        RAPIDOCR_V6_ID,
        OcrResult(text="Text", engine="RapidOCR", lines=[OcrLine("Text", 88.0)]),
        elapsed_ms=211,
    )
    page = ScanPage(image, "Text", "Corrected", recognitions=[result], comparison=[result])
    session = tmp_path / "scan.qscan"
    write_session(session, [page], 0)
    destination = tmp_path / "open"
    destination.mkdir()
    restored, current = read_session(session, destination)
    assert current == 0
    assert restored[0].recognitions[0].average_confidence == 88.0
    assert restored[0].comparison[0].elapsed_ms == 211
