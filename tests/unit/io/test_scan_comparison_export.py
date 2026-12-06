"""OCR comparison, its place in a saved session, and the all-pages archive.

Fictional text and a one-pixel image only; no OCR engine runs.
"""

import json
from threading import Event
from zipfile import ZipFile

import pytest
from PIL import Image

from quill.io.ocr import OcrCancelledError, OcrFailedError, OcrLine, OcrResult
from quill.io.scanning import export
from quill.io.scanning.attempts import MAX_ATTEMPTS, ScanRecognition, attempts_from_json
from quill.io.scanning.comparison import compare_page, comparison_report, difference_sentence
from quill.io.scanning.document import ScanPage
from quill.io.scanning.export import ScanExportError, export_all_pages
from quill.io.scanning.models import RAPIDOCR_V6_ID, TESSERACT_ID, WINDOWS_ID
from quill.io.scanning.session import read_session, write_session


def picture(folder, name="page.png"):
    path = folder / name
    Image.new("RGB", (3, 2), "white").save(path)
    return path


def reader(model_id):
    if model_id == WINDOWS_ID:
        lines = [OcrLine("Invoice 104", 93.0, (1, 2, 50, 20)), OcrLine("Totl", 41.0)]
        return OcrResult("Invoice 104\nTotl\n", "Windows OCR", language="en", lines=lines)
    if model_id == RAPIDOCR_V6_ID:
        return OcrResult("Invoice 104\nTotal\n", "RapidOCR PP-OCRv6 Small")
    raise OcrFailedError("The optional model is not ready.")


def test_each_model_gets_a_result_or_a_reason_and_one_failure_stops_nothing():
    said = []
    rows = compare_page(
        reader,
        [WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID, WINDOWS_ID],
        Event(),
        progress=said.append,
    )
    assert [row.model_id for row in rows] == [WINDOWS_ID, TESSERACT_ID, RAPIDOCR_V6_ID]
    assert rows[0].average_confidence == 67.0 and rows[0].low_confidence_count == 1
    assert rows[0].lines[0].bounds == (1, 2, 50, 20) and rows[0].elapsed_ms >= 0
    assert "not ready" in rows[1].error and rows[1].text == ""
    assert rows[2].average_confidence is None
    assert said == [
        "Recognizing with Windows OCR.",
        "Recognizing with Tesseract.",
        "Recognizing with RapidOCR v6 Small.",
    ]
    report = comparison_report(rows, page_number=2)
    assert report.startswith("OCR comparison for page 2\nThe OCR models disagree.")
    assert "Not available: [QUILL-IO-OCR-FAILED] The optional model is not ready." in report
    assert "-Totl" in report and "+Total" in report


def test_agreement_and_too_few_results_are_said_plainly():
    same = [ScanRecognition(WINDOWS_ID, "A", "x"), ScanRecognition(TESSERACT_ID, "B", "x\n")]
    assert difference_sentence(same) == "All 2 OCR results agree on every line."
    one = [same[0], ScanRecognition(TESSERACT_ID, "B", error="missing")]
    assert difference_sentence(one) == "There are not two successful OCR results to compare."


def test_selection_is_validated_and_cancel_stops_the_whole_comparison():
    with pytest.raises(ValueError, match="at least two"):
        compare_page(reader, [WINDOWS_ID, WINDOWS_ID], Event())
    with pytest.raises(ValueError, match="Invalid"):
        compare_page(reader, [WINDOWS_ID, "not-a-model"], Event())
    stop = Event()

    def stopping(model_id):
        stop.set()
        raise RuntimeError("engine interrupted")

    with pytest.raises(OcrCancelledError):
        compare_page(stopping, [WINDOWS_ID, RAPIDOCR_V6_ID], stop)
    stop.set()
    with pytest.raises(OcrCancelledError):
        compare_page(reader, [WINDOWS_ID, RAPIDOCR_V6_ID], stop)


def test_a_comparison_is_saved_with_the_session_and_old_sessions_still_open(tmp_path):
    rows = compare_page(reader, [WINDOWS_ID, TESSERACT_ID], Event())
    page = ScanPage(picture(tmp_path), "ocr", "edit", comparison=rows)
    plain = ScanPage(picture(tmp_path, "plain.png"), "b", "b")
    saved = tmp_path / "fiction.qscan"
    write_session(saved, [page, plain], 0)
    (tmp_path / "out").mkdir()
    restored, _current = read_session(saved, tmp_path / "out")
    assert restored[0].comparison == rows and restored[1].comparison == []
    with ZipFile(saved) as archive:
        manifest = json.loads(archive.read("document.json"))
    assert manifest["version"] == 1 and "comparison" in manifest["pages"][0]


