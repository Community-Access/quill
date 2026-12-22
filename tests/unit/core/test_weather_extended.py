"""QUILL Weather extended sources: Nominatim search (candidate lists) and the
Open-Meteo daily outlook. Parsing against inline fixtures; fetch paths stub the
shared http_json."""

from __future__ import annotations

import pytest

from quill.core.weather import geocoding, open_meteo
from quill.core.weather.geocoding import WeatherGeocodeError
from quill.core.weather.open_meteo import OpenMeteoError

# -- Nominatim search ---------------------------------------------------------


def test_search_returns_multiple_candidates(monkeypatch) -> None:
    seen: dict[str, str] = {}
    payload = [
        {
            "lat": "39.7817",
            "lon": "-89.6501",
            "display_name": "Springfield, Illinois",
            "address": {"city": "Springfield", "state": "Illinois"},
        },
        {
            "lat": "37.2090",
            "lon": "-93.2923",
            "display_name": "Springfield, Missouri",
            "address": {"city": "Springfield", "state": "Missouri"},
        },
    ]
    monkeypatch.setattr(geocoding, "http_json", lambda url: seen.update(url=url) or payload)
    results = geocoding.search("Springfield")
    assert "nominatim.openstreetmap.org/search" in seen["url"]
    assert [r.state for r in results] == ["Illinois", "Missouri"]
    assert results[0].display_name == "Springfield, Illinois"  # full_name disambiguates


def test_search_is_worldwide_not_us_only(monkeypatch) -> None:
    # #1187: search must not be limited to the US, so Brno, Czech Republic resolves.
    seen: dict[str, str] = {}
    payload = [
        {
            "lat": "49.1951",
            "lon": "16.6068",
            "display_name": "Brno, South Moravian Region, Czech Republic",
            "address": {"city": "Brno", "state": "South Moravian Region"},
        }
    ]
    monkeypatch.setattr(geocoding, "http_json", lambda url: seen.update(url=url) or payload)
    results = geocoding.search("Brno")
    assert "countrycodes" not in seen["url"]  # no US-only filter
    assert results[0].name == "Brno"
    assert "Czech Republic" in results[0].display_name


@pytest.mark.parametrize("primary", [[], TimeoutError("late"), OSError("offline")])
def test_five_digit_zip_uses_zippopotam_when_nominatim_cannot_resolve(
    monkeypatch, primary: object
) -> None:
    calls: list[str] = []

    def fake(url: str):
        calls.append(url)
        if "nominatim" in url:
            if isinstance(primary, BaseException):
                raise primary
            return primary
        return {
            "places": [
                {
                    "place name": "Tucson",
                    "state abbreviation": "AZ",
                    "latitude": "32.147",
                    "longitude": "-111.025",
                }
            ]
        }

    monkeypatch.setattr(geocoding, "http_json", fake)
    [result] = geocoding.search("85746")
    assert len(calls) == 2
    assert calls[0].startswith("https://nominatim.")
    assert calls[1] == "https://api.zippopotam.us/us/85746"
    assert result.country_code == "US"
    assert result.display_name == "85746 - Tucson, AZ, United States"


def test_zip_fallback_keeps_country_labelled_non_us_postal_results(monkeypatch) -> None:
    foreign = {
        "lat": "48.1",
        "lon": "11.6",
        "display_name": "85746, Bavaria, Germany",
        "address": {
            "postcode": "85746",
            "state": "Bavaria",
            "country": "Germany",
            "country_code": "de",
        },
        "addresstype": "postcode",
    }

    def fake(url: str):
        if "nominatim" in url:
            return [foreign]
        return {
            "places": [
                {
                    "place name": "Tucson",
                    "state abbreviation": "AZ",
                    "latitude": "32.147",
                    "longitude": "-111.025",
                }
            ]
        }

    monkeypatch.setattr(geocoding, "http_json", fake)
    results = geocoding.search("85746")
    assert [result.country_code for result in results] == ["US", "DE"]
    assert "United States" in results[0].display_name
    assert "Germany" in results[1].display_name


