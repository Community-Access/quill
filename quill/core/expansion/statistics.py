"""Statistics you can listen to (IW-SR-8).

"This week you expanded 412 times, about 38 minutes of typing saved at 50
words a minute": characters saved, five to a word, at 50 words a minute. Then
the most-used entries, and those not used in 90 days, to tidy a long library.
A plain-text report, read line by line, never a chart.

What is kept is counts only, one row a day: how many expansions and how many
characters they saved. Never a trigger, never a word of text, so the file
says nothing about what anybody wrote. Rows older than :data:`KEEP_DAYS` are
dropped as new ones are added. The most-used list and "not used" come from
the library's own counts (``usage_count``, ``last_used``), which QUILL's
editor keeps too.

Pure and wx-free; :func:`load_log` and :func:`save_log` are the only I/O, and
the save is atomic.
"""

from __future__ import annotations

import datetime
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "KEEP_DAYS",
    "STATISTICS_FILENAME",
    "UNUSED_DAYS",
    "UsageLog",
    "characters_saved",
    "load_log",
    "minutes_saved",
    "report",
    "save_log",
]

STATISTICS_FILENAME = "inkwell_statistics.json"
#: How many days of counts are kept.
KEEP_DAYS = 400
#: An entry not used for this long is listed for tidying.
UNUSED_DAYS = 90
#: How many entries the most-used list names.
TOP_COUNT = 10
_FORMAT = "quill-inkwell-statistics"
_MONTHS = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip
_CHARS_PER_WORD = 5
_WORDS_PER_MINUTE = 50


def characters_saved(trigger: str, text: str) -> int:
    """What one expansion saved: its text, less the trigger typed for it."""
    return max(0, len(text) - len(trigger))


def minutes_saved(characters: int) -> int:
    """Whole minutes of typing, five characters to a word at 50 words a minute."""
    return round(max(0, characters) / _CHARS_PER_WORD / _WORDS_PER_MINUTE)


@dataclass
class UsageLog:
    """``{"2026-12-28": [expansions, characters saved]}``, a row a day."""

    days: dict[str, list[int]] = field(default_factory=dict)

    def record(self, saved: int, *, today: datetime.date) -> None:
        row = self.days.setdefault(today.isoformat(), [0, 0])
        row[0] += 1
        row[1] += max(0, int(saved))
        cutoff = (today - datetime.timedelta(days=KEEP_DAYS)).isoformat()
        for day in [d for d in self.days if d < cutoff]:
            del self.days[day]

    def totals(self, start: datetime.date, end: datetime.date) -> tuple[int, int]:
        """``(expansions, characters saved)`` from *start* to *end*, both included."""
        first, last = start.isoformat(), end.isoformat()
        expansions = characters = 0
        for day, (count, saved) in self.days.items():
            if first <= day <= last:
                expansions += count
                characters += saved
        return expansions, characters


def load_log(data_dir: Path) -> UsageLog:
    """The log on disk, or an empty one when there is none or it is unreadable."""
    from quill.core.storage import read_json_or_default

    raw = read_json_or_default(Path(data_dir) / STATISTICS_FILENAME, {})
    days: dict[str, list[int]] = {}
    rows = raw.get("days", {}) if isinstance(raw, dict) else {}
    if isinstance(rows, dict):
        for day, row in rows.items():
            if _is_day(day) and isinstance(row, list) and len(row) == 2:
                if all(isinstance(v, int) and not isinstance(v, bool) for v in row):
                    days[day] = [max(0, row[0]), max(0, row[1])]
    return UsageLog(days)


def save_log(data_dir: Path, log: UsageLog) -> None:
    from quill.core.storage import write_json_atomic

    write_json_atomic(
        Path(data_dir) / STATISTICS_FILENAME, {"format": _FORMAT, "version": 1, "days": log.days}
    )


def _is_day(value: object) -> bool:
    try:
        datetime.date.fromisoformat(str(value))
    except ValueError:
        return False
    return True


def _times(count: int) -> str:
    return "once" if count == 1 else "twice" if count == 2 else f"{count} times"


def _minutes(minutes: int) -> str:
    if minutes < 1:
        return "less than a minute"
    return "1 minute" if minutes == 1 else f"{minutes} minutes"


def _last_used(entry: Any) -> datetime.date | None:
    stamp = str(getattr(entry, "last_used", "") or "")
    if not stamp:
        return None
    try:
        return datetime.datetime.fromisoformat(stamp).date()
    except ValueError:
        return None


def report(entries: Iterable[Any], log: UsageLog, *, today: datetime.date) -> str:
    """The whole report, as lines of plain text."""
    entries = [e for e in entries if getattr(e, "category", "") != "AutoCorrect"]
    week_start = today - datetime.timedelta(days=6)
    week, week_chars = log.totals(week_start, today)
    lines: list[str] = []
    if week:
        lines.append(
            f"This week you expanded {_times(week)}, about {_minutes(minutes_saved(week_chars))} "
            "of typing saved at 50 words a minute."
        )
    else:
        lines.append("No expansions this week yet.")
    if log.days:
        first = min(log.days)
        total, total_chars = log.totals(datetime.date.fromisoformat(first), today)
        since = datetime.date.fromisoformat(first)
        month = _MONTHS[since.month - 1]  # not strftime, which follows the locale
        lines.append(
            f"Since {since.day} {month} {since.year}: "
            f"{_times(total)}, about {_minutes(minutes_saved(total_chars))} saved."
        )
    used = sorted(
        (e for e in entries if getattr(e, "usage_count", 0) > 0),
        key=lambda e: (-e.usage_count, e.abbreviation.lower()),
    )
    lines.append("")
    if used:
        lines.append(f"Most used, {min(len(used), TOP_COUNT)} of {len(used)} used:")
        for entry in used[:TOP_COUNT]:
            lines.append(f"{entry.abbreviation}: {_times(entry.usage_count)}")
    else:
        lines.append("No abbreviation has been used yet.")
    cutoff = today - datetime.timedelta(days=UNUSED_DAYS)
    stale = sorted(
        (e for e in entries if (_last_used(e) or datetime.date.min) < cutoff),
        key=lambda e: e.abbreviation.lower(),
    )
    lines.append("")
    if stale:
        lines.append(f"Not used in {UNUSED_DAYS} days, {len(stale)}:")
        for entry in stale:
            when = _last_used(entry)
            lines.append(
                f"{entry.abbreviation}: never used"
                if when is None
                else f"{entry.abbreviation}: last used {when.isoformat()}"
            )
    else:
        lines.append(f"Every abbreviation has been used in the last {UNUSED_DAYS} days.")
    return "\n".join(lines)
