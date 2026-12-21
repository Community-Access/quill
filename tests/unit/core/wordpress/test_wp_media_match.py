"""Media use is matched by exact address or id, never by a stem substring (#3288, #3346)."""

from __future__ import annotations

import time
from datetime import UTC, datetime

from quill.core.wordpress.media_match import media_use_pattern
from quill.core.wordpress.workbench_across import SiteScan, kind_rows
from quill.core.wordpress.workbench_sweep import content_audit, media_housekeeping

_UP = "https://r.example/wp-content/uploads/2026/01"
_ESCAPED_UP = _UP.replace("/", r"\/")


def _scan(content: str, *, media: list[dict] | None = None) -> SiteScan:
    scan = SiteScan("Radio")
    scan.items = [
        {
            "id": 1,
            "type": "post",
            "status": "publish",
            "title": {"raw": "Post"},
            "content": {"raw": content},
            "link": "https://r.example/post",
            "author": 1,
        }
    ]
    scan.media = media or [{"id": 10, "source_url": f"{_UP}/logo.png", "mime_type": "image/png"}]
    return scan


def test_a_longer_file_name_does_not_count_as_using_the_shorter_one() -> None:
    scan = _scan(f'<img src="{_UP}/logo-dark.png">')
    rows = {r.key: r for r in kind_rows(scan, "media_usage")}
    assert rows["logo.png"].cell("used") == "not used anywhere"
    unused = {r.key for r in media_housekeeping(scan) if r.cell("problem") == "Used nowhere"}
    assert "10:unused" in unused


def test_the_exact_file_its_sized_copies_and_its_id_count_as_use() -> None:
    for content in (
        f'<img src="{_UP}/logo.png">',
        f'<img src="{_UP}/logo-300x200.png">',
        f'<img src="{_UP}/logo-scaled.png">',
        '<img class="wp-image-10">',
        '<!-- wp:image {"id":10,"sizeSlug":"large"} -->',
        '<img src="' + _ESCAPED_UP + r'\/logo.png">',
    ):
        scan = _scan(content)
        rows = {r.key: r for r in kind_rows(scan, "media_usage")}
        assert rows["logo.png"].cell("used") == "used on 1 page", content
        unused = {r.key for r in media_housekeeping(scan) if r.cell("problem") == "Used nowhere"}
        assert "10:unused" not in unused, content


def test_another_files_id_is_not_this_files_use() -> None:
    assert not media_use_pattern(f"{_UP}/logo.png", 10).search('<img class="wp-image-100">')
    assert not media_use_pattern("", 0).search("anything")


def test_a_large_site_is_audited_without_rebuilding_text_per_pair() -> None:
    scan = SiteScan("Radio")
    body = "word " * 80
    scan.items = [
        {
            "id": n,
            "type": "page",
            "status": "publish",
            "title": {"raw": f"Page {n}"},
            "content": {"raw": f"{body} /page-{n - 1} {_UP}/img-{n}.png"},
            "link": f"https://r.example/page-{n}",
            "modified_gmt": "2026-01-01T00:00:00",
        }
        for n in range(1, 301)
    ]
    scan.media = [
        {"id": n, "source_url": f"{_UP}/img-{n}.png", "mime_type": "image/png"}
        for n in range(1, 301)
    ]
    started = time.perf_counter()
    content_audit(scan, now=datetime(2026, 2, 1, tzinfo=UTC))
    media_housekeeping(scan)
    assert time.perf_counter() - started < 10.0
