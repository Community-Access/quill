"""Watching a US forecast zone or county directly (Quill Weather 2.3.0)."""

from __future__ import annotations

import urllib.error
from pathlib import Path

import pytest

from quill.core.weather import alert_sources, geocoding, headless_check, nws, zones
from quill.core.weather import locations as loc_store
from quill.core.weather.locations import WeatherLocationStore
from quill.core.weather.models import WeatherAlert, WeatherLocation
from quill.core.weather.source_cache import SourceCache
from tests.unit.core.weather_source_fixtures import FakeGet, load_json


def test_codes_are_recognised_and_normalised() -> None:
    assert zones.parse_code(" mdz013 ") == "MDZ013"
    assert zones.parse_code("MDC031") == "MDC031"
    for text in ("", "20740", "Tucson, AZ", "MDX013", "MDZ13", "38.9,-77.0"):
        assert zones.parse_code(text) == ""


def test_the_right_zone_endpoint_is_used() -> None:
    assert zones.zone_url("MDZ013").endswith("/zones/forecast/MDZ013")
    assert zones.zone_url("MDC031").endswith("/zones/county/MDC031")


def test_a_zone_reply_becomes_a_named_place_with_a_point_in_the_middle() -> None:
    forecast = zones.zone_from_json("MDZ013", load_json("nws_zone_forecast_mdz013.json"))
    assert (forecast.name, forecast.state, forecast.kind) == (
        "Prince Georges",
        "MD",
        "forecast zone",
    )
    assert 38.4 < forecast.latitude < 39.2 and -77.2 < forecast.longitude < -76.5
    county = zones.zone_from_json("MDC031", load_json("nws_zone_county_mdc031.json"))
    assert county.label == "Montgomery, MD (county MDC031)"


def test_a_code_that_is_not_a_zone_says_so_plainly() -> None:
    get = FakeGet({"https://api.weather.gov/": urllib.error.HTTPError("u", 404, "no", {}, None)})  # type: ignore[arg-type]
    with pytest.raises(zones.ZoneError, match="is not a National Weather Service zone"):
        zones.resolve("MDZ999", get=get)
    down = FakeGet({"https://": urllib.error.URLError("offline")})
    with pytest.raises(zones.ZoneError, match="did not answer"):
        zones.resolve("MDZ013", get=down)


def test_typing_a_zone_code_in_add_location_finds_exactly_that_zone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        zones,
        "resolve",
        lambda code, **_k: zones.zone_from_json(code, load_json("nws_zone_county_mdc031.json")),
    )
    [found] = geocoding.search("mdc031")
    assert found.zone_id == "MDC031" and found.display_name.startswith("Montgomery, MD")


def test_a_zone_place_survives_saving(tmp_path: Path) -> None:
    store = WeatherLocationStore()
    store.add(WeatherLocation("Prince Georges", 38.8, -76.9, zone_id="MDZ013"))
    store.add(WeatherLocation("Home", 1.0, 2.0))
    loc_store.save_locations(tmp_path, store)
    again = loc_store.load_locations(tmp_path)
    assert [loc.zone_id for loc in again.locations] == ["MDZ013", ""]


def test_alerts_for_a_zone_are_asked_for_by_zone_not_by_point(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def fake(url: str, **_k: object) -> object:
        seen.append(url)
        return {"features": []}

    monkeypatch.setattr(nws, "http_json", fake)
    assert nws.active_alerts(38.8, -76.9, zone="MDZ013") == []
    assert nws.active_alerts(38.8, -76.9) == []
    assert seen[0].endswith("alerts/active?zone=MDZ013")
    assert seen[1].endswith("alerts/active?point=38.8000,-76.9000")


def test_a_zone_place_asks_only_the_national_weather_service() -> None:
    asked: list[str] = []
    got = alert_sources.fetch_alerts(
        49.28,  # a point the Canadian outline also covers: a zone is the US by definition
        -123.12,
        zone="WAZ001",
        cache=SourceCache(),
        fetchers={
            "nws": lambda: asked.append("nws") or [WeatherAlert(id="a", event="Wind Advisory")],
            "eccc": lambda: asked.append("eccc") or [],
        },
    )
    assert asked == ["nws"] and [a.id for a in got] == ["a"]


def test_the_background_check_watches_a_zone_place_by_zone(tmp_path: Path) -> None:
    store = WeatherLocationStore()
    store.add(WeatherLocation("Prince Georges", 38.8, -76.9, id="z", zone_id="MDZ013"))
    store.add(WeatherLocation("Home", 1.0, 2.0, id="h"))
    loc_store.save_locations(tmp_path, store)
    calls: list[tuple[float, float, str]] = []

    def fetch(lat: float, lon: float, zone: str = "") -> list[WeatherAlert]:
        calls.append((lat, lon, zone))
        return []

    headless_check.run_check(tmp_path, fetch_alerts=fetch, now=lambda: 1_800_000_000.0)
    assert (38.8, -76.9, "MDZ013") in calls and (1.0, 2.0, "") in calls
