"""Weather 3.2.2: Recent Rain runs under the real task manager, and the source
line names every provider on screen.

The 3.2.1 Recent Rain task was ``def fetch()``. The task manager calls every
task with ``cancellation_token=``, ``operation_id=`` and ``progress_callback=``,
so it raised TypeError before asking NOAA anything, and every place read
"Recent Rain data is unavailable". The unit test that covered the view replaced
the task with ``lambda: ...`` and a fake manager, so it never saw the call.
"""

from __future__ import annotations

import ast
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.weather import area_sources, report_extras
from quill.core.weather.attribution import NHC, OPEN_METEO, SPC
from quill.core.weather.models import (
    CurrentConditions,
    DailyOutlook,
    ForecastPeriod,
    WeatherLocation,
    WeatherReport,
)
from quill.core.weather.settings import WeatherSettings
from quill.stability import task_manager
from quill.ui.weather import home_hazards, report_text

_ROOT = Path(__file__).resolve().parents[4]
_PLACE = WeatherLocation("Asheville, NC", 35.5951, -82.5515, state="NC", country_code="US")


def _run(work: Any, monkeypatch: pytest.MonkeyPatch) -> object:
    """Run *work* exactly as the app does: the real TaskManager, real kwargs."""
    monkeypatch.setattr(task_manager, "call_ui_safely", lambda fn: fn())
    manager = task_manager.TaskManager(max_workers=1)
    done = threading.Event()
    out: list[object] = []

    def finish(_op: str, value: object) -> None:
        out.append(value)
        done.set()

    manager.submit("weather-recent_rain", work, on_success=finish, on_failure=finish)
    assert done.wait(30)
    return out[0]


def test_recent_rain_task_runs_under_the_real_task_manager(monkeypatch) -> None:
    from quill.core.weather import cocorahs, rain_recent

    monkeypatch.setattr(rain_recent, "recent_rain", lambda *_a, **_k: ("No rain.", "details"))
    monkeypatch.setattr(cocorahs, "nearby_gauge_report", lambda *_a, **_k: "Gauges.")
    host = SimpleNamespace(
        _safe_mode=False,
        _home_settings=WeatherSettings,
        _home_result=SimpleNamespace(time_zone="America/New_York"),
    )
    result = _run(home_hazards._fetch(host, "recent_rain", _PLACE), monkeypatch)
    assert result == ("No rain.\n\nGauges.", "details\n\nGauges.")


def test_a_failing_gauge_feed_keeps_the_noaa_answer(monkeypatch) -> None:
    from quill.core.weather import cocorahs, rain_recent

    def broken(*_a: object, **_k: object) -> str:
        raise RuntimeError("csv went wrong")

    monkeypatch.setattr(rain_recent, "recent_rain", lambda *_a, **_k: ("No rain.", "details"))
    monkeypatch.setattr(cocorahs, "nearby_gauge_report", broken)
    host = SimpleNamespace(_safe_mode=False, _home_settings=WeatherSettings, _home_result=None)
    assert _run(home_hazards._fetch(host, "recent_rain", _PLACE), monkeypatch) == (
        "No rain.",
        "details",
    )


def test_failure_text_says_why() -> None:
    said = home_hazards.failure_text("Recent Rain", "Seattle, WA", TimeoutError())
    assert said == (
        "Recent Rain is unavailable for Seattle, WA. The weather service took too long "
        "to answer. Try again with Refresh (F5)."
    )
    assert "could not be reached" in home_hazards.failure_text("X", "Y", OSError())


