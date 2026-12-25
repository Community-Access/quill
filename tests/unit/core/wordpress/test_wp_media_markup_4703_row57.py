"""#4703 row 57: media inserted at the caret keeps titles as text and links only web addresses."""

from __future__ import annotations

import pytest

from quill.core.wordpress.media_markup import media_markup
from quill.core.wordpress.site_media import media_from_payload

UPLOADS = "https://radio.example/wp-content/uploads"


def _item(title: str, url: str, mime: str = "application/pdf"):
    return media_from_payload({
        "id": 4,
        "title": {"raw": title},
        "media_type": "file",
        "mime_type": mime,
        "source_url": url,
    })


def test_an_ordinary_document_is_linked_as_before() -> None:
    doc = _item("Report", f"{UPLOADS}/report.pdf")
    assert media_markup("markdown", doc) == f"[Report]({UPLOADS}/report.pdf)"
    assert media_markup("html", doc) == f'<a href="{UPLOADS}/report.pdf">Report</a>'


def test_a_title_with_markup_in_it_is_written_as_text() -> None:
    doc = _item('<img src=x onerror="alert(1)"> & more', f"{UPLOADS}/a.pdf")
    html_out = media_markup("html", doc)
    assert "<img" not in html_out and "&lt;img src=x" in html_out and "&amp; more" in html_out
    hostile = _item("x](javascript:alert(1)) [y", f"{UPLOADS}/a.pdf")
    md = media_markup("markdown", hostile)
    assert md == f"[x)(javascript:alert(1)) (y]({UPLOADS}/a.pdf)"  # one link, to the file


@pytest.mark.parametrize(
    "address",
    [
        "javascript:alert(1)",
        "file://server/share/payload.hta",
        "data:text/html,<script>alert(1)</script>",
        "https://user:pw@radio.example/a.pdf",
        "",
    ],
)
@pytest.mark.parametrize("mime", ["application/pdf", "audio/mpeg", "video/mp4"])
def test_an_address_that_is_not_a_web_page_is_never_linked_or_played(address, mime) -> None:
    item = _item("Report", address, mime)
    assert media_markup("html", item) == "Report"
    assert media_markup("markdown", item) == "Report"


def test_an_address_cannot_close_its_attribute_or_its_link() -> None:
    sound = _item("Jingle", f'{UPLOADS}/a.mp3?x="><script>', "audio/mpeg")
    out = media_markup("html", sound)
    assert "<script>" not in out and "&quot;&gt;&lt;script&gt;" in out
    doc = _item("Report", f"{UPLOADS}/a(1).pdf")
    assert media_markup("markdown", doc) == f"[Report]({UPLOADS}/a%281%29.pdf)"