def test_zip_search_does_not_call_fallback_when_nominatim_has_a_us_postcode(monkeypatch) -> None:
    row = {
        "lat": "32.147",
        "lon": "-111.025",
        "display_name": "85746, Tucson, Arizona, United States",
        "address": {
            "postcode": "85746",
            "city": "Tucson",
            "state": "Arizona",
            "country": "United States",
            "country_code": "us",
        },
        "addresstype": "postcode",
    }
    calls: list[str] = []

    monkeypatch.setattr(geocoding, "http_json", lambda url: calls.append(url) or [row])
    [result] = geocoding.search("85746")
    assert len(calls) == 1 and "nominatim" in calls[0]
    assert result.country_code == "US"


def test_a_us_road_containing_the_digits_does_not_block_zip_fallback(monkeypatch) -> None:
    road = {
        "lat": "40.0",
        "lon": "-75.0",
        "display_name": "85746 Example Road, Pennsylvania, United States",
        "address": {
            "road": "85746 Example Road",
            "state": "Pennsylvania",
            "country": "United States",
            "country_code": "us",
        },
        "addresstype": "road",
    }

    def fake(url: str):
        if "nominatim" in url:
            return [road]
        return {
            "places": [
                {
                    "place name": "Tucson",
                    "state abbreviation": "AZ",
                    "latitude": "32.147",
                    "longitude": "-111.025",
                }
            ]
        }

    monkeypatch.setattr(geocoding, "http_json", fake)
    results = geocoding.search("85746")
    assert results[0].display_name == "85746 - Tucson, AZ, United States"
    assert results[1].display_name == "85746 Example Road, Pennsylvania, United States"


def test_open_meteo_fetch_report_builds_current_and_daily(monkeypatch) -> None:
    # #1187: non-US locations get a full Open-Meteo report (current + daily).
    from quill.core.weather.models import WeatherLocation

    payload = {
        "current": {
            "time": "2026-07-20T12:00",
            "temperature_2m": 21.0,
            "apparent_temperature": 20.0,
            "relative_humidity_2m": 55,
            "weather_code": 2,
            "wind_speed_10m": 8.0,
            "wind_direction_10m": 90,
            "cloud_cover": 40,
        },
        "daily": {
            "time": ["2026-07-20"],
            "weathercode": [2],
            "temperature_2m_max": [25.0],
            "temperature_2m_min": [15.0],
            "precipitation_probability_max": [10],
            "sunrise": ["2026-07-20T05:00"],
            "sunset": ["2026-07-20T21:00"],
            "uv_index_max": [6.0],
        },
    }
    monkeypatch.setattr(open_meteo, "get_json", lambda _url, **_k: payload)
    monkeypatch.setattr(open_meteo, "air_quality", lambda *_a, **_k: None)
    loc = WeatherLocation(display_name="Brno", latitude=49.1951, longitude=16.6068)

    report = open_meteo.fetch_report(loc, unit="C")

    assert report.current is not None
    assert report.current.temperature_c == 21.0
    assert report.current.text_description == "Partly cloudy"
    assert report.current.wind_direction == "E"  # 90 degrees
    assert len(report.daily) == 1
    assert any("Open-Meteo" in note for note in report.notes)


def test_fetch_report_worldwide_falls_back_to_open_meteo(monkeypatch) -> None:
    # #1187: NWS covers only the US; outside it, fall back to Open-Meteo.
    from quill.core.weather import nws
    from quill.core.weather.models import WeatherLocation, WeatherReport

    loc = WeatherLocation(display_name="Brno", latitude=49.1951, longitude=16.6068)
    sentinel = WeatherReport(location=loc)

    def _nws_fails(*_a, **_k):
        raise nws.WeatherError("Point is outside US coverage.")

    monkeypatch.setattr(nws, "fetch_report", _nws_fails)
    monkeypatch.setattr(open_meteo, "fetch_report", lambda *_a, **_k: sentinel)

    assert nws.fetch_report_worldwide(loc, temperature_unit="C") is sentinel


