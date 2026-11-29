"""The wind unit a country's forecasters speak, and the rule that it only ever
fills a gap -- a unit the user chose is never replaced."""

from __future__ import annotations

import json

import pytest

from quill.core.weather import country_units, geocoding, nowcast
from quill.core.weather import settings as settings_mod
from quill.core.weather.locations import (
    WeatherLocationStore,
    load_locations,
    save_locations,
)
from quill.core.weather.models import WeatherLocation
from quill.core.weather.report_extras import wind_word


@pytest.mark.parametrize(
    ("code", "unit"),
    [
        ("US", "mph"),
        ("GB", "mph"),
        ("NO", "m/s"),
        ("se", "m/s"),
        (" NL ", "m/s"),
        ("JP", "m/s"),
        ("CA", "km/h"),
        ("DE", "km/h"),
        ("AU", "km/h"),
    ],
)
def test_country_picks_its_unit(code: str, unit: str) -> None:
    assert country_units.wind_unit_for_country(code) == unit


@pytest.mark.parametrize("code", ["", "N", "NOR", "1A", "  "])
def test_unknown_country_changes_nothing(code: str) -> None:
    assert country_units.wind_unit_for_country(code) is None


def test_every_table_unit_is_a_real_option() -> None:
    for code in country_units.MS_COUNTRIES | country_units.MPH_COUNTRIES | {"CA"}:
        assert country_units.wind_unit_for_country(code) in settings_mod.WIND_UNITS


def test_default_fills_a_gap_but_never_overrides_a_choice() -> None:
    fresh = settings_mod.WeatherSettings()
    assert country_units.apply_country_default(fresh, "NO") is True
    assert fresh.wind_unit == "m/s"
    assert fresh.wind_unit_chosen is False  # still a default, not a choice

    chosen = settings_mod.WeatherSettings(wind_unit="kts", wind_unit_chosen=True)
    assert country_units.apply_country_default(chosen, "NO") is False
    assert chosen.wind_unit == "kts"

    same = settings_mod.WeatherSettings()
    assert country_units.apply_country_default(same, "US") is False
    assert country_units.apply_country_default(same, "") is False


def test_flag_round_trips_and_old_files_count_as_chosen(tmp_path) -> None:
    s = settings_mod.WeatherSettings(wind_unit="m/s", wind_unit_chosen=True)
    settings_mod.save_settings(tmp_path, s)
    again = settings_mod.load_settings(tmp_path)
    assert (again.wind_unit, again.wind_unit_chosen) == ("m/s", True)

    # A file written before the flag existed: the unit might be a choice.
    (tmp_path / "weather_settings.json").write_text(
        json.dumps({"wind_unit": "mph"}), encoding="utf-8"
    )
    legacy = settings_mod.load_settings(tmp_path)
    assert legacy.wind_unit_chosen is True
    assert country_units.apply_country_default(legacy, "NO") is False

    # No file at all is a new user.
    assert settings_mod.load_settings(tmp_path / "nowhere").wind_unit_chosen is False


def test_country_code_is_kept_with_the_place(tmp_path) -> None:
    store = WeatherLocationStore()
    store.add(WeatherLocation("Oslo", 59.9, 10.7, country_code="NO"))
    save_locations(tmp_path, store)
    assert load_locations(tmp_path).locations[0].country_code == "NO"


def test_geocoders_report_the_country() -> None:
    data = [{"lat": "59.9", "lon": "10.7", "display_name": "Oslo, Norway",
             "address": {"city": "Oslo", "country_code": "no"}}]  # fmt: skip
    assert geocoding.results_from_nominatim(data, "oslo")[0].country_code == "NO"
    zipped = {"places": [{"latitude": "32.2", "longitude": "-110.9", "place name": "Tucson"}]}
    assert geocoding.result_from_zippopotam(zipped, "85701").country_code == "US"
    assert geocoding.parse_latlon("1,2").country_code == ""  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("unit", "sent", "words"),
    [
        ("mph", "mph", "miles per hour"),
        ("km/h", "kmh", "kilometres per hour"),
        ("kts", "kn", "knots"),
        ("m/s", "ms", "metres per second"),
    ],
)
def test_nowcast_asks_for_and_says_the_chosen_wind_unit(unit, sent, words) -> None:
    url = nowcast.request_url(1, 2, unit="F", wind_unit=unit)
    assert f"wind_speed_unit={sent}" in url
    s = settings_mod.WeatherSettings(wind_unit=unit)
    assert wind_word(s) == words


def test_nowcast_wind_unit_unset_keeps_the_old_pairing() -> None:
    assert "wind_speed_unit=kmh" in nowcast.request_url(1, 2, unit="C")
    assert "wind_speed_unit=mph" in nowcast.request_url(1, 2, unit="F")


def test_glance_says_wind_in_the_unit_the_numbers_are_in() -> None:
    hours = [
        nowcast.Hour(time="2026-11-27T17:00", temperature=10, precip_chance=0, code=0, wind=9.0)
    ]
    cast = nowcast.Nowcast(hours=hours, wind_unit="m/s")
    assert "Wind up to 9 metres per second." in nowcast.glance_text(cast)
    cast.hours[0].wind = 5.0  # a light breeze in m/s is not worth a mention
    assert "Wind up to" not in nowcast.glance_text(cast)
