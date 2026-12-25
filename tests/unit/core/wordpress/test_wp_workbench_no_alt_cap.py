"""No Alt Text says how many pictures it checked when that is not all of them (#4689 row 53).

WordPress has no "without alt text" query, so the view reads pictures and
keeps the ones with none. It read 300 and showed what it found, so a library
of 5,000 pictures with twelve bare ones among the newest 300 read as twelve.
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress.workbench_listing import page_limit
from quill.core.wordpress.workbench_load import SiteContext, load_media


class Library:
    def __init__(self, pictures: int, *, bare_every: int) -> None:
        self.rows = [
            {
                "id": n,
                "mime_type": "image/jpeg",
                "title": {"rendered": f"Picture {n}"},
                "alt_text": "" if n % bare_every == 0 else "A described picture",
            }
            for n in range(1, pictures + 1)
        ]
        self.asked: list[dict[str, Any]] = []

    def iter_collection(self, route: str, params: Any = None, *, max_pages: int = 1000, **_kw: Any):
        self.asked.append(dict(params or {}))
        yield from self.rows[: max_pages * 100]


def test_a_full_read_says_how_many_pictures_were_checked() -> None:
    api = Library(5000, bare_every=25)
    rows = load_media(SiteContext("Radio", api), "no_alt", {})  # type: ignore[arg-type]
    assert api.asked[0]["media_type"] == "image"
    assert rows[0].kind == "unread"
    assert rows[0].detail.startswith(
        "Checked the newest 300 pictures on Radio; 12 of them have no alt text. "
        "Older pictures were not checked."
    )
    assert len(rows) == 13 and all(not r.raw.get("alt_text") for r in rows[1:])


def test_a_full_read_that_found_nothing_does_not_read_as_a_clean_library() -> None:
    rows = load_media(SiteContext("Radio", Library(900, bare_every=901)), "no_alt", {})  # type: ignore[arg-type]
    assert [r.kind for r in rows] == ["unread"]
    assert "0 of them have no alt text" in rows[0].detail


def test_a_library_read_to_its_end_has_no_note() -> None:
    api = Library(250, bare_every=50)
    rows = load_media(SiteContext("Radio", api), "no_alt", {})  # type: ignore[arg-type]
    assert len(rows) == 5 and all(r.kind == "media" for r in rows)
    with page_limit(100):  # View > Load All
        everything = load_media(SiteContext("Radio", Library(5000, bare_every=25)), "no_alt", {})  # type: ignore[arg-type]
    assert len(everything) == 200 and all(r.kind == "media" for r in everything)


def test_other_media_views_are_unchanged_by_the_cap() -> None:
    rows = load_media(SiteContext("Radio", Library(5000, bare_every=25)), "images", {})  # type: ignore[arg-type]
    assert len(rows) == 300 and all(r.kind == "media" for r in rows)
