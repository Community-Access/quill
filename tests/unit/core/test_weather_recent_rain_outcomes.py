"""Recent Rain preserves positive liquid-equivalent precipitation, zero, and unavailable.

A tester's Asheville and Seattle both read "Recent Rain data is unavailable" in
3.2.1. Asheville had had no rain at all. These pin the three outcomes, the null
and no-coverage cases, and the millimeter radar pixels.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from quill.core.weather import rain_recent as rain
from quill.core.weather.models import WeatherLocation

_END = datetime(2026, 12, 26, 14, tzinfo=UTC)  # 9:00 AM in Asheville
_RADAR_END = _END + timedelta(hours=5)
_ASHEVILLE = WeatherLocation("Asheville, NC", 35.5951, -82.5515, state="NC", country_code="US")
_TZ = "America/New_York"


def _pass2(mm: float) -> rain.MultiSensorEstimate:
    return rain.MultiSensorEstimate("CONUS_MRMS_MultiSensor_QPE_24H_Pass2", _END, mm)


def _radar(one: float | None, day: float | None) -> dict[int, tuple[rain.Raster, float | None]]:
    return {
        1: (rain.Raster(1, 11, _RADAR_END), one),
        24: (rain.Raster(24, 12, _RADAR_END), day),
    }


def _say(evidence: rain.RainEvidence, *, inches: bool = True) -> str:
    return rain.recent_rain_report(
        _ASHEVILLE, safe_mode=False, inches=inches, time_zone=_TZ, evidence=evidence
    )


# -- the three outcomes ------------------------------------------------------------


def test_fetched_with_precipitation_says_the_amount() -> None:
    text = _say(rain.RainEvidence(_radar(0.1, 6.8), _pass2(6.6), "", ""))
    assert (
        "Gauge-informed NOAA MRMS estimate: about 0.26 inches of liquid-equivalent "
        "precipitation in the 24 hours ending 9:00 AM Eastern time on December 26, 2026." in text
    )
    assert "unavailable" not in text
    assert "Precipitation type is not available from these estimates" in text
    assert "of rain" not in text


def test_fetched_with_no_rain_says_no_rain() -> None:
    text = _say(rain.RainEvidence(_radar(0.0, 0.0), _pass2(0.0), "", ""))
    assert (
        "Gauge-informed NOAA MRMS estimate: no measurable precipitation in the 24 hours "
        "ending 9:00 AM Eastern time on December 26, 2026." in text
    )
    assert (
        "Radar-only NOAA MRMS estimate, hour ending 2:00 PM Eastern time on December 26, 2026: "
        "no measurable precipitation estimated." in text
    )
    assert "unavailable" not in text
    assert "zero inches" not in text


def test_no_rain_in_millimeters_too() -> None:
    text = _say(rain.RainEvidence(_radar(0.0, 0.0), _pass2(0.0), "", ""), inches=False)
    assert (
        "Gauge-informed NOAA MRMS estimate: no measurable precipitation in the 24 hours "
        "ending 9:00 AM Eastern time on December 26, 2026." in text
    )


def test_a_trace_is_neither_no_rain_nor_an_amount() -> None:
    text = _say(rain.RainEvidence({}, _pass2(0.1), "", ""))
    assert (
        "Gauge-informed NOAA MRMS estimate: only a trace of liquid-equivalent precipitation, "
        "less than 0.01 inches, in the 24 hours ending" in text
    )


def test_could_not_fetch_says_unavailable_with_the_reason() -> None:
    evidence = rain.RainEvidence(
        {},
        None,
        "NOAA MRMS 24-hour Pass 2 data was unavailable.",
        "The NOAA MRMS radar service could not be reached.",
    )
    text = _say(evidence)
    assert text.splitlines()[1:] == [
        "Recent rain is unavailable. NOAA's precipitation estimates could not be reached just now. "
        "Try again with Refresh (F5)."
    ]


def test_network_down_end_to_end_is_unavailable_not_no_rain(monkeypatch) -> None:
    def down(*_args: Any, **_kwargs: Any) -> Any:
        raise TimeoutError("timed out")

    monkeypatch.setattr(rain, "http_json", down)
    text = rain.recent_rain_report(_ASHEVILLE, safe_mode=False, time_zone=_TZ)
    assert "Recent rain is unavailable." in text
    assert "could not be reached" in text


_ESTIMATE_LINE_STARTS = (rain.GAUGE_PRODUCT, rain.RADAR_PRODUCT)


@pytest.mark.parametrize(
    "evidence",
    [
        rain.RainEvidence(_radar(0.1, 6.8), _pass2(6.6), "", ""),
        rain.RainEvidence(_radar(0.0, 0.0), _pass2(0.0), "", ""),
        rain.RainEvidence(_radar(None, None), _pass2(0.1), "", ""),
        rain.RainEvidence(_radar(0.0, 3.0), None, rain.NO_COVERAGE_STATUS, ""),
        rain.RainEvidence(_radar(0.2, None), None, rain.NO_COVERAGE_STATUS, ""),
    ],
)
def test_every_estimate_line_names_its_product_first(evidence: rain.RainEvidence) -> None:
    """A tester could not tell which figure was the gauge-informed one (Weather 3.2.4).

    Any line carrying an amount or an "unavailable" for one estimate starts with
    the product's name, so one line heard on its own still says which it is."""
    lines = _say(evidence).splitlines()[1:]
    estimate_lines = [
        line
        for line in lines
        if any(word in line for word in ("inches", "precipitation in", "unavailable"))
        or line.endswith("precipitation estimated.")
    ]
    assert estimate_lines
    for line in estimate_lines:
        assert line.startswith(_ESTIMATE_LINE_STARTS), line


