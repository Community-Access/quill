from pathlib import Path

import pytest
from PIL import Image

from quill.io.scanning.document import ScanPage
from quill.io.scanning.inbox import import_image, needs_ocr, review_state


def test_rejected_import_does_not_leave_partial_page(tmp_path: Path):
    source = tmp_path / "still.png"
    target = tmp_path / "page.png"
    Image.new("RGB", (8, 8)).save(source)
    with pytest.raises(ValueError, match="remaining"):
        import_image(source, target, 1)
    assert not target.exists()
    assert source.is_file()


def test_failure_can_be_retried_and_blank_result_is_complete(tmp_path: Path):
    page = ScanPage(tmp_path / "page.png", corrected="Reader correction", edited=True)
    page.problem = "Language unavailable"
    assert needs_ocr(page)
    assert "Language unavailable" in review_state(page)
    page.problem = ""
    page.recognize("")
    assert not needs_ocr(page)
    assert "no words" in review_state(page)
    assert page.corrected == "Reader correction"
