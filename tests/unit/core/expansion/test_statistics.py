"""Statistics you can listen to: the figures match a known library (IW-SR-8)."""

from __future__ import annotations

import datetime
import json
from pathlib import Path

from quill.core.abbreviations import Abbreviation
from quill.core.expansion import statistics as stats

_TODAY = datetime.date(2026, 12, 28)


def _entry(trigger: str, count: int, last: str = "", category: str = "") -> Abbreviation:
    return Abbreviation(
        id=trigger,
        abbreviation=trigger,
        expansion=f"{trigger} text",
        usage_count=count,
        last_used=last,
        category=category,
    )


def test_characters_and_minutes_follow_five_to_a_word_at_fifty_a_minute() -> None:
    assert stats.characters_saved("btw", "by the way") == 7
    assert stats.characters_saved("long trigger", "x") == 0
    # 412 expansions saving 23 characters each: 9476 / 5 / 50 = 37.9, about 38.
    assert stats.minutes_saved(412 * 23) == 38


def test_the_report_matches_a_known_library() -> None:
    log = stats.UsageLog()
    for _ in range(412):
        log.record(23, today=_TODAY)
    log.days["2026-12-01"] = [10, 500]  # an earlier week, not counted in this one
    entries = [
        _entry("sig", 300, "2026-12-27T10:00:00+00:00"),
        _entry("addr", 112, "2026-12-20T10:00:00+00:00"),
        _entry("old", 4, "2026-08-01T10:00:00+00:00"),
        _entry("never", 0),
        _entry("teh", 50, "2026-12-27T10:00:00+00:00", category="AutoCorrect"),
    ]
    text = stats.report(entries, log, today=_TODAY)
    lines = text.splitlines()
    assert lines[0] == (
        "This week you expanded 412 times, about 38 minutes of typing saved at 50 words a minute."
    )
    assert lines[1] == "Since 1 December 2026: 422 times, about 40 minutes saved."
    assert "Most used, 3 of 3 used:" in lines
    assert lines.index("sig: 300 times") < lines.index("addr: 112 times")
    assert "Not used in 90 days, 2:" in lines
    assert "never: never used" in lines
    assert "old: last used 2026-08-01" in lines
    assert not any("teh" in line for line in lines)  # AutoCorrect is not an abbreviation


def test_an_empty_library_says_so_in_words() -> None:
    text = stats.report([], stats.UsageLog(), today=_TODAY)
    assert text.splitlines()[0] == "No expansions this week yet."
    assert "No abbreviation has been used yet." in text


def test_the_log_keeps_counts_only_and_round_trips(tmp_path: Path) -> None:
    log = stats.UsageLog()
    log.record(7, today=_TODAY)
    log.record(3, today=_TODAY)
    stats.save_log(tmp_path, log)
    raw = json.loads((tmp_path / stats.STATISTICS_FILENAME).read_text(encoding="utf-8"))
    assert raw["days"] == {"2026-12-28": [2, 10]}
    assert stats.load_log(tmp_path).days == {"2026-12-28": [2, 10]}


def test_old_rows_go_and_a_damaged_file_loads_empty(tmp_path: Path) -> None:
    log = stats.UsageLog({"2024-01-01": [1, 1]})
    log.record(1, today=_TODAY)
    assert list(log.days) == ["2026-12-28"]
    (tmp_path / stats.STATISTICS_FILENAME).write_text('{"days": {"x": "y"}}', encoding="utf-8")
    assert stats.load_log(tmp_path).days == {}
