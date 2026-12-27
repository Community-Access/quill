"""GATE-PLAINNOTES over the committed files, and the publishers that run it.

Published release notes and news are plain text (``docs/release/RELEASE.md``):
every box that shows them is a plain-text box a screen reader reads verbatim.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from quill.core.updater.feed import FeedRelease
from quill.core.updater.feed_publish import new_feed, plain_releases, refresh
from quill.tools import plain_notes_audit as gate

ROOT = Path(__file__).resolve().parents[3]


def test_the_committed_catalogue_news_and_feeds_are_plain() -> None:
    problems, _warnings = gate.audit(ROOT)
    assert problems == []


def test_pending_feeds_would_come_out_plain_when_refreshed() -> None:
    """refresh_all re-signs every feed through ``refresh``, which converts the notes."""
    from quill.core.updater.feed import parse_feed

    for key in sorted(gate.PENDING_RESIGN):
        path = gate.FEEDS / f"{key}.json"
        if not path.is_file():
            continue
        feed = refresh(parse_feed(path.read_bytes()), datetime(2026, 12, 26, tzinfo=UTC))
        assert gate.feed_problems(json.loads(feed.to_bytes())) == [], key


def test_the_pending_list_names_real_feeds() -> None:
    present = {path.stem for path in gate.FEEDS.glob("*.json")}
    assert gate.PENDING_RESIGN <= present


def test_catalogue_problems_name_the_field() -> None:
    payload = {
        "apps": [{"key": "weather", "release_notes": [{"version": "3.2.2", "notes": "# Hi"}]}],
        "news": [{"id": "n1", "title": "T", "body": "**x**"}],
    }
    found = gate.catalogue_problems(payload)
    assert any("weather 3.2.2 notes" in line and "heading" in line for line in found)
    assert any("news n1 body" in line and "bold" in line for line in found)


def test_refresh_makes_feed_notes_plain() -> None:
    release = FeedRelease(
        version="1.0.0",
        tag="t",
        channels=("beta",),
        notes_summary="## New\r\n\r\n- **One** [guide](https://x.org)\r\n",
    )
    from dataclasses import replace

    feed = replace(new_feed("weather", "Quill Weather"), releases=(release,))
    assert plain_releases(feed).releases[0].notes_summary == "New\n\n- One guide (https://x.org)"
    assert refresh(feed, datetime.now(UTC)).releases[0].notes_summary == (
        "New\n\n- One guide (https://x.org)"
    )


def test_write_feed_refuses_nothing_once_plain(tmp_path: Path) -> None:
    from dataclasses import replace

    from quill.tools.release_feed import write_feed

    release = FeedRelease(
        version="1.0.0", tag="t", channels=("beta",), notes_summary="# Head\n\n**b**"
    )
    feed = replace(new_feed("weather", "Quill Weather"), releases=(release,))
    path = write_feed(feed, seed=None, root=tmp_path)
    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["releases"][0]["notes_summary"] == "Head\n\nb"


def test_the_catalogue_builder_refuses_markup(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_quillville_catalog", ROOT / "scripts" / "build_quillville_catalog.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    real = module.fresh_catalogue

    def marked(signs: object = None) -> dict[str, object]:
        payload = real(signs)  # type: ignore[arg-type]
        payload["news"] = [{"id": "x", "title": "T", "body": "## Marked up"}]
        return payload

    monkeypatch.setattr(module, "fresh_catalogue", marked)
    out = tmp_path / "catalog.json"
    assert (
        module.main([
            "--output",
            str(out),
            "--signs-output",
            str(tmp_path / "s.json"),
            "--pages-output",
            str(tmp_path / "news"),
        ])
        == 1
    )
    assert not out.exists()


def test_release_md_states_the_rule() -> None:
    text = (ROOT / "docs" / "release" / "RELEASE.md").read_text(encoding="utf-8")
    assert "Published notes are plain text" in text
    assert "plain_notes_audit" in text
