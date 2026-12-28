from types import SimpleNamespace

from quill.core.weather.models import CurrentConditions
from quill.ui.weather import home_brief


def test_missing_and_stale_briefs_never_claim_clear_conditions():
    for report, stale in ((None, False), (object(), True)):
        text = home_brief.compose("Tucson", report, object(), now=1000, stale=stale)
        assert "active alerts are unavailable" in text
        assert "No active alerts" not in text
        assert "F5" in text


def test_brief_leads_with_alert_and_reuses_fresh_cached_forecast(monkeypatch):
    report = SimpleNamespace(
        current=CurrentConditions(temperature_f=65),
        notes=[],
        next_hour_checked=990,
        next_hour_grid={},
    )
    settings = SimpleNamespace(temperature_unit="F")
    alert = SimpleNamespace(event="Flood Warning")
    monkeypatch.setattr(home_brief.render, "filtered_alerts", lambda *_: [alert])
    monkeypatch.setattr(home_brief.render, "current_conditions_line", lambda *_: "65 degrees")
    monkeypatch.setattr(home_brief.next_hour, "forecast_window", lambda *_: object())
    monkeypatch.setattr(
        home_brief.next_hour, "describe_precipitation", lambda *_, **_kw: "Rain possible soon."
    )
    text = home_brief.compose("Tucson", report, settings, now=1000)
    assert text.index("Flood Warning") < text.index("65 degrees") < text.index("Rain possible")
    assert "full text under Active Alerts" in text


def test_failure_and_expired_forecast_stay_explicit(monkeypatch):
    report = SimpleNamespace(
        current=None,
        notes=["Active alerts could not be checked -- try Refresh."],
        next_hour_checked=600,
        next_hour_grid={},
    )
    monkeypatch.setattr(home_brief.render, "filtered_alerts", lambda *_: [])

    def unexpected(*_args):
        raise AssertionError("The brief used an expired grid.")

    monkeypatch.setattr(home_brief.next_hour, "forecast_window", unexpected)
    text = home_brief.compose("Tucson", report, object(), now=1000)
    assert "Active alerts could not be checked" in text
    assert "No active alerts" not in text
    assert "next-hour precipitation forecast is unavailable" in text


def test_filtered_alerts_are_not_reported_as_an_all_clear(monkeypatch):
    report = SimpleNamespace(
        current=None, notes=[], alerts=[object()], next_hour_checked=0, next_hour_grid=None
    )
    monkeypatch.setattr(home_brief.render, "filtered_alerts", lambda *_: [])
    text = home_brief.compose("Tucson", report, object(), now=1000)
    assert "No active alerts match your alert settings." in text
    assert "No active alerts in the latest check" not in text
