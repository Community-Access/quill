"""NOAA WPC product parsing and the separation of outlooks and official alerts."""

from datetime import UTC, datetime

from quill.core.weather import flood_risk as flood
from quill.core.weather.models import WeatherAlert, WeatherLocation

NOW = datetime(2026, 12, 14, 3, tzinfo=UTC)
TU = WeatherLocation("Tucson", 32.22, -110.97, country_code="US")


def row(outlook="Marginal (At Least 5%)", *, end="2026-12-14 12:00:00"):
    return {
        "outlook": outlook,
        "issue_time": "2026-12-14 00:33:00",
        "start_time": "2026-12-14 01:00:00",
        "end_time": end,
    }


def packet(*rows):
    return {"features": [{"attributes": value} for value in rows]}


def test_highest_intersecting_category():
    result = flood.parse_outlook([row(), row("Moderate (At Least 40%)")], [], NOW)
    assert result is not None
    assert (result.category, result.threshold) == ("Moderate", 40)
    assert result.ends == datetime(2026, 12, 14, 12, tzinfo=UTC)


def test_empty_intersection_requires_a_valid_domain_period():
    assert flood.parse_outlook([], [], NOW) is None
    assert flood.parse_outlook([], [row(end="2026-12-14 02:00:00")], NOW) is None
    result = flood.parse_outlook([], [row()], NOW)
    assert result is not None and not result.category


def test_unrecognized_or_mismatched_data_is_not_quiet():
    assert flood.parse_outlook([row("some new category")], [], NOW) is None
    assert flood.parse_outlook([row(), row(end="2026-12-14 13:00:00")], [], NOW) is None
    assert flood._rows({"features": [], "exceededTransferLimit": True}) is None


def test_entry_point_says_official_warning_first_and_does_not_use_area_for_street(monkeypatch):
    monkeypatch.setattr(
        flood.alert_sources,
        "fetch_alerts",
        lambda *_a, **_kw: [
            WeatherAlert(id="1", event="Flood Watch", description="Watched rivers."),
            WeatherAlert(
                id="2",
                event="Flash Flood Warning",
                description="A road is flooded.",
                instruction="Move to higher ground.",
            ),
        ],
    )
    monkeypatch.setattr(flood.alert_sources, "coverage_note", lambda *_a: "")
    calls = []

    def get(url):
        calls.append(url)
        return packet() if "geometry=" in url else packet(row())

    result = flood.flood_report(TU, safe_mode=False, now=NOW, get=get)
    assert result.index("Flash Flood Warning") < result.index("Flood Watch")
    assert result.index("Move to higher ground.") < result.index("Excessive Rainfall Outlook")
    assert result.count("Outside the published risk areas") == 3
    assert "Jan" not in result
    assert "{day}" not in result
    assert len(calls) == 6


def test_flood_risk_failure_and_out_of_region_do_not_become_no_warnings(monkeypatch):
    def no_alerts(*_args, **_kwargs):
        raise OSError("timeout")

    monkeypatch.setattr(flood.alert_sources, "fetch_alerts", no_alerts)
    responses = []
    result = flood.flood_report(
        WeatherLocation("Oslo", 60, 10, country_code="NO"),
        safe_mode=False,
        now=NOW,
        get=responses.append,
    )
    assert not responses
    assert "could not be checked" in result
    assert "only for" in result
    assert "No active flood alerts" not in result


def test_safe_mode_sends_neither_request(monkeypatch):
    def boom(*_args, **_kwargs):
        raise AssertionError("network should not run")

    monkeypatch.setattr(flood.alert_sources, "fetch_alerts", boom)
    assert "Safe Mode" in flood.flood_report(TU, safe_mode=True, get=boom)
