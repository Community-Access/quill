"""Both clocks by name, and the plain time style the bare ${time} follows."""

from __future__ import annotations

import datetime
from collections.abc import Iterator
from pathlib import Path

import pytest

from quill.core.expansion import dates, variables
from quill.core.expansion import settings as inkwell_settings
from quill.core.snippets import resolve_snippet_dates

NOW = datetime.datetime(2026, 12, 28, 14, 30)


@pytest.fixture(autouse=True)
def _as_before() -> Iterator[None]:
    dates.set_plain_time_style("as_before")
    yield
    dates.set_plain_time_style("as_before")


def test_the_two_clocks_by_name() -> None:
    assert dates.render_token("time", ":12-hour", NOW) == "2:30 PM"
    assert dates.render_token("time", ":24-hour", NOW) == "14:30"
    assert dates.render_token("time", ":12 hour", NOW) == "2:30 PM"
    assert dates.render_token("datetime", ":12-hour", NOW) == "December 28, 2026 2:30 PM"
    assert dates.render_token("datetime", ":24-hour", NOW) == "December 28, 2026 14:30"
    assert dates.render_token("time", "+30 minutes:24-hour", NOW) == "15:00"


def test_as_before_changes_nothing_anyone_wrote() -> None:
    assert dates.resolve_dates("${time}", NOW) == "02:30 PM"
    assert dates.resolve_dates("${datetime}", NOW) == "December 28, 2026 02:30 PM"
    assert resolve_snippet_dates("${time}", NOW) == "14:30"


@pytest.mark.parametrize(
    ("style", "abbreviation", "snippet"),
    [("12-hour", "2:30 PM", "2:30 PM"), ("24-hour", "14:30", "14:30")],
)
def test_a_chosen_style_reaches_abbreviations_and_snippets(
    style: str, abbreviation: str, snippet: str
) -> None:
    dates.set_plain_time_style(style)
    assert dates.resolve_dates("${time}", NOW) == abbreviation
    assert resolve_snippet_dates("${time}", NOW) == snippet
    assert dates.resolve_dates("${datetime}", NOW) == f"December 28, 2026 {abbreviation}"
    # A pattern written in the entry still wins over the style.
    assert dates.resolve_dates("${time:HH.mm}", NOW) == "14.30"


def test_windows_style_is_the_region_short_time(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        dates, "region_provider", lambda name: "H.mm" if name == "short time" else ""
    )
    dates.set_plain_time_style("windows")
    assert dates.resolve_dates("${time}", NOW) == "14.30"
    assert resolve_snippet_dates("${time}", NOW) == "14.30"


def test_an_unknown_style_is_as_before() -> None:
    assert dates.set_plain_time_style("sundial") == "as_before"
    assert dates.plain_time_style() == "as_before"


def test_the_setting_round_trips_and_applies(tmp_path: Path) -> None:
    assert inkwell_settings.PLAIN_TIME_STYLES == dates.PLAIN_TIME_STYLES
    settings = inkwell_settings.InkwellSettings()
    assert settings.plain_time_style == "as_before"
    settings.plain_time_style = "24-hour"
    inkwell_settings.save_settings(tmp_path, settings)
    assert dates.plain_time_style() == "24-hour"
    dates.set_plain_time_style("as_before")
    loaded = inkwell_settings.load_settings(tmp_path)
    assert loaded.plain_time_style == "24-hour"
    assert dates.plain_time_style() == "24-hour"


def test_a_damaged_style_reads_as_before(tmp_path: Path) -> None:
    path = inkwell_settings.settings_path(tmp_path)
    path.write_text('{"schema_version": 1, "plain_time_style": "sundial"}', encoding="utf-8")
    assert inkwell_settings.load_settings(tmp_path).plain_time_style == "as_before"


def test_insert_variable_offers_each_clock_with_an_example() -> None:
    rows = {v.name: v for _group, vs in variables.by_group() for v in vs}
    assert variables.insert_text(rows["Time, 12-hour"]) == ("${time:12-hour}", "")
    assert variables.insert_text(rows["Time, 24-hour"]) == ("${time:24-hour}", "")
    assert variables.insert_text(rows["Time, Windows short time"]) == ("${time:short}", "")
    assert "2:30 PM" in rows["Time, 12-hour"].description
    assert "14:30" in rows["Time, 24-hour"].description
