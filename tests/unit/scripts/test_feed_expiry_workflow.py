"""The weekly look at the update lists' dates: early enough, and with no key."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from quill.tools import release_feed as rf
from scripts import feed_tool

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "feed-expiry.yml"


def test_the_check_looks_as_far_ahead_as_it_is_asked() -> None:
    first = min(datetime.fromisoformat(feed.expires_at) for feed in rf.all_feeds(ROOT))
    said: list[str] = []
    feed_tool.run(["expiry"], root=ROOT, now=first - timedelta(days=30), out=said.append)
    assert said == ["No feed expires within 14 days."]
    said.clear()
    feed_tool.run(
        ["expiry", "--days", "45"], root=ROOT, now=first - timedelta(days=30), out=said.append
    )
    assert said and all("expires in" in line for line in said)
    assert first.tzinfo is not None and first > datetime(2026, 1, 1, tzinfo=UTC)


def test_the_workflow_never_sees_the_signing_key() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "secrets." not in text
    assert "expiry --days 45" in text
