from quill.core.weather import cocorahs
from quill.core.weather.models import WeatherLocation

_EXPORT = """\
StationNumber,StationName,ObservationDate,ObservationTime,Latitude,Longitude,TotalPrecipAmt
NC-BC-51,Asheville gauge,2026-12-24,07:00 AM,35.59,-82.55,1.36
NC-BC-51,Asheville gauge,2026-12-25,07:00 AM,35.59,-82.55,0.04
NC-BC-52,Trace gauge,2026-12-25,07:00 AM,35.60,-82.55,T
NC-BC-53,Dry gauge,2026-12-25,07:00 AM,35.61,-82.55,0
NC-BC-54,Missing gauge,2026-12-25,07:00 AM,35.58,-82.55,NA
NC-ON-159,Distant gauge,2026-12-25,07:00 AM,34.70,-77.14,4.30
"""
_PLACE = WeatherLocation("Asheville", 35.58, -82.55, state="North Carolina", country_code="US")


def test_gauges_use_latest_day_and_preserve_trace_and_zero(monkeypatch):
    def export(state, *args):
        assert state == "NC"
        return _EXPORT

    monkeypatch.setattr(cocorahs, "_daily_csv", export)
    output = cocorahs.nearby_gauge_report(
        _PLACE, safe_mode=False, inches=False, time_zone="America/New_York"
    )
    assert "Total liquid-equivalent precipitation: 1.0 millimeters." in output
    assert "Observed December 25, 2026" in output
    assert "Total liquid-equivalent precipitation: trace." in output
    assert (
        "Dry gauge (NC-BC-53), 3.3 kilometers north. Total liquid-equivalent precipitation: "
        "zero millimeters. New snowfall depth: not reported. Observed December 25, 2026 at 7:00 AM"
        in output
    )
    assert "December 24" not in output
    assert "Missing gauge" not in output
    assert "Distant gauge" not in output
    assert output.endswith(
        "Source: CoCoRaHS, the Community Collaborative Rain, Hail and Snow Network "
        "(volunteer observers)."
    )


def test_source_line_only_when_there_are_reports(monkeypatch):
    monkeypatch.setattr(cocorahs, "_daily_csv", lambda *_a: _EXPORT.splitlines()[0])
    output = cocorahs.nearby_gauge_report(
        _PLACE, safe_mode=False, inches=True, time_zone="America/New_York"
    )
    assert "No nearby daily CoCoRaHS reports" in output
    assert "Source:" not in output


def test_gauges_keep_safe_mode_offline(monkeypatch):
    def export(*args):
        raise AssertionError("Safe Mode attempted to retrieve an export")

    monkeypatch.setattr(cocorahs, "_daily_csv", export)
    assert cocorahs.nearby_gauge_report(_PLACE, safe_mode=True, inches=True, time_zone="") == ""


def test_actual_optional_snow_fields_separate_liquid_snow_and_snowpack():
    # Header is the actual existing public daily export schema (2026-12-27).
    # The values/station labels are synthetic; all units in the CSV are inches.
    body = """\
ObservationDate,ObservationTime,EntryDateTime,StationNumber,StationName,Latitude,Longitude,TotalPrecipAmt,NewSnowDepth,NewSnowSWE,TotalSnowDepth,TotalSnowSWE,DateTimeStamp
2026-12-25,07:00 AM,,NC-BC-51,Fresh snow,35.59,-82.55,0.25,2.0,0.20,8.0,2.4,
2026-12-25,08:15 AM,,NC-BC-52,No new snow,35.60,-82.55,0.10,0,0,7.0,1.1,
2026-12-25,09:30 AM,,NC-BC-53,Snow only,35.61,-82.55,NA,T,NA,4.0,0.3,
"""
    imperial = cocorahs._nearby_lines(body, _PLACE, state="NC", inches=True)
    assert "Total liquid-equivalent precipitation: 0.25 inches." in imperial[0]
    assert "New snowfall depth: 2 inches." in imperial[0]
    assert "New snow water equivalent: 0.20 inches." in imperial[0]
    assert "8.0" not in imperial[0]  # snowpack is not new snowfall
    assert "zero (observer reported no new snowfall)" in imperial[1]
    assert "Total liquid-equivalent precipitation: not reported." in imperial[2]
    assert "New snowfall depth: trace." in imperial[2]
    assert "Observed December 25, 2026 at 9:30 AM station local time." in imperial[2]
    metric = cocorahs._nearby_lines(body, _PLACE, state="NC", inches=False)
    assert "Total liquid-equivalent precipitation: 6.3 millimeters." in metric[0]
    assert "New snowfall depth: 5.1 centimeters." in metric[0]
    assert "New snow water equivalent: 5.1 millimeters." in metric[0]


def test_missing_invalid_snow_is_not_zero_and_snow_water_is_not_depth():
    body = """\
StationNumber,StationName,ObservationDate,ObservationTime,Latitude,Longitude,TotalPrecipAmt,NewSnowDepth,NewSnowSWE,TotalSnowDepth
NC-BC-51,Unknown snow,2026-12-25,07:00 AM,35.59,-82.55,0.04,-999,NA,9
NC-BC-52,Water only,2026-12-25,07:00 AM,35.60,-82.55,NA,NaN,0.15,12
NC-BC-53,Missing all,2026-12-25,07:00 AM,35.61,-82.55,-999,Infinity,NA,20
"""
    rows = cocorahs._nearby_lines(body, _PLACE, state="NC", inches=True)
    assert len(rows) == 2
    assert "New snowfall depth: not reported." in rows[0]
    assert "Total liquid-equivalent precipitation: not reported." in rows[1]
    assert "New snowfall depth: not reported." in rows[1]
    assert "New snow water equivalent: 0.15 inches." in rows[1]
    assert "Missing all" not in "\n".join(rows)
    assert "zero (observer" not in "\n".join(rows)
