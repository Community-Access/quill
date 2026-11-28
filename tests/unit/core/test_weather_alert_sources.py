"""One alert pipeline for every service: routing, silence outside coverage, and a
failed source feeding into feed health (never an all-clear)."""

from __future__ import annotations

import urllib.error
from datetime import time
from pathlib import Path

import pytest

from quill.core.weather import (
    alert_delivery,
    alert_rules,
    alert_sources,
    feed_health,
    headless_check,
    nws,
    source_health,
)
from quill.core.weather.feed_health import FeedState
from quill.core.weather.locations import WeatherLocationStore
from quill.core.weather.models import WeatherAlert, WeatherLocation, WeatherReport
from quill.core.weather.source_cache import SourceCache

VANCOUVER = (49.28, -123.12)
SEATTLE = (47.61, -122.33)
BERGEN = (60.39, 5.32)
SYDNEY = (-33.87, 151.21)


def _alert(alert_id: str, event: str = "Fog Advisory", severity: str = "Moderate") -> WeatherAlert:
    return WeatherAlert(id=alert_id, event=event, severity=severity)


def _out_of_bounds() -> nws.WeatherError:
    error = nws.WeatherError("Could not reach the weather service")
    error.__cause__ = urllib.error.HTTPError(
        "https://api.weather.gov/", 400, "out of bounds", {}, None
    )  # type: ignore[arg-type]
    return error


def _boom(_url: str = "") -> list:
    raise urllib.error.URLError("offline")


def test_a_place_is_asked_only_the_services_that_cover_it() -> None:
    asked: list[str] = []

    def spy(name: str, found: list[WeatherAlert]):  # noqa: ANN202
        def _ask() -> list[WeatherAlert]:
            asked.append(name)
            return found

        return _ask

    fetchers = {
        "nws": spy("nws", [_alert("n1")]),
        "eccc": spy("eccc", [_alert("e1")]),
        "metno": spy("metno", [_alert("m1")]),
    }
    got = alert_sources.fetch_alerts(*SEATTLE, cache=SourceCache(), fetchers=fetchers)
    assert [a.id for a in got] == ["n1"] and asked == ["nws"]
    asked.clear()
    got = alert_sources.fetch_alerts(*BERGEN, cache=SourceCache(), fetchers=fetchers)
    assert [a.id for a in got] == ["m1"] and asked == ["metno"]


def test_a_place_no_service_covers_is_silent_and_asks_nobody() -> None:
    def never() -> list[WeatherAlert]:
        raise AssertionError("must not be asked")

    got = alert_sources.fetch_alerts(
        *SYDNEY, cache=SourceCache(), fetchers={"nws": never, "eccc": never, "metno": never}
    )
    assert got == []
    assert "not the same as no alerts" in alert_sources.coverage_note(*SYDNEY)
    assert alert_sources.coverage_note(*SEATTLE) == ""


def test_the_national_weather_service_saying_out_of_bounds_is_not_a_failure() -> None:
    health = source_health.SourceHealth()
    cache = SourceCache()
    calls = {"nws": 0}

    def nws_says_not_mine(*_a: object, **_k: object) -> list[WeatherAlert]:
        calls["nws"] += 1
        raise _out_of_bounds()

    original = nws.active_alerts
    nws.active_alerts = nws_says_not_mine  # type: ignore[assignment]
    try:
        got = alert_sources.fetch_alerts(
            *VANCOUVER,
            cache=cache,
            health=health,
            fetchers={"eccc": lambda: [_alert("e1", "Snowfall Warning")]},
        )
        alert_sources.fetch_alerts(
            *VANCOUVER, cache=cache, health=health, fetchers={"eccc": lambda: []}
        )
    finally:
        nws.active_alerts = original  # type: ignore[assignment]
    assert [a.id for a in got] == ["e1"]
    assert calls["nws"] == 1, "not covered is remembered, so it is not asked again"
    assert health.state_of("nws", *VANCOUVER, now=1.0) is FeedState.NEVER, "no noise about NWS"


def test_when_the_only_covering_service_is_down_it_is_an_error_naming_it() -> None:
    health = source_health.SourceHealth()
    with pytest.raises(alert_sources.AlertSourceError) as caught:
        alert_sources.fetch_alerts(
            *BERGEN, cache=SourceCache(), health=health, fetchers={"metno": lambda: _boom()}
        )
    assert caught.value.service_name == "MET Norway"
    assert health.state_of("metno", *BERGEN, now=1.0) is FeedState.DEGRADED


