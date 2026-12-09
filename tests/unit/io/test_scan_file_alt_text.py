"""QUILL Scan offers a picture's own alternative text as its page's, never over the page's.

When a picture added to Scan already carries alternative text in its file (an
IPTC Alt Text field, a Windows comment), that text becomes the page's draft,
marked for review because it was not written for Scan's working pixels. A page
that already has text keeps it (#2279).
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from quill.io import picture_metadata as pm
from quill.io.picture_xmp import picture_words
from quill.io.scanning.alt_text import FROM_FILE_NOTE, needs_review, offer_file_alt_text
from quill.io.scanning.document import ScanPage

LONG = (
    "A hand-drawn map of the village. The church is at the top, the river runs along the "
    "bottom, and a dotted path joins the bakery to the school. A legend in the corner lists "
    "six places with a number beside each one, and a compass rose points north. The paper "
    "is folded in four and one corner is torn."
)


def _described(tmp_path: Path, words) -> Path:
    source = tmp_path / "map.png"
    Image.new("RGB", (40, 30), "white").save(source)
    return pm.write_described_copy(source, tmp_path / "described.png", words)


def test_the_files_alternative_text_becomes_the_pages_draft(tmp_path) -> None:
    picture = _described(tmp_path, picture_words(LONG))
    page = ScanPage(tmp_path / "page.png")
    assert offer_file_alt_text(page, picture)
    assert page.alt_short == picture_words(LONG).alt and page.alt_extended == LONG
    assert FROM_FILE_NOTE in page.notes
    assert needs_review(page, "any version")  # not written for these pixels


def test_text_the_page_already_has_is_never_replaced(tmp_path) -> None:
    picture = _described(tmp_path, "A map.")
    page = ScanPage(tmp_path / "page.png", alt_medium="My own words about the map.")
    assert not offer_file_alt_text(page, picture)
    assert page.alt_short == "" and page.alt_medium == "My own words about the map."
    assert page.notes == ()


def test_a_picture_with_no_words_offers_nothing(tmp_path) -> None:
    plain = tmp_path / "plain.jpg"
    Image.new("RGB", (8, 8)).save(plain)
    page = ScanPage(tmp_path / "page.png")
    assert not offer_file_alt_text(page, plain)
    assert page.alt_short == "" and page.notes == ()
