from datetime import UTC, datetime, timedelta

from quill.core.weather import aurora, coastal
from quill.core.weather.models import WeatherLocation

NOW = datetime(2026, 12, 14, 4, tzinfo=UTC)
TUCSON = WeatherLocation("Tucson", 32.09, -111.04, country_code="US")
SF = WeatherLocation("San Francisco", 37.80, -122.46, country_code="US")
ALASKA = WeatherLocation("Fairbanks", 64.84, -147.72, country_code="US")
STATION = {"id": "9414290", "name": "Golden Gate", "lat": 37.81, "lng": -122.46}


def test_tucson_never_requests_coastal_or_aurora(monkeypatch):
    def fail(_url):
        raise AssertionError("No network for inapplicable view")

    monkeypatch.setattr(coastal, "http_json", fail)
    monkeypatch.setattr(aurora, "http_json", fail)
    assert coastal.coastal_report(TUCSON, now=NOW).status == "not_relevant"
    assert aurora.aurora_report(TUCSON, now=NOW).status == "not_relevant"


def test_safe_mode_blocks_network(monkeypatch):
    def fail(_url):
        raise AssertionError("No Safe Mode egress")

    monkeypatch.setattr(coastal, "http_json", fail)
    monkeypatch.setattr(aurora, "http_json", fail)
    assert coastal.coastal_report(SF, now=NOW, safe_mode=True).status == "unavailable"
    assert aurora.aurora_report(ALASKA, now=NOW, safe_mode=True).status == "unavailable"


def test_coastal_distinguishes_forecast_observed_station_and_datum(monkeypatch):
    coastal._catalog.cache_clear()

    def fetch(url):
        if "stations.json" in url:
            return {"stations": [STATION]}
        assert "station=9414290" in url
        assert "datum=MLLW" in url
        assert "time_zone=gmt" in url
        if "product=predictions" in url:
            return {"predictions": [{"t": "2026-12-14 04:08", "v": "-0.156", "type": "L"}]}
        return {
            "metadata": {"id": "9414290"},
            "data": [
                {"t": "2026-12-14 03:48", "v": "0.6", "q": "p"},
            ],
        }

    monkeypatch.setattr(coastal, "http_json", fetch)
    result = coastal.coastal_report(SF, now=NOW)
    assert result.status == "relevant"
    for expected in [
        "Golden Gate",
        "station 9414290",
        "low water",
        "Preliminary observation",
        "Low tide predicted",
        "04:08 UTC",
        "feet",
    ]:
        assert expected in result.text


def test_stale_or_wrong_station_water_level_not_shown(monkeypatch):
    coastal._catalog.cache_clear()

    def fetch(url):
        if "stations.json" in url:
            return {"stations": [STATION]}
        return {
            "predictions": [],
            "metadata": {"id": "1234567"},
            "data": [
                {"t": "2026-12-14 00:48", "v": "0.6", "q": "p"},
            ],
        }

    monkeypatch.setattr(coastal, "http_json", fetch)
    assert coastal.coastal_report(SF, now=NOW).status == "unavailable"


def test_distant_station_does_not_show():
    assert coastal._distance_km(37.80, -121.50, 37.81, -122.46) > coastal._NEAR_KM


def _aurora_payload(observed, forecast, score):
    return {
        "Observation Time": observed.isoformat(),
        "Forecast Time": forecast.isoformat(),
        "coordinates": [[212, 65, score]],
    }


def test_aurora_in_darkness_local_signal_without_horizon_claim(monkeypatch):
    aurora._load_grid.cache_clear()
    monkeypatch.setattr(
        aurora,
        "http_json",
        lambda _u: _aurora_payload(
            NOW - timedelta(minutes=20),
            NOW + timedelta(minutes=40),
            35,
        ),
    )
    report = aurora.aurora_report(ALASKA, now=NOW)
    assert report.status == "relevant"
    assert "04:40 UTC" in report.text
    assert "not a sighting or a visibility guarantee" in report.text


def test_weak_aurora_or_daylight_is_not_relevant(monkeypatch):
    aurora._load_grid.cache_clear()
    monkeypatch.setattr(
        aurora,
        "http_json",
        lambda _u: _aurora_payload(
            NOW - timedelta(minutes=20),
            NOW + timedelta(minutes=40),
            6,
        ),
    )
    assert aurora.aurora_report(ALASKA, now=NOW).status == "not_relevant"
    # Strong signal still does not appear at local midday in summer.
    noon = datetime(2026, 6, 20, 21, tzinfo=UTC)
    monkeypatch.setattr(
        aurora,
        "http_json",
        lambda _u: _aurora_payload(
            noon,
            noon + timedelta(minutes=40),
            90,
        ),
    )
    assert aurora.aurora_report(ALASKA, now=noon).status == "not_relevant"


def test_aurora_stale_grid_is_not_treated_as_no_activity(monkeypatch):
    aurora._load_grid.cache_clear()
    monkeypatch.setattr(
        aurora,
        "http_json",
        lambda _u: _aurora_payload(
            NOW - timedelta(hours=6),
            NOW - timedelta(hours=5),
            0,
        ),
    )
    assert aurora.aurora_report(ALASKA, now=NOW).status == "unavailable"
