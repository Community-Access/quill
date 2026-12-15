"""Date filters for QuillBeacon's search grammar: ``added:``, ``modified:``, ``opened:``.

A value names a span of local time, and the filter keeps bookmarks whose date
falls inside it:

* ``today``, ``yesterday``;
* ``thisweek`` and ``lastweek`` (weeks start on Monday), ``thismonth`` and
  ``lastmonth``;
* ``last7days``, ``last30days`` -- any number: today and the days before it;
* a day ``2026-03-14``, a month ``2026-03`` or a year ``2026``;
* ``before:`` or ``after:`` any of those, such as ``added:before:2026`` (strictly
  before the span starts) or ``opened:after:lastweek`` (once the span is over);
* ``never``, for ``opened:`` -- bookmarks you have not opened yet.

Dates are stored as milliseconds since the epoch (``db.py``), so a span is a
half-open ``[start, end)`` range in milliseconds; ``None`` at either end means
unbounded. wx-free and unit-testable: every function takes *now*.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

#: The grammar key -> the ``beacons`` column it filters.
COLUMNS = {"added": "b.date_added", "modified": "b.updated", "opened": "b.last_opened"}

_LAST_DAYS = re.compile(r"^last(\d{1,4})days?$")
_DAY = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_MONTH = re.compile(r"^(\d{4})-(\d{1,2})$")
_YEAR = re.compile(r"^(\d{4})$")


@dataclass(frozen=True)
class DateFilter:
    """One date filter: *column* inside ``[start, end)``, or never set when *never*."""

    column: str
    start: int | None = None
    end: int | None = None
    never: bool = False

    def sql(self) -> tuple[str, list[int]]:
        """The SQL condition (starting ``AND``) and its arguments."""
        if self.never:
            return f"AND {self.column} IS NULL", []
        parts, args = [], []
        if self.start is not None:
            parts.append(f"{self.column} >= ?")
            args.append(self.start)
        if self.end is not None:
            parts.append(f"{self.column} < ?")
            args.append(self.end)
        return "AND " + " AND ".join(parts), args


def day_start_ms(day: date) -> int:
    """Local midnight at the start of *day*, in epoch milliseconds."""
    return int(datetime.combine(day, time.min).timestamp() * 1000)


def _month_start(year: int, month: int) -> date:
    year += (month - 1) // 12
    month = (month - 1) % 12 + 1
    return date(year, month, 1)


def span(value: str, now: datetime) -> tuple[date, date] | None:
    """The days ``[first, after_last)`` *value* names, or None when it names none."""
    v = value.strip().lower().replace("-", "") if not value[:1].isdigit() else value.strip()
    today = now.date()
    if v == "today":
        return today, today + timedelta(days=1)
    if v == "yesterday":
        return today - timedelta(days=1), today
    if v in ("thisweek", "lastweek"):
        monday = today - timedelta(days=today.weekday())
        if v == "lastweek":
            monday -= timedelta(days=7)
        return monday, monday + timedelta(days=7)
    if v in ("thismonth", "lastmonth"):
        first = _month_start(today.year, today.month - (v == "lastmonth"))
        return first, _month_start(first.year, first.month + 1)
    m = _LAST_DAYS.match(v)
    if m and int(m.group(1)) > 0:
        return today - timedelta(days=int(m.group(1)) - 1), today + timedelta(days=1)
    try:
        if m := _DAY.match(v):
            first = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            return first, first + timedelta(days=1)
        if m := _MONTH.match(v):
            first = date(int(m.group(1)), int(m.group(2)), 1)
            return first, _month_start(first.year, first.month + 1)
        if m := _YEAR.match(v):
            return date(int(m.group(1)), 1, 1), date(int(m.group(1)) + 1, 1, 1)
    except ValueError:  # 2026-02-30, month 13
        return None
    return None


def parse(key: str, value: str, now: datetime | None = None) -> DateFilter | None:
    """The filter ``key:value`` asks for, or None when *value* is not a date we know."""
    column = COLUMNS.get(key)
    if column is None or not value:
        return None
    now = now or datetime.now()
    low = value.lower()
    if low == "never":
        return DateFilter(column, never=True)
    for word in ("before:", "after:"):
        if low.startswith(word):
            days = span(value[len(word) :], now)
            if days is None:
                return None
            if word == "before:":
                return DateFilter(column, end=day_start_ms(days[0]))
            return DateFilter(column, start=day_start_ms(days[1]))
    days = span(value, now)
    if days is None:
        return None
    return DateFilter(column, start=day_start_ms(days[0]), end=day_start_ms(days[1]))