# -- nulls and no coverage ---------------------------------------------------------


def test_a_null_radar_field_does_not_hide_a_fetched_zero() -> None:
    """Null radar pixels (no coverage) beside a fetched zero still read "no rain"."""
    text = _say(rain.RainEvidence(_radar(None, None), _pass2(0.0), "", ""))
    assert (
        "Gauge-informed NOAA MRMS estimate: no measurable precipitation in the 24 hours "
        "ending 9:00 AM Eastern time on December 26, 2026." in text
    )
    assert "Radar-only NOAA MRMS estimate, hour: unavailable." in text


def test_a_null_pass2_value_is_no_coverage_not_no_rain(monkeypatch) -> None:
    feature = {
        "id": "item",
        "properties": {"datetime": "2026-12-26T14:00:00Z", "noaa_mrms_qpe:region": "CONUS"},
        "assets": {"cog": {"href": "https://example.invalid/cog.tif"}},
    }
    monkeypatch.setattr(rain, "http_json", lambda _url: {"values": [None]})
    estimate, status = rain._sample_feature(_ASHEVILLE, feature)
    assert estimate is None
    assert status == rain.NO_COVERAGE_STATUS
    text = _say(rain.RainEvidence({}, None, status, "NOAA MRMS radar returned no radar value."))
    assert "NOAA has no precipitation estimate for this exact location." in text


def test_without_pass2_the_radar_day_answers(monkeypatch) -> None:
    text = _say(rain.RainEvidence(_radar(0.0, 0.0), None, rain.NO_COVERAGE_STATUS, ""))
    assert (
        "Radar-only NOAA MRMS estimate: no measurable precipitation in the 24 hours ending "
        "2:00 PM Eastern time on December 26, 2026." in text
    )
    assert "Radar-only NOAA MRMS estimate, 24 hours" not in text  # it is the headline


@pytest.mark.parametrize("value", ["NoData", "-3", None])
def test_radar_nodata_pixels_are_missing(value: object) -> None:
    raster = rain.Raster(1, 1, _END)
    reply = {
        "value": value,
        "catalogItems": {
            "features": [
                {"attributes": {"objectid": 1, "idp_validendtime": int(_END.timestamp() * 1000)}}
            ]
        },
    }
    assert rain.parse_pixel(reply, raster) is None


# -- units and sources -------------------------------------------------------------


def test_radar_pixels_are_millimeters() -> None:
    """Seattle, 2026-12-26: a 6.8 pixel beside Pass 2's 6.6 mm is 0.27 inches."""
    text = _say(rain.RainEvidence(_radar(0.1, 6.8), _pass2(6.6), "", ""))
    assert (
        "Radar-only NOAA MRMS estimate, 24 hours ending 2:00 PM Eastern time on "
        "December 26, 2026: 0.27 inches of liquid-equivalent precipitation." in text
    )
    assert "6.80 inches" not in text


def test_the_source_line_names_only_what_was_used() -> None:
    both = _say(rain.RainEvidence(_radar(0.0, 0.0), _pass2(0.0), "", ""))
    assert both.splitlines()[-1] == (
        "Sources: NOAA's gauge-informed estimate and NOAA radar estimates. "
        "Estimates, not forecasts."
    )
    radar_only = _say(rain.RainEvidence(_radar(0.0, 0.0), None, rain.NO_COVERAGE_STATUS, ""))
    assert radar_only.splitlines()[-1] == "Source: NOAA radar estimates. Estimates, not forecasts."


def test_one_fetch_serves_summary_and_details(monkeypatch) -> None:
    calls: list[object] = []
    evidence = rain.RainEvidence(_radar(0.0, 0.0), _pass2(0.0), "", "")

    def gather(location: object, **_kwargs: object) -> rain.RainEvidence:
        calls.append(location)
        return evidence

    monkeypatch.setattr(rain, "gather_evidence", gather)
    summary, details = rain.recent_rain(_ASHEVILLE, safe_mode=False, time_zone=_TZ)
    assert len(calls) == 1
    assert "Gauge-informed NOAA MRMS estimate: no measurable precipitation" in summary
    assert "snowfall depth is unknown" in summary
    assert "These rasters do not supply precipitation type or snowfall depth" in details
    assert "raw and source unit: 0.000000 millimeters" in details
