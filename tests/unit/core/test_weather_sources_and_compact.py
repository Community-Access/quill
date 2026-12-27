"""Weather 3.0.1: every section names its source, the history agrees with the
record, the forecast "now" figure is labelled, and the compact report style.

Two readers prompted these. A reader with NVDA who works with weather data saw
a record high of 74 beside a 20-year history whose warmest was 70, and an
observed 60 beside a forecast "now: 66", and asked which to believe. A braille
reader on a 40-cell display asked for one figure to a line.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from quill.core.weather import acis, history_service, history_text, nowcast, report_extras
from quill.core.weather.history_cache import DayRecord
from quill.core.weather.models import (
    CurrentConditions,
    DailyOutlook,
    ForecastPeriod,
    WeatherLocation,
    WeatherReport,
)
from quill.core.weather.render_fields import current_conditions_fields
from quill.core.weather.settings import WeatherSettings, load_settings, save_settings
from quill.ui.weather import report_text

NOTE = "Figures in different sections can differ because they come from different sources."
CHECKED = datetime(2026, 12, 6, 20, 0, tzinfo=UTC)  # 3 PM in New York


def _us_report(**extra: object) -> WeatherReport:
    report = WeatherReport(
        location=WeatherLocation(display_name="Asheville", latitude=35.4, longitude=-82.5),
        current=CurrentConditions(
            temperature_f=60.0,
            text_description="Clear",
            humidity_percent=50.0,
            wind_speed_mph=5.0,
            wind_direction="W",
            station_id="KAVL",
            station_name="Asheville Regional Airport",
            observed_at="2026-12-06T19:54:00+00:00",
        ),
        periods=[
            ForecastPeriod(
                name="Tonight", temperature=45, temperature_unit="F", short_forecast="Clear"
            )
        ],
        daily=[
            DailyOutlook(
                date="2026-12-06",
                weekday="Sunday",
                high_temp=66,
                low_temp=40,
                temperature_unit="F",
                condition="Clear",
                sunrise="7:20 AM",
                sunset="5:15 PM",
            )
        ],
        office="GSP",
        time_zone="America/New_York",
    )
    for key, value in extra.items():
        setattr(report, key, value)
    return report


# -- part 2: sources -------------------------------------------------------------


def test_the_observation_names_its_station_time_and_service() -> None:
    text = report_text.compose("Asheville", _us_report(), WeatherSettings(), CHECKED).text
    assert (
        "Observed at Asheville Regional Airport (KAVL), 2:54 PM (National Weather Service)." in text
    )
    assert "Forecast from the National Weather Service, office GSP." in text
    assert "Daily outlook, 1 days (Open-Meteo):" in text


def test_a_station_without_a_name_uses_the_verified_identifier() -> None:
    report = _us_report()
    assert report.current is not None
    report.current.station_name = ""
    text = report_text.compose("Asheville", report, WeatherSettings(), CHECKED).text
    assert "Observed at station KAVL, 2:54 PM" in text


def test_an_older_reading_says_its_date() -> None:
    later = CHECKED + timedelta(days=1)
    text = report_text.compose("Asheville", _us_report(), WeatherSettings(), later).text
    assert "Observed at Asheville Regional Airport (KAVL), December 6 at 2:54 PM" in text


def test_figures_the_station_does_not_report_are_credited_to_open_meteo() -> None:
    text = report_text.compose("Asheville", _us_report(), WeatherSettings(), CHECKED).text
    assert "Sunrise and sunset: Open-Meteo." in text


def test_the_worldwide_model_is_not_called_an_observation() -> None:
    report = WeatherReport(
        location=WeatherLocation(display_name="Oslo", latitude=59.9, longitude=10.7),
        current=CurrentConditions(temperature_f=30.0, observed_at="2026-12-06T14:00"),
    )
    text = report_text.compose("Oslo", report, WeatherSettings(), CHECKED).text
    assert "Estimated for this location by the Open-Meteo forecast model" in text
    assert "Observed at" not in text


# -- part 4: the note ------------------------------------------------------------


def test_the_note_is_shown_once_when_two_sources_give_figures() -> None:
    text = report_text.compose("Asheville", _us_report(), WeatherSettings(), CHECKED).text
    assert text.count(NOTE) == 1


def test_no_note_when_one_source_gives_every_figure() -> None:
    report = WeatherReport(
        location=WeatherLocation(display_name="Oslo", latitude=59.9, longitude=10.7),
        current=CurrentConditions(temperature_f=30.0),
        daily=_us_report().daily,
    )
    text = report_text.compose("Oslo", report, WeatherSettings(), CHECKED).text
    assert NOTE not in text


# -- part 5: the "now" figure ------------------------------------------------------


def _cast() -> nowcast.Nowcast:
    hours = [nowcast.Hour(f"2026-12-06T{15 + i}:00", 66.0 + i, 10, 0, 5.0) for i in range(4)]
    return nowcast.Nowcast(hours=hours)


def test_the_glance_figure_is_labelled_a_forecast() -> None:
    text = nowcast.glance_text(_cast())
    assert text.startswith("Forecast through 6 PM: 66 this hour, rising to 69.")
    assert " now" not in text


def test_with_a_fresh_observation_the_glance_drops_its_figure() -> None:
    text = nowcast.glance_text(_cast(), first_figure=False)
    assert text.startswith("Forecast through 6 PM: rising to 69.")
    assert "66" not in text


def test_fresh_means_a_station_reading_under_an_hour_old() -> None:
    report = _us_report()
    taken = datetime.fromisoformat("2026-12-06T19:54:00+00:00").timestamp()
    assert report_extras.fresh_observation(report, now=taken + 30 * 60)
    assert not report_extras.fresh_observation(report, now=taken + 61 * 60)
    assert report.current is not None
    report.current.station_id = ""  # a model's estimate, not a reading
    assert not report_extras.fresh_observation(report, now=taken + 60)


def test_extras_choose_the_glance_by_freshness() -> None:
    extras = report_extras.Extras(glance="with figure", glance_later="without")
    assert extras.lines() == ["with figure"]
    assert extras.lines(fresh_observation=True) == ["without"]


# -- part 6: compact ---------------------------------------------------------------


def test_compact_puts_one_figure_on_each_line() -> None:
    settings = WeatherSettings(report_style="compact")
    text = report_text.compose("Asheville", _us_report(), settings, CHECKED).text
    lines = text.splitlines()
    assert "Current conditions" in lines
    assert "Temperature: 60 degrees Fahrenheit" in lines
    assert "Sky: Clear" in lines
    assert "Humidity: 50 percent" in lines
    assert "Wind: from the west at 5 miles per hour" in lines
    assert "Sunrise: 7:20 AM" in lines and "Sunset: 5:15 PM" in lines
    assert "Tonight: 45 degrees Fahrenheit, Clear." in lines
    assert "Right now it is 60" not in text


def test_compact_follows_the_same_switches_as_the_sentences() -> None:
    report = _us_report()
    assert report.current is not None
    settings = WeatherSettings(report_style="compact", show_humidity=False, show_wind=False)
    labels = [label for label, _ in current_conditions_fields(report.current, None, settings)]
    assert labels == ["Temperature", "Sky"]


def test_compact_report_fields_are_one_to_a_line() -> None:
    report = _us_report(
        extras=["Wind gusts: 20 miles per hour.\nDew point: 40 degrees."],
        extra_sources=["Open-Meteo"],
    )
    text = report_text.compose(
        "Asheville", report, WeatherSettings(report_style="compact"), CHECKED
    ).text
    lines = text.splitlines()
    assert "From the Open-Meteo forecast for this location:" in lines
    assert "Wind gusts: 20 miles per hour." in lines and "Dew point: 40 degrees." in lines


def test_the_report_style_is_saved_and_a_stray_value_is_sentences(tmp_path) -> None:
    save_settings(tmp_path, WeatherSettings(report_style="compact"))
    assert load_settings(tmp_path).report_style == "compact"
    assert WeatherSettings(report_style="tiny").normalized().report_style == "sentences"


# -- part 3: the history agrees with the record -----------------------------------


def test_acis_records_carry_each_year_at_the_station() -> None:
    reply = {
        "data": [
            ["2013-12-05", "70", "70", "56", "56", "0.00", "0.0"],
            ["2010-12-05", "36", "36", "18", "18", "T", "T"],
            ["2011-12-05", "M", "M", "M", "M", "M", "M"],
        ],
        "smry": [["70", "2013-12-05"], ["36", "2010-12-05"]],
    }
    station = acis.Station("03812", "ASHEVILLE", 35.4, -82.5, 1946, 0.3)
    out = acis.records(station, 12, 5, today=date(2026, 12, 6), get=lambda _url: reply)
    years = out["years"]
    assert set(years) == {"2013", "2010"}  # 2011 reported nothing
    assert round(years["2013"]["high_c"], 1) == round((70 - 32) * 5 / 9, 1)
    assert round(out["warmest_high"]["value"], 1) == round(years["2013"]["high_c"], 1)


def test_the_years_come_from_the_station_where_it_reported() -> None:
    wanted = [date(2025, 12, 5), date(2024, 12, 5), date(1940, 12, 5)]
    model = [
        DayRecord("2025-12-05", code=3, high_c=10.0, wind_max_kmh=12.0),
        DayRecord("2024-12-05", code=1, high_c=11.0),
        DayRecord("1940-12-05", code=2, high_c=9.0),
    ]
    years = {
        "2025": {"high_c": 21.1, "low_c": 5.0, "precip_mm": 0.0, "snow_cm": 0.0},
        "2024": {"high_c": 12.0, "low_c": 1.0, "precip_mm": 2.0, "snow_cm": 0.0},
    }
    rows = history_service.station_rows(model, years, wanted)
    assert [r.source for r in rows] == ["station", "station", "archive"]
    assert rows[0].high_c == 21.1 and rows[0].code == 3 and rows[0].wind_max_kmh == 12.0


def test_a_forecast_row_for_today_is_kept() -> None:
    today = [DayRecord("2026-12-06", high_c=15.0, source="recent")]
    rows = history_service.station_rows(today, {"2026": {"high_c": 1.0}}, [date(2026, 12, 6)])
    assert rows[0].source == "recent" and rows[0].high_c == 15.0


def test_station_years_cannot_disagree_with_the_record() -> None:
    climate = history_text.Climate(
        "Asheville Regional Airport",
        None,
        {"since": 1946, "warmest_high": {"value": 23.3, "year": 2021}},
    )
    rows = [
        DayRecord(
            f"{year}-12-05", high_c=23.3 if year == 2021 else 15.0, low_c=2.0, source="station"
        )
        for year in range(2006, 2026)
    ]
    summary = history_text.same_date_summary(
        "Asheville", 12, 5, rows, today=date(2026, 12, 6), unit="F", climate=climate
    )
    assert "warmest high 74 in 2021" in summary
    assert "At Asheville Regional Airport, in the 20 years looked up: warmest 74" in summary
    assert (
        "Records and normals: Asheville Regional Airport (NOAA Regional Climate Centers)."
        in summary
    )
    assert "Each year's figures: Asheville Regional Airport" in summary
    assert NOTE not in summary  # one source for every figure


def test_outside_the_us_the_history_names_era5_and_has_no_note() -> None:
    rows = [DayRecord(f"{year}-12-05", high_c=5.0, low_c=0.0) for year in range(2015, 2026)]
    summary = history_text.same_date_summary("Oslo", 12, 5, rows, today=date(2026, 12, 6), unit="C")
    assert "Each year's figures: ERA5 reanalysis for this location (Open-Meteo)." in summary
    assert NOTE not in summary


def test_station_records_beside_reanalysis_years_carry_the_note() -> None:
    climate = history_text.Climate("Asheville Regional Airport", None, {"since": 1946})
    rows = [DayRecord(f"{year}-12-05", high_c=5.0, low_c=0.0) for year in range(2015, 2026)]
    summary = history_text.same_date_summary(
        "Asheville", 12, 5, rows, today=date(2026, 12, 6), unit="F", climate=climate
    )
    assert summary.count(NOTE) == 1


def test_forecast_views_use_the_saved_style_and_distinguish_zero_from_missing() -> None:
    from quill.core.weather.models import HourlyPeriod

    report = _us_report(hourly=[HourlyPeriod("3 PM", 60, "F", "Clear", 0)])
    compact = WeatherSettings(report_style="compact")
    sentences = WeatherSettings(report_style="sentences")
    hourly = report_text.compose_view("Asheville", report, compact, "hourly", CHECKED)
    daily = report_text.compose_view("Asheville", report, compact, "daily", CHECKED)
    assert "3 PM: 60 degrees F\nConditions: Clear\nPrecipitation chance: 0 percent" in hourly
    assert "High: 66 degrees F\nLow: 40 degrees F\nPrecipitation chance: unavailable" in daily
    assert "Checked December 6 at 3:00 PM" in daily
    assert "3 PM: 60 degrees Fahrenheit, Clear." in report_text.compose_view(
        "Asheville", report, sentences, "hourly"
    )


def test_combined_report_preserves_alert_coverage_problem() -> None:
    for problem in (
        "Active alerts could not be checked -- try Refresh.",
        "Quill Weather does not have a weather alert service for this place yet.",
    ):
        report = _us_report(notes=[problem])
        for style in ("compact", "sentences"):
            text = report_text.compose(
                "Asheville", report, WeatherSettings(report_style=style)
            ).text
            assert f"Active alerts: {problem}" in text
            assert "none in effect" not in text


def test_missing_wind_speed_is_unavailable_in_both_styles() -> None:
    from quill.core.weather import render

    current = CurrentConditions(temperature_f=60)
    settings = WeatherSettings(show_wind=True)
    assert ("Wind", "unavailable") in current_conditions_fields(current, None, settings)
    assert "Wind speed is unavailable." in render.current_conditions_block(current, None, settings)
    current.wind_speed_mph = 0
    assert ("Wind", "calm") in current_conditions_fields(current, None, settings)
