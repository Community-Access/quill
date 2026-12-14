"""Offline tests of NOAA storm-object interpretation, not live weather advice."""

from datetime import UTC, datetime, timedelta
from unittest.mock import patch

import pytest

from quill.core.weather import storms_nearby as storms
from quill.core.weather.models import WeatherLocation

NOW = datetime(2026, 12, 14, 4, 5, tzinfo=UTC)
NAME = "MRMS_PROBSEVERE_20261214_040300.json"
PLACE = WeatherLocation("Test location", 32.09, -111.04, country_code="US")


def collection(*features):
    return {
        "type": "FeatureCollection",
        "source": "NOAA/NCEP Central Operations",
        "product": "ProbSevere 3.0",
        "validTime": "20261214_040300 UTC",
        "productionTime": "20261214_040420 UTC",
        "features": list(features),
    }


def cell(lon, lat):
    return {
        "type": "Feature",
        "properties": {"MLAT": "0", "MLON": "0", "MOTION_EAST": "-999"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [
                    [lon - 0.05, lat - 0.05],
                    [lon + 0.05, lat - 0.05],
                    [lon + 0.05, lat + 0.05],
                    [lon - 0.05, lat - 0.05],
                ]
            ],
        },
    }


def test_latest_is_sorted_allowed_and_current():
    index = (
        f'<a href="{NAME}"><a href="../{NAME}"><a href="'
        'MRMS_PROBSEVERE_20261214_041100.json"><a href="MRMS_PROBSEVERE_20261214_040100.json">'
    )
    assert storms.latest_filename(index.encode(), NOW) == NAME
    with pytest.raises(ValueError):
        storms.latest_filename(index.encode(), NOW + timedelta(minutes=20))


def test_direction_uses_geometry_ignoring_provider_vector_and_truncated_coordinates():
    valid, matches = storms.parse_frame(
        collection(cell(-111.5, 31.90), cell(-113, 32)), NAME, PLACE, NOW
    )
    assert len(matches) == 1
    assert matches[0].direction == "southwest"
    assert 25 < matches[0].miles < 35
    report = storms.describe_storms(PLACE, valid, matches)
    assert "04:03 UTC" in report and "southwest" in report
    assert "not a projected path or arrival time" in report and "official alerts" in report


def test_overlapping_polygon_and_fresh_empty_are_distinct():
    valid, matches = storms.parse_frame(collection(), NAME, PLACE, NOW)
    assert "No tracked storm centers" in storms.describe_storms(PLACE, valid, matches)
    polygon = cell(-111.04, 32.09)
    polygon["geometry"]["coordinates"][0].insert(3, [-111.09, 32.14])
    valid, matches = storms.parse_frame(collection(polygon), NAME, PLACE, NOW)
    assert matches[0].over_point
    assert "overlaps" in storms.describe_storms(PLACE, valid, matches)


def test_malformed_and_stale_never_read_as_clear():
    with pytest.raises(ValueError):
        storms.parse_frame(collection({"type": "Feature", "geometry": None}), NAME, PLACE, NOW)
    with pytest.raises(ValueError):
        storms.parse_frame(collection(), NAME, PLACE, NOW + timedelta(minutes=10))
    with pytest.raises(ValueError):
        storms.parse_frame(collection(), "MRMS_PROBSEVERE_20261214_040101.json", PLACE, NOW)


def test_request_suppression_and_transport_failure():
    with patch.object(storms, "http_get", side_effect=OSError) as fetch:
        assert "Safe Mode" in storms.storms_nearby_report(PLACE, safe_mode=True)
        foreign = WeatherLocation("Other", 32, -111, country_code="MX")
        assert "unavailable" in storms.storms_nearby_report(foreign, safe_mode=False)
        fetch.assert_not_called()
        report = storms.storms_nearby_report(PLACE, safe_mode=False)
        assert "unavailable" in report and "No tracked storm centers" not in report
        fetch.assert_called_once()


def test_report_adds_observed_motion_only_from_three_current_agreeing_scans():
    from types import SimpleNamespace

    frames = {}
    for minute, longitude in [(59, -111.6), (1, -111.57), (3, -111.54)]:
        stamp = f"20261214_{3 if minute == 59 else 4:02d}{minute:02d}00"
        feature = cell(longitude, 31.9)
        feature["properties"]["ID"] = "consistent"
        snapshot = collection(feature)
        snapshot["validTime"] = snapshot["productionTime"] = f"{stamp} UTC"
        frames[f"MRMS_PROBSEVERE_{stamp}.json"] = snapshot

    def download(url, **_kwargs):
        return frames[url.rsplit("/", 1)[-1]]

    index = "".join(f'<a href="{name}">' for name in frames).encode()
    storms._download_frame.cache_clear()
    try:
        with (
            patch.object(storms, "datetime", wraps=datetime) as clock,
            patch.object(storms, "http_get", return_value=SimpleNamespace(body=index)),
            patch.object(storms, "http_json", side_effect=download) as fetch,
        ):
            clock.now.return_value = NOW
            text = storms.storms_nearby_report(PLACE, safe_mode=False)
            assert "southwest.\nRecently moved east over about 4 minutes." in text
            assert "not a projected path or arrival time" in text
            assert fetch.call_count == 3
            assert storms.storms_nearby_report(PLACE, safe_mode=False) == text
            assert fetch.call_count == 3
            clock.now.return_value = NOW + timedelta(minutes=4)
            assert "Recently moved" not in storms.storms_nearby_report(PLACE, safe_mode=False)
    finally:
        storms._download_frame.cache_clear()
