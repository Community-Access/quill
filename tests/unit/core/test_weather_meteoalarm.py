"""MeteoAlarm warnings, from recorded real responses, and the terms they come with."""

from __future__ import annotations

import re
import urllib.error
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.weather import alert_rules, alert_sources, coverage, meteoalarm, source_health
from quill.core.weather.source_cache import SourceCache
from tests.unit.core.weather_source_fixtures import FakeGet, load_bytes, load_json, response

LANDECK = (47.14, 10.57)  # inside the recorded Landeck area, AT706
NOW = datetime(2026, 11, 28, 12, 0, tzinfo=UTC)
FEED = "https://feeds.meteoalarm.org/feeds/meteoalarm-legacy-atom-austria"
CAP = "https://feeds.meteoalarm.org/api/v1/warnings/feeds-austria/fbf900c6-92dc-42a0-a3cc-794d4ff74002"
GEOCODES = load_json("meteoalarm_geocodes_sample.json")


@pytest.fixture(autouse=True)
def _fresh_feeds() -> None:
    meteoalarm.forget_feeds()


def _table(cap_answer: object | None = None) -> FakeGet:
    return FakeGet({
        FEED: response(load_bytes("meteoalarm_atom_austria.xml")),
        CAP: cap_answer
        if cap_answer is not None
        else response(load_bytes("meteoalarm_cap_austria_landeck.xml")),
    })


def _alerts(tmp_path: Path, get: FakeGet, *, language: str = "en", clock: float = 1000.0) -> list:
    return meteoalarm.active_alerts(
        *LANDECK,
        data_dir=tmp_path,
        language=language,
        cache=SourceCache(),
        now=NOW,
        get=get,
        clock=lambda: clock,
        geocodes=GEOCODES,
    )


# -- the terms ---------------------------------------------------------------------


def test_the_disclaimer_is_the_one_the_terms_require_word_for_word() -> None:
    assert meteoalarm.DISCLAIMER == (
        "Time delays between this website and the www.meteoalarm.org website are possible. "
        "For the most up-to-date awareness information as published by the participating "
        "National Meteorological and Hydrological Services, please refer to www.meteoalarm.org."
    )


def test_the_issue_time_is_shown_in_the_issuers_own_offset() -> None:
    assert (
        meteoalarm.issue_phrase("2026-11-28T09:39:33+01:00") == "November 28, 9:39 AM (UTC+01:00)"
    )
    assert meteoalarm.issue_phrase("") == "an unknown time"


def test_every_alert_names_its_national_service_the_issue_time_a_link_and_the_disclaimer(
    tmp_path: Path,
) -> None:
    [alert] = _alerts(tmp_path, _table())
    credit = alert.credit
    assert "GeoSphere Austria" in credit and "MeteoAlarm" in credit
    assert "Issued November 28, 9:39 AM (UTC+01:00)" in credit
    assert re.search(r"www\.meteoalarm\.org", credit) and meteoalarm.DISCLAIMER in credit


def test_the_credit_reaches_the_alert_details_beside_the_issuers_text(tmp_path: Path) -> None:
    from quill.ui.weather.center_text import _alert_detail_text

    [alert] = _alerts(tmp_path, _table())
    details = _alert_detail_text(alert)
    assert alert.description in details and meteoalarm.DISCLAIMER in details


def test_the_text_is_the_issuers_own_in_the_language_asked_for(tmp_path: Path) -> None:
    [german] = _alerts(tmp_path, _table(), language="de")
    assert german.event == "Kältewarnung"  # not given a kind word of ours
    assert german.description == "Es ist mit erhöhter Kältebelastung zu rechnen."
    [english] = _alerts(tmp_path / "e", _table(), language="en")
    assert english.event == "Coldwarning"
    assert english.description == "Enhanced cold stress must be expected."


def test_alert_choices_still_sort_a_german_warning_by_its_english_name(tmp_path: Path) -> None:
    [german] = _alerts(tmp_path, _table(), language="de")
    assert german.event_key == "Coldwarning"
    assert alert_rules.category_of(german.event_key) == "Heat and cold"
    assert alert_rules.kind_of(german.event_key) == "Warning"
    assert german.severity == "Moderate" and german.sender_name == "GeoSphere Austria"