def test_known_non_us_location_skips_the_nws_dead_end(monkeypatch) -> None:
    from quill.core.weather import alert_sources, nws
    from quill.core.weather.models import WeatherLocation, WeatherReport

    loc = WeatherLocation(
        display_name="Calgary",
        latitude=51.05,
        longitude=-114.07,
        country_code="ca",
    )
    sentinel = WeatherReport(location=loc)
    monkeypatch.setattr(
        nws,
        "fetch_report",
        lambda *_a, **_k: pytest.fail("a known Canadian place must not call NWS first"),
    )
    monkeypatch.setattr(open_meteo, "fetch_report", lambda *_a, **_k: sentinel)
    monkeypatch.setattr(alert_sources, "attach_alerts", lambda *_a, **_k: None)
    assert nws.fetch_report_worldwide(loc) is sentinel


def test_search_latlon_is_local_single_result(monkeypatch) -> None:
    monkeypatch.setattr(
        geocoding, "http_json", lambda *a, **k: pytest.fail("no network for coords")
    )
    results = geocoding.search("32.2, -110.9")
    assert len(results) == 1 and results[0].latitude == 32.2


def test_search_refuses_in_safe_mode() -> None:
    with pytest.raises(WeatherGeocodeError):
        geocoding.search("Tucson", safe_mode=True)


def test_results_from_nominatim_skips_bad_rows() -> None:
    data = [
        {"lat": "1.0", "lon": "2.0", "display_name": "A", "address": {"town": "A", "state": "TX"}},
        {"lat": "bad"},  # skipped
        "junk",  # skipped
    ]
    results = geocoding.results_from_nominatim(data, "x")
    assert len(results) == 1 and results[0].name == "A"


# -- Open-Meteo daily outlook -------------------------------------------------


def test_weather_code_text_and_weekday() -> None:
    assert open_meteo.weather_code_text(0) == "Clear"
    assert open_meteo.weather_code_text(95) == "Thunderstorm"
    assert open_meteo.weather_code_text(999) == "Unknown"
    assert open_meteo.weekday_name("2026-07-20") == "Monday"  # a known Monday
    assert open_meteo.weekday_name("bad") == ""


def test_daily_from_json_parses_rows_and_astro() -> None:
    data = {
        "daily": {
            "time": ["2026-07-20", "2026-07-21"],
            "weathercode": [0, 95],
            "temperature_2m_max": [98.4, 90.1],
            "temperature_2m_min": [74.6, 72.0],
            "precipitation_probability_max": [0, 60],
            "sunrise": ["2026-07-20T05:42", "2026-07-21T05:43"],
            "sunset": ["2026-07-20T19:38", "2026-07-21T19:37"],
            "uv_index_max": [9, 8],
        }
    }
    rows = open_meteo.daily_from_json(data, unit="F")
    assert len(rows) == 2
    assert rows[0].weekday == "Monday" and rows[0].high_temp == 98 and rows[0].low_temp == 75
    assert rows[0].condition == "Clear"
    assert rows[0].sunrise == "5:42 AM" and rows[0].sunset == "7:38 PM" and rows[0].uv_index == 9
    assert rows[0].line == (
        "Monday, July 20: Clear. High 98, low 75 degrees. Sunrise 5:42 AM, sunset 7:38 PM."
    )
    assert rows[1].condition == "Thunderstorm" and rows[1].precipitation_percent == 60
    assert "60 percent chance of precipitation" in rows[1].line


def test_fetch_reads_cloud_cover_and_refuses_safe_mode(monkeypatch) -> None:
    seen: dict[str, str] = {}
    monkeypatch.setattr(
        open_meteo,
        "get_json",
        lambda url, **_k: (
            seen.update(url=url)
            or {"current": {"cloud_cover": 42}, "daily": {"time": [], "weathercode": []}}
        ),
    )
    data = open_meteo.fetch(32.2, -110.9, days=10, unit="C")
    assert "api.open-meteo.com/v1/forecast" in seen["url"]
    assert "forecast_days=10" in seen["url"] and "temperature_unit=celsius" in seen["url"]
    assert "current=cloud_cover" in seen["url"]
    assert data.cloud_cover_percent == 42
    with pytest.raises(OpenMeteoError):
        open_meteo.fetch(32.2, -110.9, safe_mode=True)