def test_where_two_services_cover_one_answering_is_enough_to_speak_but_the_other_is_recorded() -> (
    None
):
    health = source_health.SourceHealth()
    got = alert_sources.fetch_alerts(
        *VANCOUVER,
        cache=SourceCache(),
        health=health,
        fetchers={"nws": lambda: [_alert("n1")], "eccc": lambda: _boom()},
    )
    assert [a.id for a in got] == ["n1"]
    assert (
        health.tracker.places[f"eccc|{VANCOUVER[0]:.3f},{VANCOUVER[1]:.3f}"].consecutive_failures
        == 1
    )


def test_alerts_from_two_services_are_one_list_sorted_by_severity_without_duplicates() -> None:
    got = alert_sources.fetch_alerts(
        *VANCOUVER,
        cache=SourceCache(),
        fetchers={
            "nws": lambda: [_alert("same", severity="Minor")],
            "eccc": lambda: [_alert("same"), _alert("x", "Tornado Warning", "Extreme")],
        },
    )
    assert [a.id for a in got] == ["x", "same"]


def test_safe_mode_asks_nobody_and_says_so() -> None:
    with pytest.raises(nws.WeatherError, match="Safe Mode"):
        alert_sources.fetch_alerts(*SEATTLE, safe_mode=True, cache=SourceCache())


# -- one pipeline: alert choices, delivery and the report -------------------------------


def _choices(**clause: list[str]) -> alert_rules.AlertChoices:
    rules = alert_rules.RuleSet(
        selection=alert_rules.Selection(preset="custom", custom=alert_rules.Clause(**clause))
    )
    return alert_rules.AlertChoices(general=rules)


def test_a_canadian_alert_goes_through_alert_choices_like_any_other() -> None:
    warning = WeatherAlert(
        id="c1", event="Avertissement de neige", event_key="Snowfall Warning", severity="Severe"
    )
    noon = time(12, 0)
    only_tornado = _choices(categories=["Tornado"])
    only_winter = _choices(categories=["Winter weather"], kinds=["Warning"])
    assert "c1" in alert_delivery.hidden_ids([warning], "p", only_tornado, noon)
    assert "c1" not in alert_delivery.hidden_ids([warning], "p", only_winter, noon)


def test_extreme_still_breaks_through_for_a_norwegian_alert() -> None:
    extreme = WeatherAlert(id="m9", event="Storm Warning", severity="Extreme")
    nothing_wanted = _choices(categories=["Tornado"])
    assert alert_delivery.hidden_ids([extreme], "p", nothing_wanted, time(3, 0)) == set()
    nothing_wanted.extreme_always = False
    assert alert_delivery.hidden_ids([extreme], "p", nothing_wanted, time(3, 0)) == {"m9"}


def test_quiet_hours_hold_back_a_moderate_canadian_alert_but_not_an_extreme_one() -> None:
    quiet = alert_rules.AlertChoices(quiet=alert_rules.QuietHours(enabled=True))
    moderate = _alert("a")
    extreme = _alert("b", "Tornado Warning", "Extreme")
    hidden = alert_delivery.hidden_ids([moderate, extreme], "p", quiet, time(23, 30), "quiet hours")
    assert hidden == {"a"}


def test_a_report_for_a_place_outside_the_united_states_gets_that_places_alerts() -> None:
    report = WeatherReport(location=WeatherLocation("Bergen", *BERGEN))
    original = alert_sources.fetch_alerts
    alert_sources.fetch_alerts = lambda *a, **k: [_alert("m1", "Wind Gusts Advisory")]  # type: ignore[assignment]
    try:
        alert_sources.attach_alerts(report)
    finally:
        alert_sources.fetch_alerts = original  # type: ignore[assignment]
    assert [a.id for a in report.alerts] == ["m1"] and report.notes == []


