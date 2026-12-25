"""The content audit finds who links to what in one pass over the text (#4713 row 34).

Every published item searched every other item's whole text for its own
address, the site's size squared. The index must report exactly what that
search did, including its quirks: "/news" is found inside "/newsletter", an
item's link to itself is not a place, and a draft's link still counts.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from quill.core.wordpress import workbench_sweep as ws
from quill.core.wordpress.workbench_across import SiteScan

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def _item(
    ident: int, slug: str, body: str, *, kind: str = "page", status: str = "publish"
) -> dict[str, Any]:
    return {
        "id": ident,
        "type": kind,
        "status": status,
        "title": {"raw": f"Item {ident}"},
        "link": f"https://r.example/{slug}/" if slug else "",
        "content": {"raw": body},
        "modified_gmt": "2026-11-01T00:00:00",
    }


def _scan() -> SiteScan:
    scan = SiteScan("Radio")
    scan.items = [
        _item(1, "news", '<p>See <a href="/about/">about</a> and /news/ itself.</p>'),
        _item(2, "about", '<p><a href="https://r.example/newsletter">letter</a></p>'),
        _item(3, "newsletter", "<p>No links here at all.</p>"),
        _item(4, "contact", "<p>Also nothing.</p>"),
        _item(5, "?p=5", '<p>plain <a href="https://r.example/?p=5">self</a></p>', kind="post"),
        _item(6, "hidden", '<p><a href="/contact">write</a> /?p=5</p>', status="draft"),
        _item(7, "", "<p>/contact again, from an item with no address.</p>"),
    ]
    return scan


def _naive_places(scan: SiteScan) -> dict[str, list[str]]:
    """What the audit reported before the index: a substring search per pair."""
    found: dict[str, list[str]] = {}
    for item in scan.items:
        if item.get("status") != "publish":
            continue
        path = ws._path(item)
        found[str(item["id"])] = [
            ws._title(other)
            for other in scan.items
            if other is not item and path and f"/{path}" in ws._text(other.get("content"))
        ]
    return found


def _orphans(rows: list[Any]) -> set[str]:
    return {r.key.split(":")[0] for r in rows if r.cell("problem") == "Nothing links to it"}


def test_the_index_reports_what_the_pairwise_search_did() -> None:
    scan = _scan()
    naive = _naive_places(scan)
    assert naive["1"] == ["Item 2"]  # "/news" inside "/newsletter", as before
    assert naive["4"] == ["Item 6", "Item 7"]  # a draft's link counts; order is the site's
    index = ws._link_index([ws._text(i.get("content")) for i in scan.items], 20)
    for item in scan.items:
        if item.get("status") != "publish" or not ws._path(item):
            continue
        holders = [scan.items[n] for n in ws._texts_with(index, ws._path(item))]
        places = [ws._title(o) for o in holders if o is not item]
        assert places == naive[str(item["id"])], item["id"]


def test_orphans_and_places_are_unchanged() -> None:
    scan = _scan()
    rows = ws.content_audit(scan, now=NOW)
    # 1 is linked by 2 (and itself); 2 by 1; 3 by 2; 4 by a draft. Nothing links to a
    # page only when no text at all holds its address.
    assert _orphans(rows) == set()
    scan.items[1] = _item(2, "about", "<p>Nothing now.</p>")
    rows = ws.content_audit(scan, now=NOW)
    assert _orphans(rows) == {"3"}  # 1 still names itself, as the old check allowed
    by_key = {r.key: r for r in rows}
    assert by_key["3:orphan"].raw["places"] == []


def test_the_text_is_indexed_once_however_many_items_there_are(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    scan = SiteScan("Radio")
    scan.items = [
        _item(n, f"page-{n}", f'<p><a href="/page-{n + 1}/">next</a></p>') for n in range(1, 201)
    ]
    calls: list[int] = []
    real = ws._link_index

    def counted(texts: Any, longest: int) -> Any:
        calls.append(len(texts))
        return real(texts, longest)

    monkeypatch.setattr(ws, "_link_index", counted)
    rows = ws.content_audit(scan, now=NOW)
    assert calls == [200]
    # "/page-1" is also the start of "/page-10" on, so nothing here is an orphan,
    # and every place the pairwise search named is still named.
    assert _orphans(rows) == set()
    naive = _naive_places(scan)
    for row in rows:
        assert row.raw["places"] == naive[row.key.split(":")[0]]
    assert naive["7"] == ["Item 6", *(f"Item {n}" for n in range(69, 79))]
