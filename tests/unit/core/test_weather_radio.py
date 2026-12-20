"""NOAA coverage and live GWES links are independently validated."""

from copy import deepcopy
from types import SimpleNamespace

import pytest

from quill.core.weather import weather_radio as radio
from quill.core.weather.models import WeatherLocation

_TUCSON = WeatherLocation("85746", 32.13, -111.03)
_OTHER = WeatherLocation("Columbus", 39.9612, -82.9988)
_COVERAGE = """
var ST = [];
ST[431] = "AZ";
COUNTY[431] = "Pima";
SAME[431] = "004019";
SITENAME[431] = "Tucson";
FREQ[431] = "162.400";
CALLSIGN[431] = "WXL30";
STATUS[431] = "NORMAL";
REMARKS[431] = "";
ST[432] = "AZ";
COUNTY[432] = "Pima";
SAME[432] = "304019";
SITENAME[432] = "Tucson";
FREQ[432] = "162.400";
CALLSIGN[432] = "WXL30";
STATUS[432] = "NORMAL";
REMARKS[432] = "NORTHEAST";
ST[2201] = "OH";
COUNTY[2201] = "Franklin";
SAME[2201] = "039049";
SITENAME[2201] = "Columbus";
FREQ[2201] = "162.550";
CALLSIGN[2201] = "KIG86";
STATUS[2201] = "NORMAL";
REMARKS[2201] = "";
ST[9000] = "OH";
COUNTY[9000] = "Test county";
SAME[9000] = "039019";
FREQ[9000] = "162.475";
CALLSIGN[9000] = "WXM99";
"""
_STREAM = {
    "listenurl": "https://wxr.gwes-cdn.net/KIG86",
    "server_name": "Columbus, OH - KIG86",
    "server_type": "audio/mpeg",
}


def _inventory(*rows):
    return {"icestats": {"host": "wxr.gwes-cdn.net", "source": list(rows)}}


def _mock(monkeypatch, *, streams=None, coverage=None, point=None):
    requests = []
    county = "AZC019" if point is None else point

    def http_json(url):
        requests.append(url)
        if url.startswith("https://api.weather.gov/points/"):
            return {"properties": {"county": f"https://api.weather.gov/zones/county/{county}"}}
        if isinstance(streams, Exception):
            raise streams
        return _inventory(_STREAM) if streams is None else streams

    def http_get(url):
        requests.append(url)
        if isinstance(coverage, Exception):
            raise coverage
        return SimpleNamespace(text=lambda: _COVERAGE if coverage is None else coverage)

    monkeypatch.setattr(radio, "http_json", http_json)
    monkeypatch.setattr(radio, "http_get", http_get)
    return requests


def test_tucson_station_frequency_and_partial_codes_without_matching_stream(monkeypatch):
    requests = _mock(monkeypatch)
    result = radio.lookup(_TUCSON)
    assert "Pima" in result.text
    assert result.text.count("WXL30") == 1
    assert "162.400 MHz" in result.text
    assert "Partial-county SAME code: 304019 (NORTHEAST)" in result.text
    assert "No matching online stream is currently listed by GWES" in result.text
    assert "WXM99" not in result.text  # county numbers can repeat by state
    assert not result.streams
    assert requests == [
        "https://api.weather.gov/points/32.1300,-111.0300",
        radio._COVERAGE_URL,
        radio._STREAM_URL,
    ]


def test_live_match_and_alternate_are_distinct(monkeypatch):
    alt = {**_STREAM, "listenurl": "https://wxr.gwes-cdn.net/KIG86-Alt2"}
    _mock(monkeypatch, point="OHC049", streams=_inventory(alt, _STREAM, alt))
    result = radio.lookup(_OTHER)
    assert "GWES lists 2 listening options." in result.text
    assert [stream.url for stream in result.streams] == [_STREAM["listenurl"], alt["listenurl"]]
    assert all(stream.call_sign == "KIG86" for stream in result.streams)


