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
    assert "1.0 millimeters, observed December 25" in output
    assert "Trace precipitation" in output
    assert (
        "Dry gauge (NC-BC-53), 3.3 kilometers north. No rain, observed December 25 at 7:00 AM"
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