def test_daily_forecast_clamps_days(monkeypatch) -> None:
    seen: dict[str, str] = {}
    monkeypatch.setattr(open_meteo, "get_json", lambda url, **_k: seen.update(url=url) or {})
    open_meteo.daily_forecast(1, 2, days=99)
    assert "forecast_days=16" in seen["url"]  # capped at Open-Meteo's max


def test_air_quality_parses_and_categorizes(monkeypatch) -> None:
    seen: dict[str, str] = {}
    monkeypatch.setattr(
        open_meteo,
        "get_json",
        lambda url, **_k: seen.update(url=url) or {"current": {"us_aqi": 142, "pm2_5": 33.4}},
    )
    aq = open_meteo.air_quality(32.2, -110.9)
    assert "air-quality-api.open-meteo.com" in seen["url"]
    assert aq is not None and aq.us_aqi == 142
    assert aq.category == "Unhealthy for sensitive groups" and aq.pm2_5 == 33.4
    assert open_meteo.aqi_category(30) == "Good" and open_meteo.aqi_category(500) == "Hazardous"


def test_air_quality_none_on_failure(monkeypatch) -> None:
    def boom(url, **_k):
        raise OSError("down")

    monkeypatch.setattr(open_meteo, "get_json", boom)
    assert open_meteo.air_quality(1, 2) is None


# -- A bare postal code searched worldwide (2026-12-01, "85746") -------------


def _row(lat: str, lon: str, display: str, address: dict, **extra: str) -> dict:
    return {"lat": lat, "lon": lon, "display_name": display, "address": address, **extra}


def test_a_bare_zip_keeps_postcodes_puts_the_us_first_and_names_the_country() -> None:
    data = [
        _row(
            "48.1",
            "11.6",
            "85746, Bavaria, Germany",
            {"postcode": "85746", "state": "Bavaria", "country": "Germany", "country_code": "de"},
            addresstype="postcode",
        ),
        _row(
            "40.0",
            "-75.0",
            "85746 Some Road, Elsewhere, United States",
            {
                "road": "85746 Some Road",
                "state": "Pennsylvania",
                "country": "United States",
                "country_code": "us",
            },
            addresstype="road",
        ),
        _row(
            "32.147",
            "-111.025",
            "85746, Pima County, Arizona, United States",
            {
                "postcode": "85746",
                "city": "Tucson",
                "county": "Pima County",
                "state": "Arizona",
                "country": "United States",
                "country_code": "us",
            },
            addresstype="postcode",
        ),
    ]
    results = geocoding.results_from_nominatim(data, "85746")
    assert [r.display_name for r in results] == [
        "85746 - Tucson, Pima County, Arizona, United States",
        "85746 - Bavaria, Germany",
    ]
    assert [r.country_code for r in results] == ["US", "DE"]


def test_a_bare_zip_with_no_postcode_match_keeps_every_row() -> None:
    data = [
        _row("1.0", "2.0", "Road A", {"road": "85746 A", "country_code": "us"}, addresstype="road"),
        _row("3.0", "4.0", "Road B", {"road": "85746 B", "country_code": "fr"}, addresstype="road"),
    ]
    results = geocoding.results_from_nominatim(data, "85746")
    assert [r.display_name for r in results] == ["Road A", "Road B"]


def test_a_city_search_is_left_in_the_providers_order() -> None:
    data = [
        _row("1.0", "2.0", "Springfield, Illinois", {"city": "Springfield", "country_code": "us"}),
        _row("3.0", "4.0", "Springfield, Ontario", {"town": "Springfield", "country_code": "ca"}),
    ]
    results = geocoding.results_from_nominatim(data, "Springfield")
    assert [r.display_name for r in results] == ["Springfield, Illinois", "Springfield, Ontario"]


def test_geocoding_search_ignores_invalid_provider_coordinates() -> None:
    from quill.core.weather.geocoding import results_from_nominatim

    results = results_from_nominatim(
        [
            {"lat": "NaN", "lon": "-110.97"},
            {"lat": "32.22", "lon": "181"},
            {"lat": "32.22", "lon": "-110.97", "display_name": "Tucson, Arizona, United States"},
        ],
        "Tucson",
    )
    assert [match.display_name for match in results] == ["Tucson, Arizona, United States"]
