"""Described pictures, the originals rule and the batch report (qs.md stage 9)."""

import hashlib
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

from quill.io.ocr import OcrLine, OcrResult
from quill.io.scanning import batch_report, inbox
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.described_picture import (
    XP_COMMENT,
    XP_TITLE,
    OriginalProtectedError,
    described_name,
    save_described,
)
from quill.io.scanning.document import ScanPage

DESCRIPTION = "A utility bill with the company logo at the top left."
TEXT = "Consumers Energy\n\nAmount due $84.12"


def picture(path):
    Image.new("RGB", (120, 80), "white").save(path)
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_a_jpeg_carries_title_comments_and_iptc_alt_text(tmp_path):
    source = picture(tmp_path / "page.png")
    target = tmp_path / "described.jpg"
    save_described(source, 0, target, title="Page 1", description=DESCRIPTION, text=TEXT)
    with Image.open(target) as saved:
        exif = saved.getexif()
        assert exif[XP_TITLE].decode("utf-16-le").rstrip("\0") == "Page 1"
        assert exif[XP_COMMENT].decode("utf-16-le").rstrip("\0").startswith(DESCRIPTION)
        xmp = saved.info.get("xmp", b"")
    xmp = xmp.decode("utf-8") if isinstance(xmp, bytes) else xmp
    assert "Iptc4xmpCore:AltTextAccessibility" in xmp and DESCRIPTION in xmp


def test_a_png_carries_the_same_words(tmp_path):
    source = picture(tmp_path / "page.png")
    target = tmp_path / "described.png"
    save_described(source, 1, target, title="Page 2", description=DESCRIPTION, text=TEXT)
    with Image.open(target) as saved:
        assert saved.size == (80, 120)  # the working copy, turned
        assert saved.text["Title"] == "Page 2"
        # The PNG text holds the whole description: the description, then the read text.
        assert saved.text["Description"].startswith(DESCRIPTION)
        assert "Amount due $84.12" in saved.text["Description"]
        assert "AltTextAccessibility" in saved.text["XML:com.adobe.xmp"]


def test_your_own_pictures_are_never_changed(tmp_path):
    """qs.md Part 6, item 8: adding, describing and saving leave the source alone."""
    mine = picture(tmp_path / "mine.png")
    before = digest(mine)
    inbox.import_image(mine, tmp_path / "copy.png", 10**8)
    save_described(mine, 2, tmp_path / "out.jpg", title="t", description="d")
    assert digest(mine) == before
    with pytest.raises(OriginalProtectedError):
        save_described(mine, 0, mine, title="t", description="d")
    added = picture(tmp_path / "added.png")
    with pytest.raises(OriginalProtectedError):
        save_described(mine, 0, added, title="t", description="d", protected=(added,))
    assert digest(mine) == before


def test_described_names():
    moment = datetime(2026, 12, 7, 14, 5)
    name = described_name(3, "Consumers Energy letter", moment, ".png")
    assert name == "Page 3, Consumers Energy letter 2026-12-07 14.05.png"
    assert described_name(1, "", moment, ".jpg") == "Page 1 2026-12-07 14.05.jpg"


def test_the_batch_report_is_a_captioned_table_and_a_csv():
    read = ScanPage(Path("a.png"))
    read.recognize("Dear reader\nMore")
    result = OcrResult(text="Dear reader", engine="x", lines=[OcrLine("Dear reader", 40)])
    read.reading = ScanRecognition.from_result("windows", result, elapsed_ms=0)
    read.summary, read.description = "Letter from A.", "A letter <b>"
    waiting = ScanPage(Path("b.png"))
    page = batch_report.report_html([read, waiting], datetime(2026, 12, 7, 9, 0))
    assert "<caption>Pages in this document</caption>" in page
    assert '<th scope="col">Lines to check</th>' in page
    assert '<th scope="row">2</th><td>Not read</td>' in page
    assert "A letter &lt;b&gt;" in page
    assert "2 pages, 1 line to check." in page
    csv_text = batch_report.report_csv([read, waiting])
    assert csv_text.splitlines()[1].startswith("1,Read,Windows OCR,40 percent,1,Letter from A.")


@pytest.mark.parametrize("suffix", [".png", ".jpg"])
def test_a_decorative_page_embeds_no_words_at_all(tmp_path, suffix):
    # Alternative text for decoration is empty; words in the file would be read
    # out wherever it goes, so neither the description nor the read text is kept.
    source = picture(tmp_path / "page.png")
    target = tmp_path / f"described{suffix}"
    save_described(
        source, 0, target, title="Page 1", description=DESCRIPTION, text=TEXT, decorative=True
    )
    raw = target.read_bytes()
    for words in ("utility bill", "Consumers Energy", "AltTextAccessibility", "Page 1"):
        assert words.encode("utf-8") not in raw
        assert words.encode("utf-16-le") not in raw
    with Image.open(target) as saved:
        assert saved.size == (120, 80)