# -- matching places to areas --------------------------------------------------------


def test_a_place_is_matched_to_the_area_that_contains_it(tmp_path: Path) -> None:
    areas = meteoalarm.areas_for_point(
        *LANDECK, data_dir=tmp_path, cache=SourceCache(), get=FakeGet({}), geocodes=GEOCODES
    )
    assert areas == [("AT706", "AT")]


def test_the_big_area_list_is_fetched_once_then_the_countrys_areas_are_kept(
    tmp_path: Path,
) -> None:
    import json

    big = response(json.dumps(GEOCODES).encode("utf-8"))
    get = FakeGet({meteoalarm.GEOCODES_URL: big})
    cache = SourceCache()
    meteoalarm.areas_for_point(*LANDECK, data_dir=tmp_path, cache=cache, get=get)
    assert len(get.calls) == 1 and (tmp_path / "meteoalarm" / "AT.json").exists()
    # A second place in Austria, never seen before, needs no download at all.
    nearby = (47.15, 10.58)
    again = meteoalarm.areas_for_point(*nearby, data_dir=tmp_path, cache=SourceCache(), get=get)
    assert again == [("AT706", "AT")] and len(get.calls) == 1


def test_a_place_in_no_area_is_found_out_once_and_remembered(tmp_path: Path) -> None:
    cache = SourceCache()
    london = (51.5, -0.12)
    assert (
        meteoalarm.areas_for_point(
            *london, data_dir=tmp_path, cache=cache, get=FakeGet({}), geocodes=GEOCODES
        )
        == []
    )
    # Remembered: asking again does not need the list.
    assert (
        meteoalarm.areas_for_point(*london, data_dir=tmp_path, cache=cache, get=FakeGet({})) == []
    )
    with pytest.raises(meteoalarm.NoAreas):
        meteoalarm.active_alerts(*london, data_dir=tmp_path, cache=cache, get=FakeGet({}))


def test_an_area_list_that_cannot_be_had_is_an_error_not_no_area(tmp_path: Path) -> None:
    down = FakeGet({"https://": urllib.error.URLError("offline")})
    with pytest.raises(meteoalarm.MeteoAlarmError):
        meteoalarm.areas_for_point(*LANDECK, data_dir=tmp_path, cache=SourceCache(), get=down)


# -- the feed, the cache and what is left out ------------------------------------------


def test_only_active_alerts_for_the_places_own_areas_are_shown(tmp_path: Path) -> None:
    rows = meteoalarm.entries_from_atom(load_bytes("meteoalarm_atom_austria.xml"))
    assert len(rows) > 1 and {r["code"] for r in rows} > {"AT706"}
    assert [a.area_description for a in _alerts(tmp_path, _table())] == ["Landeck"]
    later = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    assert (
        meteoalarm.active_alerts(
            *LANDECK,
            data_dir=tmp_path,
            cache=SourceCache(),
            now=later,
            get=_table(),
            geocodes=GEOCODES,
            clock=lambda: 1.0,
        )
        == []
    )


def test_the_country_feed_is_asked_for_once_inside_four_minutes_and_each_text_once(
    tmp_path: Path,
) -> None:
    get = _table()
    cache = SourceCache()

    def run(at: float) -> None:
        meteoalarm.active_alerts(
            *LANDECK,
            data_dir=tmp_path,
            cache=cache,
            now=NOW,
            get=get,
            clock=lambda: at,
            geocodes=GEOCODES,
        )

    run(1000.0)
    run(1100.0)  # under four minutes later: shared with the first
    assert get.calls.count(FEED) == 1
    run(1000.0 + 5 * 60)  # five minutes later: asked again
    assert get.calls.count(FEED) == 2
    assert get.calls.count(CAP) == 1, "a warning's full text never changes, so once"


def test_a_warning_whose_full_text_cannot_be_had_is_still_told(tmp_path: Path) -> None:
    throttled = urllib.error.HTTPError(CAP, 429, "slow", {}, None)  # type: ignore[arg-type]
    [alert] = _alerts(tmp_path, _table(throttled))
    assert alert.area_description == "Landeck" and alert.severity == "Moderate"
    assert meteoalarm.DISCLAIMER in alert.credit