def _submitted_functions_lacking_kwargs(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    defs = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    bad: list[str] = []
    for node in ast.walk(tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "submit"
            and len(node.args) >= 2
            and "task_manager" in ast.unparse(node.func.value)
        ):
            continue
        target = node.args[1]
        if isinstance(target, ast.Lambda):
            if target.args.kwarg is None:
                bad.append(f"{path.name}:{node.lineno} lambda")
        elif isinstance(target, ast.Name) and target.id in defs:
            if defs[target.id].args.kwarg is None:
                bad.append(f"{path.name}:{node.lineno} {target.id}")
    return bad


def test_every_weather_task_accepts_the_task_manager_keywords() -> None:
    files = sorted((_ROOT / "quill" / "ui" / "weather").glob("*.py"))
    files += sorted((_ROOT / "quill" / "apps").glob("weather*.py"))
    bad = [item for path in files for item in _submitted_functions_lacking_kwargs(path)]
    assert bad == []


# -- the source line ---------------------------------------------------------------


def _report(**extra: object) -> WeatherReport:
    report = WeatherReport(
        location=WeatherLocation("Asheville", 35.6, -82.55),
        current=CurrentConditions(
            temperature_f=50.0,
            text_description="Clear",
            station_id="KAVL",
            station_name="Asheville Regional Airport",
            observed_at="2026-12-26T19:54:00+00:00",
            cloud_cover_percent=10.0,
        ),
        periods=[
            ForecastPeriod(
                name="Tonight", temperature=30, temperature_unit="F", short_forecast="Clear"
            )
        ],
        daily=[
            DailyOutlook(
                date="2026-12-26",
                weekday="Saturday",
                high_temp=55,
                low_temp=30,
                temperature_unit="F",
                condition="Clear",
            )
        ],
        office="GSP",
        time_zone="America/New_York",
    )
    for key, value in extra.items():
        setattr(report, key, value)
    return report


def _last_line(text: str) -> str:
    return text.splitlines()[-1]


def test_current_conditions_name_every_source_on_screen() -> None:
    report = _report(
        extras=["Severe storm outlook: Day 1, marginal risk."],
        extra_sources=[OPEN_METEO, SPC],
    )
    text = report_text.compose_view("Asheville", report, WeatherSettings(), "current")
    assert _last_line(text) == (
        "Sources: National Weather Service, Open-Meteo and NOAA Storm Prediction Center."
    )
    assert "Also for this location, from Open-Meteo and NOAA Storm Prediction Center:" in text
    assert "From the Open-Meteo forecast for this location:" not in text


def test_a_single_source_is_singular() -> None:
    report = WeatherReport(
        location=WeatherLocation("Oslo", 59.9, 10.7),
        current=CurrentConditions(temperature_f=30.0),
    )
    text = report_text.compose_view("Oslo", report, WeatherSettings(), "current")
    assert _last_line(text).startswith("Source: Open-Meteo")


def test_the_whole_report_names_the_office_once() -> None:
    text = report_text.compose("Asheville", _report(), WeatherSettings()).text
    line = _last_line(text)
    assert line.startswith("Sources: National Weather Service office GSP and Open-Meteo")
    assert line.count("National Weather Service") == 1


def test_the_forecast_view_names_only_its_own_source() -> None:
    text = report_text.compose_view("Asheville", _report(), WeatherSettings(), "forecast")
    assert _last_line(text) == "Source: National Weather Service office GSP. Observed at KAVL."


def test_extras_record_open_meteo_only_when_they_have_a_line() -> None:
    assert report_extras.Extras().sources() == []
    assert report_extras.Extras(problems=["The next few hours: failed."]).sources() == []
    assert report_extras.Extras(glance="Forecast through 6 PM.").sources() == [OPEN_METEO]


def test_area_lines_record_their_sources_but_not_failures(monkeypatch) -> None:
    spoken = [
        area_sources.Spoken("UV is low.", source=OPEN_METEO),
        area_sources.Spoken("The outlook could not be reached.", True),
        area_sources.Spoken("No storms near.", source=NHC),
        area_sources.Spoken("Severe storm outlook failed.", True, SPC),
    ]
    monkeypatch.setattr(area_sources, "report_items", lambda *_a, **_k: spoken)
    report = WeatherReport(location=_PLACE, extra_sources=[OPEN_METEO])
    area_sources.attach(report, WeatherSettings(), area_sources.Context())
    assert report.extra_sources == [OPEN_METEO, NHC]
    assert len(report.extras) == 4


def test_real_recent_rain_entry_fetches_one_daily_export_and_reports_snow(monkeypatch):
    from datetime import UTC, datetime

    from quill.core.weather import cocorahs, rain_recent

    end = datetime(2026, 12, 25, 12, tzinfo=UTC)
    evidence = rain_recent.RainEvidence(
        {}, rain_recent.MultiSensorEstimate("pass2", end, 6.35), "", ""
    )
    calls = []
    monkeypatch.setattr(rain_recent, "gather_evidence", lambda *_a, **_k: evidence)
    body = (
        "StationNumber,StationName,ObservationDate,ObservationTime,Latitude,Longitude,"
        "TotalPrecipAmt,NewSnowDepth,NewSnowSWE\n"
        "NC-BC-51,Test gauge,2026-12-25,07:00 AM,35.59,-82.55,0.25,2.0,0.20\n"
    )

    def export(*args):
        calls.append(args)
        return body

    monkeypatch.setattr(cocorahs, "_daily_csv", export)
    host = SimpleNamespace(
        _safe_mode=False,
        _home_settings=WeatherSettings,
        _home_result=SimpleNamespace(time_zone="America/New_York"),
    )
    result = _run(home_hazards._fetch(host, "recent_rain", _PLACE), monkeypatch)
    assert isinstance(result, tuple)
    summary, details = result
    assert len(calls) == 1
    assert "0.25 inches of liquid-equivalent precipitation" in summary
    assert "Precipitation type is not available" in summary
    for text in result:
        assert "New snowfall depth: 2 inches." in text
        assert "New snow water equivalent: 0.20 inches." in text
        assert "Observed December 25, 2026 at 7:00 AM station local time." in text
    assert "Gauge-informed raw value: 6.350000 millimeters" in details
