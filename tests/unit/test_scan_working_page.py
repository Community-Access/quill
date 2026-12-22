import json
from zipfile import ZipFile

from PIL import Image

from quill.io.scanning.document import ScanBookmark, ScanPage
from quill.io.scanning.session import read_session, write_session
from quill.io.scanning.working_page import page_facts, working_image


def test_orientation_report_and_session(tmp_path):
    source = tmp_path / "capture.png"
    Image.new("L", (6, 3), 255).save(source)
    page = ScanPage(source)
    original = source.read_bytes()
    assert "No recorded OCR" in page_facts(page)
    assert "may be blank" in page_facts(page)
    page.recognize("")
    assert "returned no text" in page_facts(page)
    page.candidate = "two words"
    page.corrected = "manual edit"
    assert "Sparse OCR" in page_facts(page)
    page.orient("left")
    page.orient("half")
    page.orient("reset")
    page.orient("undo")
    assert page.turns == 1
    with working_image(page.image, page.turns) as image:
        with Image.open(image) as result:
            assert result.size == (3, 6)
    page.problem = "Language data missing"
    page.bookmarks = (ScanBookmark("Important", 0, 6, "manual", "Review"),)
    page.table_review = {
        "blocks": [
            {"row": 1, "column": 1, "text": "one", "bounds": [0, 0, 1, 1]},
        ],
        "rows": 1,
        "columns": 1,
        "header_rows": 1,
        "reliable": True,
    }
    assert "Language data missing" in page_facts(page)
    session = tmp_path / "document.qscan"
    write_session(session, [page], 0)
    folder = tmp_path / "reopen"
    folder.mkdir()
    reopened = read_session(session, folder)[0][0]
    assert reopened.turns == 1 and reopened.history == page.history
    assert reopened.candidate == "two words" and reopened.corrected == "manual edit"
    assert reopened.bookmarks == page.bookmarks
    assert reopened.table_review == page.table_review
    assert reopened.image.read_bytes() == original == source.read_bytes()
    with ZipFile(tmp_path / "old.qscan", "w") as archive:
        archive.writestr(
            "document.json",
            json.dumps({
                "version": 1,
                "current": 0,
                "pages": [
                    {
                        "original": "first",
                        "corrected": "old edit",
                        "selection": [1, 2],
                        "edited": True,
                    }
                ],
            }),
        )
        archive.writestr("pages/0.png", original)
    old, _ = read_session(tmp_path / "old.qscan", tmp_path)
    assert old[0].turns == 0 and old[0].candidate is None and old[0].corrected == "old edit"
    assert old[0].image_undo is None and not old[0].text_image_stale
