"""The calendar view expands each station's published local schedule independently."""

from datetime import UTC, datetime

from quill.core.radio import acb_calendar
from quill.core.radio.ics import parse_calendar


def _month(*fields):
    feed = "".join(f"BEGIN:VEVENT\n{row}\nEND:VEVENT\n" for row in fields)
    return acb_calendar._expanded(parse_calendar(feed), datetime(2026, 3, 4, tzinfo=UTC))


def test_weekday_and_dst_follow_the_programme_zone_with_named_exclusion():
    rows = _month(
        "DTSTART;TZID=America/Chicago:20260301T230000\n"
        "RRULE:FREQ=WEEKLY;BYDAY=SU;COUNT=4\n"
        "EXDATE;TZID=America/Chicago:20260315T230000\n"
        "EXDATE:20260323T040000Z"
    )
    assert [row.start for row in rows] == [
        datetime(2026, 3, 2, 5, tzinfo=UTC),
        datetime(2026, 3, 9, 4, tzinfo=UTC),
    ]
    assert all(row.start.tzinfo is UTC for row in rows)
    assert rows[-1].uid.endswith("@20260309T040000Z")


def test_invalid_timestamp_cannot_discard_other_programmes():
    rows = _month(
        "DTSTART;TZID=Asia/Tokyo:00010101T010000",
        "DTSTART:20260302T100000Z\nSUMMARY:News",
    )
    assert [row.summary for row in rows] == ["News"]


def test_invalid_repeat_preserves_valid_anchor_and_next_programme():
    rows = _month(
        "DTSTART:20260301T110000Z\nRRULE:FREQ=YEARLY;INTERVAL=10000\nSUMMARY:Annual",
        "DTSTART:20260302T100000Z\nSUMMARY:News",
    )
    assert [row.summary for row in rows] == ["Annual", "News"]