@pytest.mark.parametrize(
    "raw",
    [
        "text",
        [{}] * (MAX_ATTEMPTS + 1),
        [[]],
        [{"model_id": 3}],
        [{"elapsed_ms": -1}],
        [{"elapsed_ms": True}],
        [{"lines": [{"text": 5}]}],
        [{"lines": [{"text": "a", "confidence": "high"}]}],
        [{"lines": [{"text": "a", "bounds": [1, 2, 3]}]}],
        [{"lines": [{"text": "a", "bounds": [1, 2, 3, -4]}]}],
    ],
)
def test_malformed_saved_attempts_are_refused(raw):
    with pytest.raises(ValueError):
        attempts_from_json(raw)


def test_using_an_attempt_replaces_ocr_and_text_only_when_called(tmp_path):
    page = ScanPage(picture(tmp_path), "old ocr", "my correction", (2, 4), True)
    page.candidate, page.problem = "retry", "failed before"
    page.use_attempt(ScanRecognition(RAPIDOCR_V6_ID, "RapidOCR", "new text"))
    assert (page.original, page.corrected, page.edited) == ("new text", "new text", False)
    assert page.selection == (0, 0) and page.candidate is None and page.problem == ""


def test_all_pages_archive_holds_every_image_and_every_text_version(tmp_path):
    first = ScanPage(picture(tmp_path, "secret-name.png"), "ocr one", "edit one", edited=True)
    first.replacement = picture(tmp_path, "replacement.png")
    first.comparison = [
        ScanRecognition("../evil\\model", "Odd", "model text", elapsed_ms=12),
        ScanRecognition(TESSERACT_ID, "Tesseract 5", error="not installed"),
        ScanRecognition("original", "Clash", "clash text"),
    ]
    second = ScanPage(picture(tmp_path, "two.png"), "ocr two", "")
    target = tmp_path / "all.zip"
    target.write_bytes(b"older archive")
    export_all_pages(target, [first, second])
    with ZipFile(target) as archive:
        names = set(archive.namelist())
        manifest = json.loads(archive.read("manifest.json"))
        assert archive.read("text/page-001-corrected.txt") == b"edit one"
        assert archive.read("text/page-001-original.txt") == b"ocr one"
        assert archive.read("text/page-001-evil-model.txt") == b"model text"
        assert archive.read("text/page-001-original-3.txt") == b"clash text"
        assert archive.read("images/page-001.png") == first.image.read_bytes()
        combined = archive.read("all-pages-corrected.txt").decode()
    assert {"images/page-001-working.png", "images/page-002.png"} <= names
    assert "images/page-002-working.png" not in names
    assert not any("secret" in name or ".." in name or "\\" in name for name in names)
    assert combined == "--- Page 1 ---\nedit one\n\n--- Page 2 ---\n\n"
    results = manifest["pages"][0]["model_results"]
    assert results[1] == {
        "model_id": TESSERACT_ID,
        "engine": "Tesseract 5",
        "elapsed_ms": 0,
        "error": "not installed",
    }
    assert manifest["page_count"] == 2 and manifest["pages"][0]["edited"] is True
    assert [entry.name for entry in tmp_path.glob("*.zip")] == ["all.zip"]


def test_a_refused_or_failed_export_leaves_the_destination_alone(tmp_path, monkeypatch):
    target = tmp_path / "all.zip"
    target.write_bytes(b"older archive")
    page = ScanPage(picture(tmp_path), "a", "a")
    with pytest.raises(ScanExportError, match="no scanned pages"):
        export_all_pages(target, [])
    with pytest.raises(ScanExportError, match="missing"):
        export_all_pages(target, [ScanPage(tmp_path / "gone.png")])
    monkeypatch.setattr(export, "MAX_EXPORT_TEXT", 1)
    with pytest.raises(ScanExportError, match="too large"):
        export_all_pages(target, [page])
    monkeypatch.undo()

    def full(*_args, **_kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(export.ZipFile, "writestr", full)
    with pytest.raises(ScanExportError, match="could not be saved"):
        export_all_pages(target, [page])
    assert target.read_bytes() == b"older archive"
    assert [entry.name for entry in tmp_path.iterdir() if entry.suffix != ".png"] == ["all.zip"]
