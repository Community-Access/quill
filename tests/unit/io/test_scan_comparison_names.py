"""The comparison speaks model names, never internal ids ("windows is the baseline")."""

from quill.io.scanning import comparison
from quill.io.scanning.attempts import ScanRecognition


def _result(engine, text):
    return ScanRecognition(model_id=engine, engine=engine, text=text)


def test_the_baseline_and_report_use_spoken_names():
    results = [_result("windows", "one line"), _result("tesseract", "one lime")]
    assert comparison.difference_sentence(results).startswith(
        "The OCR models disagree. Windows OCR is the baseline;"
    )
    report = comparison.comparison_report(results, page_number=1)
    assert "Windows OCR" in report and "Tesseract" in report
    assert not any(line.startswith(("windows", "tesseract")) for line in report.splitlines())
