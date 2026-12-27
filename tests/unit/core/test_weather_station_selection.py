"""Relevant station observations, bounded offline requests, and honest provenance."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from quill.core.weather import nws, open_meteo, render
from quill.core.weather.models import CurrentConditions, WeatherLocation, WeatherReport
from quill.core.weather.nws_observations import (
    MAX_STATIONS,
    Station,
    select_observation,
    stations_from_json,
)
from quill.core.weather.settings import WeatherSettings
from quill.ui.weather import center_text, home_brief, report_text

NOW = datetime(2026, 12, 27, 21, 30, tzinfo=UTC)
PLACE = WeatherLocation("Mountain test point", 35.765, -82.266)


def _station(identifier: str, lon: float, lat: float, elevation: object) -> dict[str, Any]:
    return {
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "stationIdentifier": identifier,
            "name": {"LOW": "Valley airport", "HIGH": "Ridge observer"}.get(identifier, identifier),
            "elevation": elevation,
        },
    }


def _reading(identifier: str, minutes: int, temp: float | None = 40) -> CurrentConditions:
    return CurrentConditions(
        station_id=identifier,
        temperature_f=temp,
        observed_at=(NOW - timedelta(minutes=minutes)).isoformat(),
    )


def test_malformed_and_duplicate_station_metadata_never_manufactures_distance_or_height():
    payload = {
        "features": [
            _station("BAD/PATH", -82.26, 35.76, {"value": 100, "unitCode": "wmoUnit:m"}),
            _station("HIGH", -82.25, 35.76, {"value": 6215, "unitCode": "wmoUnit:ft"}),
            _station("HIGH", -82.8, 35.6, {"value": 0, "unitCode": "wmoUnit:m"}),
            _station("UNKNOWN", float("nan"), 35.76, {"value": 100, "unitCode": "unknown"}),
            _station("BOOL", -82.26, 35.76, {"value": True, "unitCode": "wmoUnit:m"}),
        ],
    }
    stations = stations_from_json(payload, PLACE)
    assert [s.identifier for s in stations] == ["HIGH", "UNKNOWN", "BOOL"]
    assert stations[0].distance_km is not None and 0 < stations[0].distance_km < 5
    assert stations[0].elevation_m == 6215 * 0.3048
    assert stations[1].distance_km is None and stations[1].elevation_m is None
    assert stations[2].elevation_m is None


def test_terrain_relevance_uses_one_request_when_best_fit_fresh():
    low = Station("LOW", "Valley airport", 2, 640)
    ridge = Station("HIGH", "Ridge observer", 12, 1860)
    calls: list[str] = []

    def get(identifier: str) -> CurrentConditions:
        calls.append(identifier)
        return _reading(identifier, 10)

    result = select_observation([low, ridge], 1900, get, now=NOW)
    assert result is not None
    assert result.station_id == "HIGH" and calls == ["HIGH"]
    assert result.station_distance_km == 12 and result.station_elevation_m == 1860
    assert result.location_elevation_m == 1900
    calls.clear()
    result = select_observation([low, ridge], None, get, now=NOW)
    assert result is not None and result.station_id == "LOW" and calls == ["LOW"]


def test_stale_unusable_mismatched_or_failed_stations_try_only_bounded_alternatives():
    stations = [Station(f"S{i}", f"Station {i}", i, None) for i in range(8)]
    calls: list[str] = []

    def get(identifier: str) -> CurrentConditions:
        calls.append(identifier)
        if identifier == "S0":
            return _reading(identifier, 120)
        if identifier == "S1":
            raise OSError("unavailable")
        if identifier == "S2":
            return _reading("FOREIGN", 3)
        return _reading(identifier, 20)

    result = select_observation(stations, None, get, now=NOW)
    assert result is not None and result.station_id == "S3"
    assert len(calls) == MAX_STATIONS and set(calls) == {"S0", "S1", "S2", "S3"}
    assert (
        select_observation(
            stations, None, lambda identifier: _reading(identifier, 5, None), now=NOW
        )
        is None
    )


def test_stale_or_unknown_time_fallback_is_never_called_fresh():
    stations = [Station("S0", "", 1, None), Station("S1", "", 5, None)]
    result = select_observation(
        stations,
        None,
        lambda identifier: _reading(identifier, 180 if identifier == "S0" else 90),
        now=NOW,
    )
    assert result is not None and result.station_id == "S1"
    text = render.observation_source_line(result, WeatherSettings(), now=NOW)
    assert "older observation, not a fresh reading" in text
    assert "90 minutes old" in text
    result.observed_at = ""
    report = WeatherReport(location=PLACE, current=result, retrieved_at=NOW.isoformat())
    text = render.observation_source_line(result, WeatherSettings(), now=NOW)
    assert "observation time could not be verified" in text
    assert render.reading_age_phrase(report, NOW) == ""
    result.observed_at = (NOW + timedelta(minutes=5)).isoformat()
    assert "could not be verified" in render.observation_source_line(
        result, WeatherSettings(), now=NOW
    )
    assert render.reading_age_phrase(report, NOW) == ""


def test_actual_report_uses_existing_dem_estimate_and_shows_station_in_user_views(monkeypatch):
    # Synthetic terrain and station identifiers only: this is not a claim that
    # the real Mount Mitchell MITC mesonet is in the NWS station list.
    current_time = datetime.now(UTC).isoformat()
    calls: list[str] = []

    def get(url: str) -> dict[str, Any]:
        calls.append(url)
        if "/points/" in url:
            return {
                "properties": {
                    "gridId": "GSP",
                    "forecast": "https://test.invalid/f",
                    "observationStations": "https://test.invalid/st",
                }
            }
        if url.endswith("/f"):
            return {"properties": {"periods": []}}
        if url.endswith("/st"):
            return {
                "features": [
                    _station("LOW", -82.265, 35.764, {"value": 650, "unitCode": "wmoUnit:m"}),
                    _station("HIGH", -82.22, 35.80, {"value": 1860, "unitCode": "wmoUnit:m"}),
                ]
            }
        if url.endswith("/HIGH/observations/latest"):
            return {
                "properties": {
                    "station": "https://api.weather.gov/stations/HIGH",
                    "timestamp": current_time,
                    "temperature": {"value": 3, "unitCode": "wmoUnit:degC"},
                }
            }
        if "/alerts/active?" in url:
            return {"features": []}
        raise AssertionError(f"Unexpected station/request: {url}")

    monkeypatch.setattr(nws, "http_json", get)
    monkeypatch.setattr(open_meteo, "get_json", lambda url: {"elevation": 1900})
    monkeypatch.setattr(open_meteo, "air_quality", lambda *_args: None)
    report = nws.fetch_report(PLACE, daily_days=1, hourly_hours=0)
    assert report.current is not None and report.current.station_id == "HIGH"
    assert report.current.location_elevation_m == 1900
    assert len([url for url in calls if url.endswith("/observations/latest")]) == 1
    settings = WeatherSettings()
    checked = datetime.now(UTC)
    texts = [
        report_text.compose(PLACE.label, report, settings, checked).text,
        center_text.current_conditions_text(PLACE.label, report, settings, checked),
        home_brief.compose(PLACE.label, report, settings, now=int(checked.timestamp()) + 1),
        render.quick_weather_line(report, settings, checked),
    ]
    for text in texts:
        assert "Ridge observer (HIGH)" in text
        assert "miles from the selected location" in text
        assert "Station elevation 6,102 feet" in text
        assert "131 feet lower" in text and "estimated terrain elevation (Open-Meteo)" in text
    assert "Open-Meteo" in report_text.shown_sources(report, settings, "current")
    metric = render.observation_source_line(
        report.current, WeatherSettings(temperature_unit="C"), now=checked
    )
    assert "kilometers" in metric and "Station elevation 1,860 meters" in metric
    assert "40 meters lower" in metric


def test_worldwide_model_not_described_as_station_in_brief_or_center():
    report = WeatherReport(location=PLACE, current=CurrentConditions(temperature_f=50))
    settings = WeatherSettings()
    for text in (
        center_text.current_conditions_text(PLACE.label, report, settings, NOW),
        home_brief.compose(PLACE.label, report, settings, now=int(NOW.timestamp())),
        render.quick_weather_line(report, settings, NOW),
    ):
        assert "Estimated for this location by the Open-Meteo forecast model" in text
        assert "Observed at" not in text