def test_noaa_outage_and_gwes_inventory_are_independent(monkeypatch):
    coverage = _COVERAGE.replace('STATUS[2201] = "NORMAL"', 'STATUS[2201] = "OUT OF SERVICE"')
    _mock(monkeypatch, point="OHC049", coverage=coverage)
    result = radio.lookup(_OTHER)
    assert "transmitter status: out of service" in result.text
    assert "GWES lists 1 listening option." in result.text
    assert "Community streams can be delayed or go offline" in result.text
    assert result.streams[0].url == _STREAM["listenurl"]


def test_single_icecast_source_is_valid():
    _, transmitters = radio.parse_coverage(_COVERAGE, "OHC049")
    result = radio.parse_streams(
        {"icestats": {"host": "wxr.gwes-cdn.net", "source": deepcopy(_STREAM)}},
        transmitters,
    )
    assert len(result) == 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("listenurl", "http://wxr.gwes-cdn.net/KIG86"),
        ("listenurl", "https://wxr.gwes-cdn.net.evil.test/KIG86"),
        ("listenurl", "https://wxr.gwes-cdn.net/KIG86?redirect=outside"),
        ("listenurl", "https://wxr.gwes-cdn.net/KIG860"),
        ("listenurl", "https://evil.test/KIG86"),
        ("server_name", "Nearby Ohio - KIG860"),
        ("server_type", "text/html"),
        ("server_type", ["audio/mpeg"]),
    ],
)
def test_unrecognized_and_nonmatching_mounts_are_not_linked(field, value):
    _, transmitters = radio.parse_coverage(_COVERAGE, "OHC049")
    assert not radio.parse_streams(_inventory({**_STREAM, field: value}), transmitters)


@pytest.mark.parametrize("bad", [TimeoutError(), {}, _inventory(None)])
def test_stream_failure_does_not_hide_frequency_or_claim_no_stream(monkeypatch, bad):
    _mock(monkeypatch, streams=bad)
    result = radio.lookup(_TUCSON)
    assert "162.400 MHz" in result.text
    assert "stream availability could not be checked" in result.text
    assert "No matching online stream" not in result.text
    assert not result.streams


@pytest.mark.parametrize("bad", [TimeoutError(), "<!doctype html>"])
def test_coverage_failure_is_not_no_coverage(monkeypatch, bad):
    requests = _mock(monkeypatch, coverage=bad)
    result = radio.lookup(_TUCSON)
    assert "coverage data is unavailable" in result.text
    assert "No transmitter" not in result.text
    assert radio._STREAM_URL not in requests


def test_valid_absence_does_not_check_gwes(monkeypatch):
    requests = _mock(monkeypatch, point="AZC099")
    result = radio.lookup(_TUCSON)
    assert "No transmitter is listed" in result.text
    assert not result.streams
    assert radio._STREAM_URL not in requests


def test_safe_mode_foreign_country_and_noncounty_zone_do_not_make_requests(monkeypatch):
    requests = _mock(monkeypatch)
    assert "Safe Mode" in radio.lookup(_TUCSON, safe_mode=True).text
    outside = WeatherLocation("Canada", 45, -74, country_code="CA")
    zone = WeatherLocation("Zone", 33, -112, zone_id="AZZ001")
    assert "does not cover" in radio.lookup(outside).text
    assert "could not be determined" in radio.lookup(zone).text
    assert requests == []


def test_county_zone_does_not_send_representative_point(monkeypatch):
    requests = _mock(monkeypatch)
    place = WeatherLocation("Pima County", 32, -110, zone_id="AZC019")
    assert "WXL30" in radio.lookup(place).text
    assert requests == [radio._COVERAGE_URL, radio._STREAM_URL]


def test_weather_radio_handoff_is_explicit_and_handles_no_feed():
    stream = radio.Stream("KIG86", "KIG86 - Primary (GWES)", "https://wxr.gwes-cdn.net/KIG86")
    report = radio.RadioReport("NOAA report", (stream,))
    handoff = radio.radio_handoff(report, radio_available=True)
    assert handoff.has_feed
    assert handoff.call_sign == "KIG86"
    assert handoff.stream_url == stream.url
    no_feed = radio.radio_handoff(radio.RadioReport("No feed"), radio_available=True)
    assert not no_feed.has_feed