def test_a_feed_that_cannot_be_reached_is_an_error_naming_the_service(tmp_path: Path) -> None:
    down = FakeGet({"https://feeds.meteoalarm.org/": urllib.error.URLError("offline")})
    with pytest.raises(alert_sources.AlertSourceError) as caught:
        alert_sources.fetch_alerts(
            *LANDECK,
            data_dir=tmp_path,
            cache=SourceCache(),
            health=source_health.SourceHealth(),
            fetchers={
                "meteoalarm": lambda: meteoalarm.active_alerts(
                    *LANDECK, data_dir=tmp_path, cache=SourceCache(), get=down, geocodes=GEOCODES
                )
            },
        )
    assert caught.value.service_name == "MeteoAlarm"


# -- the pipeline --------------------------------------------------------------------------


def test_europe_asks_meteoalarm_and_norway_keeps_its_own_service() -> None:
    assert coverage.alert_sources_for(*LANDECK) == ["meteoalarm"]
    assert coverage.alert_sources_for(60.39, 5.32) == ["metno"]
    assert coverage.alert_sources_for(47.61, -122.33) == ["nws"]


def test_a_place_in_europe_but_in_no_area_is_silent_then_told_it_is_uncovered(
    tmp_path: Path,
) -> None:
    from quill.core.weather import source_cache

    place = (51.4123, -0.1234)  # in Europe's box, in no MeteoAlarm area
    assert alert_sources.coverage_note(*place, data_dir=tmp_path) == "", "not yet known"
    source_cache.shared(tmp_path).put(f"meteoalarm:areas:{place[0]:.3f},{place[1]:.3f}", [])

    def no_areas() -> list:
        raise alert_sources._NotCovered

    assert (
        alert_sources.fetch_alerts(*place, cache=SourceCache(), fetchers={"meteoalarm": no_areas})
        == []
    )
    assert "not the same as no alerts" in alert_sources.coverage_note(*place, data_dir=tmp_path)
    assert alert_sources.coverage_note(*LANDECK, data_dir=tmp_path) == ""


def test_the_status_report_never_claims_real_time_and_says_when_checks_happen() -> None:
    health = source_health.SourceHealth()
    health.record_success("meteoalarm", *LANDECK, [], now=100.0)
    text = "\n".join(health.status_lines([("Landeck", *LANDECK)], now=200.0))
    assert "every 5 minutes while Quill Weather is running" in text
    assert "real-time" not in text.lower() and "real time" not in text.lower()


def test_a_watched_european_place_makes_the_watch_check_every_five_minutes() -> None:
    from quill.ui.main_frame_weather_sources import WeatherSourcesMixin as WeatherMixin

    here = SimpleNamespace(
        _weather_monitor_locations=[SimpleNamespace(latitude=LANDECK[0], longitude=LANDECK[1])]
    )
    assert WeatherMixin._weather_watches_meteoalarm_place(here) is True
    elsewhere = SimpleNamespace(
        _weather_monitor_locations=[SimpleNamespace(latitude=47.61, longitude=-122.33)]
    )
    assert WeatherMixin._weather_watches_meteoalarm_place(elsewhere) is False
    assert meteoalarm.POLL_SECONDS == 300


def test_the_poll_is_never_slower_than_five_minutes_while_a_european_place_is_watched() -> None:
    from quill.core.weather.monitor import MonitorConfig
    from quill.ui.main_frame_weather_sources import WeatherSourcesMixin

    config = MonitorConfig(interval_minutes=30).normalized()
    europe = SimpleNamespace(
        _weather_monitor_locations=[SimpleNamespace(latitude=LANDECK[0], longitude=LANDECK[1])],
        _weather_watches_meteoalarm_place=lambda: True,
    )
    home = SimpleNamespace(_weather_watches_meteoalarm_place=lambda: False)
    assert WeatherSourcesMixin._weather_poll_seconds(europe, config, False) == 300
    assert WeatherSourcesMixin._weather_poll_seconds(home, config, False) == 30 * 60
