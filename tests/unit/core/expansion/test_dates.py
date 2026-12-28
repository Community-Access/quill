"""One date engine: ${date} keeps its meaning, and formats and date maths work (IW-TPL-10/11)."""

from __future__ import annotations

import datetime

import pytest

from quill.core.abbreviations import resolve_expansion
from quill.core.expansion import dates
from quill.core.snippets import render_snippet

#: A Monday, a few days before a month end.
NOW = datetime.datetime(2026, 12, 28, 9, 5, 7)


@pytest.fixture(autouse=True)
def _united_states_region(monkeypatch: pytest.MonkeyPatch) -> None:
    patterns = {
        "short date": "M/d/yyyy",
        "long date": "dddd, MMMM d, yyyy",
        "short time": "h:mm tt",
        "long time": "h:mm:ss tt",
    }
    monkeypatch.setattr(dates, "region_provider", patterns.get)


@pytest.mark.parametrize(
    ("token", "expected"),
    [
        ("${date}", "December 28, 2026"),
        ("${time}", "09:05 AM"),
        ("${datetime}", "December 28, 2026 09:05 AM"),
        ("${date:yyyy-MM-dd}", "2026-12-28"),
        ("${date:dddd d MMMM}", "Monday 28 December"),
        ("${date:ddd d MMM yy}", "Mon 28 Dec 26"),
        ("${time:HH:mm}", "09:05"),
        ("${time:h:mm:ss t}", "9:05:07 A"),
        ("${date:'Week of' d MMMM}", "Week of 28 December"),
        ("${date:short}", "12/28/2026"),
        ("${date:long}", "Monday, December 28, 2026"),
        ("${time:short}", "9:05 AM"),
        ("${date:iso}", "2026-12-28"),
        ("${date+7d}", "January 04, 2027"),
        ("${date-1m:yyyy-MM-dd}", "2026-11-28"),
        ("${date+2 workdays:dddd}", "Wednesday"),
        ("${date:next monday; format=yyyy-MM-dd}", "2027-01-04"),
        ("${date:last friday:dddd d}", "Friday 25"),
        ("${date:tomorrow:d MMMM}", "29 December"),
        ("${time+30 minutes:HH:mm}", "09:35"),
        ("${date+1y:yyyy}", "2027"),
        ("${date+2w:d MMM}", "11 Jan"),
    ],
)
def test_each_form_types_the_right_text(token: str, expected: str) -> None:
    assert dates.resolve_dates(token, NOW) == expected


def test_a_month_step_stops_on_the_last_day_of_a_short_month() -> None:
    jan31 = datetime.datetime(2027, 1, 31)
    assert dates.resolve_dates("${date+1m:yyyy-MM-dd}", jan31) == "2027-02-28"
    assert dates.resolve_dates("${date+13m:yyyy-MM-dd}", jan31) == "2028-02-29"


def test_workdays_skip_the_weekend_both_ways() -> None:
    friday = datetime.datetime(2026, 12, 25)
    assert dates.resolve_dates("${date+1 workday:dddd d}", friday) == "Monday 28"
    assert dates.resolve_dates("${date+3 workdays:dddd d}", friday) == "Wednesday 30"
    monday = datetime.datetime(2026, 12, 28)
    assert dates.resolve_dates("${date-1 workday:dddd d}", monday) == "Friday 25"
    saturday = datetime.datetime(2026, 12, 26)
    assert dates.resolve_dates("${date+1 workdays:dddd}", saturday) == "Monday"


def test_next_and_last_never_mean_today() -> None:
    assert dates.resolve_dates("${date:next monday:d}", NOW) == "4"
    assert dates.resolve_dates("${date:last monday:d}", NOW) == "21"
    assert dates.resolve_dates("${date:this monday:d}", NOW) == "28"


def test_an_unreadable_token_stays_as_written_and_is_reported() -> None:
    assert dates.resolve_dates("${date+7x}", NOW) == "${date+7x}"
    problems = dates.date_problems("a ${date+7x} b ${date:no such option; colour=red}")
    assert len(problems) == 2
    assert "is not a unit of time" in problems[0]


def test_datefield_and_other_words_are_not_date_tokens() -> None:
    assert dates.resolve_dates("${datefield:Due} ${dates} ${timer}", NOW) == (
        "${datefield:Due} ${dates} ${timer}"
    )


def test_an_old_abbreviation_types_what_it_always_typed() -> None:
    text, _offset, _cursor = resolve_expansion("On ${date} at ${time}", now=NOW)
    assert text == "On December 28, 2026 at 09:05 AM"
    assert text == "On " + NOW.strftime("%B %d, %Y") + " at " + NOW.strftime("%I:%M %p")


def test_a_snippet_date_now_means_the_same_as_an_abbreviation_date() -> None:
    today = datetime.datetime.now()
    rendered = render_snippet("Date: ${date}", {})
    abbreviation, _o, _c = resolve_expansion("Date: ${date}")
    assert rendered.text == abbreviation == "Date: " + today.strftime("%B %d, %Y")


def test_a_snippet_time_keeps_its_twenty_four_hour_clock() -> None:
    assert dates.render_token("time", ":HH:mm", NOW) == "09:05"
    from quill.core.snippets import render_snippet_date

    assert render_snippet_date("time", NOW) == "09:05"
    assert render_snippet_date("date:yyyy", NOW) == "2026"


def test_snippet_date_variants_are_variables_not_questions() -> None:
    from quill.core.snippets import extract_placeholders

    kinds = {p.token: p.kind for p in extract_placeholders("${date:yyyy} ${date+7d} ${datetime}")}
    assert kinds == {"date:yyyy": "date", "date+7d": "date", "datetime": "date"}


def test_the_pattern_letters_are_documented() -> None:
    letters = {run for run, _description in dates.PATTERN_LETTERS}
    for run in ("d", "dd", "ddd", "dddd", "M", "MMMM", "yyyy", "HH", "mm", "tt"):
        assert run in letters


def test_a_time_cannot_name_a_day() -> None:
    with pytest.raises(dates.DateSyntaxError):
        dates.parse_date_token("time", ":next monday")
