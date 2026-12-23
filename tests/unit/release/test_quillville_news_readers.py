"""The family's messages still read in the builds that already shipped (GATE-UPGRADE).

Quill Weather 3.0.2-3.1.1 and QUILL Scan 1.0.0-1.2.0 carry the 2026-12-09
QuillVille catalogue parser in their runtime
(``frozen_readers/quillville_catalog_2026_12_09.py``). It reads a message's id,
date, title, summary and url by name and looks at nothing else. These tests
hand it what today's build publishes -- a tip, a body, a second link -- and
check it reads every message as plain news by its summary, rather than
refusing the catalogue.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from quill.core.quillville.catalog import SCHEMA_VERSION, parse_catalogue
from quill.core.quillville.news_schema import page_url

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLISHED = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"


def _frozen() -> ModuleType:
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    return importlib.import_module("frozen_readers.quillville_catalog_2026_12_09")


def _today_messages() -> list[dict[str, Any]]:
    """One of each new thing today's publisher can write."""
    return [
        {
            "id": "2026-12-23-tip",
            "kind": "tip",
            "date": "2026-12-23",
            "title": "A tip",
            "summary": "Press F6 for the status bar.",
            "url": page_url("2026-12-23-tip"),
            "show_in": ["quillville", "family_news"],
        },
        {
            "id": "2026-12-22-long",
            "kind": "notice",
            "date": "2026-12-22",
            "ends": "2027-01-31",
            "title": "A notice with a body",
            "summary": "The short version.",
            "body": "The first paragraph.\n\nThe second paragraph.",
            "url": page_url("2026-12-22-long"),
            "more_url": "https://community-access.github.io/quill/weather/",
            "more_label": "the Quill Weather page",
            "show_in": ["quillville"],
        },
    ]


def test_the_shipped_reader_reads_todays_published_news() -> None:
    old = _frozen()
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    news = old.parse_remote_catalogue(published).news
    assert news is not None
    assert [item.id for item in news] == [item["id"] for item in published["news"]]
    assert all(item.url.startswith("https://") for item in news)


def test_the_shipped_reader_shows_a_tip_and_a_body_as_news_by_their_summary() -> None:
    old = _frozen()
    raw = {"schema": SCHEMA_VERSION, "apps": [], "news": _today_messages()}
    tip, long = old.parse_catalogue(raw).news
    # It has no idea of kinds: a tip, like a notice, is plain news to it.
    assert not hasattr(tip, "kind") and not hasattr(long, "body")
    assert tip.summary == "Press F6 for the status bar."
    assert long.summary == "The short version."  # the body is ignored, not refused
    assert long.url == page_url("2026-12-22-long")


def test_todays_reader_reads_the_same_catalogue_whole() -> None:
    raw = {"schema": SCHEMA_VERSION, "apps": [], "news": _today_messages()}
    tip, long = parse_catalogue(raw).news
    assert tip.kind == "tip"
    assert long.body == "The first paragraph.\n\nThe second paragraph."
    assert long.more_label == "the Quill Weather page"


def test_the_shipped_reader_ignores_each_apps_release_notes() -> None:
    """``release_notes`` (update_notes.py) is a field the 2026-12-09 reader never
    knew: it reads every row as before, so no shipped QuillVille refuses the list."""
    old = _frozen()
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    assert any(row.get("release_notes") for row in published["apps"])
    remote = old.parse_remote_catalogue(published)
    assert [patch["key"] for patch in remote.apps] == [row["key"] for row in published["apps"]]
    assert all("release_notes" not in patch for patch in remote.apps)
    whole = old.parse_catalogue(published)
    assert {app.key for app in whole.apps} == {row["key"] for row in published["apps"]}