def test_a_report_says_when_its_alerts_could_not_be_checked_and_when_nothing_covers_it() -> None:
    report = WeatherReport(location=WeatherLocation("Bergen", *BERGEN))
    original = alert_sources.fetch_alerts

    def failing(*_a: object, **_k: object) -> list:
        raise alert_sources.AlertSourceError("down", service_name="MET Norway")

    alert_sources.fetch_alerts = failing  # type: ignore[assignment]
    try:
        alert_sources.attach_alerts(report)
    finally:
        alert_sources.fetch_alerts = original  # type: ignore[assignment]
    assert report.alerts == [] and "MET Norway" in report.notes[0]
    assert "could not be checked" in report.notes[0]

    london = WeatherReport(location=WeatherLocation("Sydney", *SYDNEY))
    alert_sources.attach_alerts(london)
    assert "not the same as no alerts" in london.notes[0]


# -- a failed source feeding into feed health ------------------------------------------


def test_a_failed_source_is_a_failed_check_in_feed_health_never_an_all_clear(
    tmp_path: Path,
) -> None:
    store = WeatherLocationStore()
    store.add(WeatherLocation("Bergen", *BERGEN, id="bergen"))
    from quill.core.weather import locations as loc_store

    loc_store.save_locations(tmp_path, store)
    clock = [1_800_000_000.0]

    def fetch(lat: float, lon: float) -> list[WeatherAlert]:
        return alert_sources.fetch_alerts(
            lat,
            lon,
            cache=SourceCache(),
            fetchers={"metno": lambda: _boom()},
        )

    notices: list[feed_health.Notice] = []
    for _ in range(4):  # failing for longer than the "cannot be reached" threshold
        with pytest.raises(alert_sources.AlertSourceError):
            headless_check.run_check(
                tmp_path, fetch_alerts=fetch, now=lambda: clock[0], on_notice=notices.append
            )
        clock[0] += 400
    tracker = __import__("quill.core.weather.feed_health_store", fromlist=["x"]).load_tracker(
        tmp_path
    )
    health = tracker.places["bergen"]
    assert health.service == "MET Norway"
    assert health.last_success is None and health.last_alerts == []
    assert tracker.state_of("bergen", clock[0]) is FeedState.UNREACHABLE
    assert notices, "an unreachable service must be said"
    assert "MET Norway" in notices[0].text and "National Weather Service" not in notices[0].text
    assert "Alerts may be missing" in notices[0].text
    summary = tracker.summary(clock[0], ["bergen"])
    assert "MET Norway" in summary and "may be missing" in summary


def test_the_status_report_names_each_service_and_the_uncovered_places() -> None:
    health = source_health.SourceHealth()
    health.record_failure("eccc", *VANCOUVER, urllib.error.URLError("offline"), now=100.0)
    health.record_success("metno", *BERGEN, [], now=100.0)
    lines = health.status_lines(
        [("Vancouver", *VANCOUVER), ("Bergen", *BERGEN), ("Sydney", *SYDNEY)], now=200.0
    )
    text = "\n".join(lines)
    assert "Vancouver, Environment Canada: Having trouble" in text
    assert "Bergen, MET Norway: Working" in text
    assert "Sydney" in text and "not the same as no alerts" in text


def test_source_health_survives_a_restart(tmp_path: Path) -> None:
    health = source_health.SourceHealth()
    health.record_failure("metno", *BERGEN, urllib.error.URLError("offline"), now=5.0)
    source_health.save(tmp_path, health)
    again = source_health.load(tmp_path)
    assert (
        again.tracker.places and next(iter(again.tracker.places.values())).consecutive_failures == 1
    )
    (tmp_path / "weather_source_health.json").write_text("{ broken", encoding="utf-8")
    assert source_health.load(tmp_path).tracker.places == {}


def test_quick_weather_and_the_center_get_canadian_alerts_through_the_worldwide_report(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.weather import open_meteo

    place = WeatherLocation("Calgary", 51.05, -114.07)
    monkeypatch.setattr(
        nws, "fetch_report", lambda *a, **k: (_ for _ in ()).throw(nws.WeatherError("not US"))
    )
    monkeypatch.setattr(open_meteo, "fetch_report", lambda loc, **k: WeatherReport(location=loc))
    monkeypatch.setattr(
        alert_sources, "fetch_alerts", lambda *a, **k: [_alert("c1", "Snowfall Warning")]
    )
    report = nws.fetch_report_worldwide(place)
    assert [a.id for a in report.alerts] == ["c1"], "Canada is not told 'no alerts'"
