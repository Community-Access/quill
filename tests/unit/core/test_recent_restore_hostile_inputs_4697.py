"""#4697 row 11: recent-documents limit and restore-point dates at the edges."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from quill.core import restore_points as rp
from quill.core.recent_documents import DEFAULT_LIMIT, LIMIT_MAX, clamp_limit


@pytest.mark.parametrize("value", [float("inf"), float("-inf"), float("nan")])
def test_non_finite_recent_limit_falls_back_to_the_default(value: float) -> None:
    assert clamp_limit(value) == DEFAULT_LIMIT


def test_finite_recent_limits_still_clamp() -> None:
    assert clamp_limit(1e9) == LIMIT_MAX
    assert clamp_limit("12") == 12


@pytest.fixture
def doc(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "data"))
    path = tmp_path / "story.md"
    path.write_text("x", encoding="utf-8")
    return path


def _rewrite_dates(doc: Path, dates: list[object]) -> None:
    index_path = rp._doc_dir(doc) / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    for entry, date in zip(index["entries"], dates, strict=True):
        entry["saved_at"] = date
    index_path.write_text(json.dumps(index), encoding="utf-8")


_BAD_DATES = [
    "0000-01-01T00:00:00+00:00",  # year 0: ValueError
    "garbage",
    "0001-01-01T00:00:00+00:00",  # OSError/OverflowError moving to local time
    "9999-12-31T23:59:59+00:00",
    17,
]


def test_unreadable_dates_are_skipped_and_the_good_version_is_kept(doc: Path) -> None:
    for n in range(len(_BAD_DATES) + 1):
        rp.record_restore_point(doc, f"draft {n}")
    good = datetime.now(UTC).isoformat()
    _rewrite_dates(doc, [*_BAD_DATES, good])

    points = rp.list_restore_points(doc)
    assert [p.saved_at for p in points] == [good]
    for point in points:
        point.saved_at_local  # noqa: B018 -- must not raise for anything listed
    rp.prune_restore_points(doc)  # must not raise either
    assert rp.read_restore_point(doc, points[0].content_hash) == f"draft {len(_BAD_DATES)}"


def test_naive_date_is_read_as_utc_and_survives_retention(doc: Path) -> None:
    for n in range(6):
        rp.record_restore_point(doc, f"draft {n}")
    _rewrite_dates(doc, ["2026-01-01T00:00:00"] * 6)
    points = rp.list_restore_points(doc)
    assert len(points) == 6
    assert points[0].saved_at_local.tzinfo is not None
    rp.prune_restore_points(doc)  # was TypeError: naive minus aware


def test_non_object_index_rows_are_ignored(doc: Path) -> None:
    rp.record_restore_point(doc, "draft one")
    index_path = rp._doc_dir(doc) / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    index["entries"] = [*index["entries"], "junk", 5, ["x"]]
    index_path.write_text(json.dumps(index), encoding="utf-8")

    assert len(rp.list_restore_points(doc)) == 1
    assert rp.record_restore_point(doc, "draft two") is not None
    assert len(rp.list_restore_points(doc)) == 2
