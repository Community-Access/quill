"""Environment Canada and MET Norway alerts, from recorded real responses."""

from __future__ import annotations

import urllib.error
from datetime import UTC, datetime

import pytest

from quill.core.weather import alert_rules, eccc, met_no
from quill.core.weather.source_cache import SourceCache
from tests.unit.core.weather_source_fixtures import (
    FakeGet,
    load_bytes,
    load_json,
    response,
)

NOW = datetime(2026, 11, 28, 18, 30, tzinfo=UTC)
KITIMAT = (54.019, -129.037)  # inside the recorded fog advisory
GREEN_BAY = (49.573, -57.298)  # inside the recorded snowfall warning
QUEENS_COAST = (43.9017, -65.0035)  # inside a coastal flooding statement that has ended


def _snowfall_feature() -> dict:
    data = load_json("eccc_alerts.json")
    return next(f for f in data["features"] if f["properties"]["alert_short_name_en"] == "Snowfall")


def test_eccc_alerts_for_a_point_in_an_area_are_mapped_into_the_one_alert_model() -> None:
    data = load_json("eccc_alerts.json")
    [alert] = eccc.alerts_from_json(data, *GREEN_BAY, now=NOW)
    assert alert.event == "Snowfall Warning"
    assert alert.event_key == "Snowfall Warning"
    assert alert.severity == "Moderate"  # yellow colour, moderate impact
    assert alert.certainty == "Likely"  # confidence High
    assert alert.sender_name == "Environment Canada"
    assert "Green Bay - White Bay" in alert.area_description
    assert alert_rules.category_of(alert.event_key) == "Winter weather"
    assert alert_rules.kind_of(alert.event_key) == "Warning"


def test_eccc_text_is_passed_through_exactly_as_issued() -> None:
    data = load_json("eccc_alerts.json")
    [alert] = eccc.alerts_from_json(data, *GREEN_BAY, now=NOW)
    assert alert.description == _snowfall_feature()["properties"]["alert_text_en"]


def test_the_french_path_reads_french_names_and_text_but_sorts_by_the_english_name() -> None:
    data = load_json("eccc_alerts.json")
    [alert] = eccc.alerts_from_json(data, *GREEN_BAY, now=NOW, language="fr")
    assert alert.event.lower().startswith("avertissement")
    assert alert.event_key == "Snowfall Warning"
    assert alert.description == _snowfall_feature()["properties"]["alert_text_fr"]
    assert alert_rules.kind_of(alert.event_key) == "Warning"


def test_an_alert_that_has_ended_or_expired_is_not_shown() -> None:
    data = load_json("eccc_alerts.json")
    assert eccc.alerts_from_json(data, *QUEENS_COAST, now=NOW) == []  # status: ended
    later = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)
    assert eccc.alerts_from_json(data, *KITIMAT, now=later) == []  # past its expiry


def test_a_point_outside_every_area_gets_nothing_from_the_service() -> None:
    assert eccc.alerts_from_json(load_json("eccc_alerts.json"), 49.28, -123.12, now=NOW) == []


@pytest.mark.parametrize(
    ("props", "expected"),
    [
        ({"risk_colour_en": "red", "impact_en": "Moderate"}, "Extreme"),
        ({"risk_colour_en": "orange"}, "Severe"),
        ({"risk_colour_en": "yellow", "impact_en": "High"}, "Severe"),  # impact only raises
        ({"risk_colour_en": "yellow", "impact_en": "Minor"}, "Moderate"),
        ({"alert_type": "warning"}, "Severe"),
        ({"alert_type": "statement"}, "Minor"),
        ({}, "Minor"),
    ],
)
def test_severity_comes_from_colour_and_impact_never_a_score(
    props: dict[str, str], expected: str
) -> None:
    assert eccc.severity_of(props) == expected


def test_eccc_is_asked_once_a_minute() -> None:
    cache = SourceCache()
    get = FakeGet({"https://api.weather.gc.ca/": load_json("eccc_alerts.json")})
    first = eccc.active_alerts(*KITIMAT, cache=cache, now=NOW, get=get)
    second = eccc.active_alerts(*KITIMAT, cache=cache, now=NOW, get=get)
    assert [a.id for a in first] == [a.id for a in second] and first
    assert len(get.calls) == 1
    assert "bbox=" in get.calls[0]
    assert "datetime" not in get.calls[0], "the collection has no datetime filter"


def test_a_failure_is_an_error_never_an_empty_list() -> None:
    down = FakeGet({"https://api.weather.gc.ca/": urllib.error.URLError("offline")})
    with pytest.raises(eccc.EcccError):
        eccc.active_alerts(*KITIMAT, cache=SourceCache(), now=NOW, get=down)
    garbled = FakeGet({"https://": ["not an object"]})
    with pytest.raises(eccc.EcccError):
        eccc.active_alerts(*KITIMAT, cache=SourceCache(), now=NOW, get=garbled)


# -- MET Norway --------------------------------------------------------------------

BERGEN = (60.39, 5.32)
CAP_BASE = "https://api.met.no/weatherapi/metalerts/2.0/test_all?cap="
LINK = CAP_BASE + "2.49.0.1.578.0.20261120115155.086"
LIVE_NOW = datetime(2026, 11, 20, 13, 0, tzinfo=UTC)


def _actual_cap() -> bytes:
    return load_bytes("metalerts_cap_test.xml").replace(
        b"<status>Test</status>", b"<status>Actual</status>"
    )


def _table(cap_answer: object) -> dict[str, object]:
    return {
        met_no._BASE + "current": response(load_bytes("metalerts_rss_test.xml")),
        CAP_BASE: cap_answer,
    }


def _at(clock: list[float]):  # noqa: ANN202
    return lambda: clock[0]


def test_met_norway_feed_lists_the_alerts_with_their_cap_links() -> None:
    items = met_no.items_from_rss(load_bytes("metalerts_rss_test.xml"))
    assert len(items) == 2 and items[0]["link"] == LINK
    assert "Kraftige vindkast" in items[0]["title"]


def test_met_norway_alerts_become_the_same_alerts_and_use_the_users_language() -> None:
    cache = SourceCache()
    get = FakeGet(_table(response(_actual_cap())))
    clock = [1000.0]
    norwegian = met_no.active_alerts(
        *BERGEN, language="no", cache=cache, now=LIVE_NOW, get=get, clock=_at(clock)
    )
    first = norwegian[0]
    assert first.event.startswith("Vindkast") and first.event_key == "Wind gusts Advisory"
    assert first.severity == "Moderate" and first.sender_name == "MET Norway"
    english = met_no.active_alerts(
        *BERGEN, language="en", cache=cache, now=LIVE_NOW, get=get, clock=_at(clock)
    )
    assert english[0].event == "Wind gusts Advisory"


def test_each_cap_file_is_fetched_once_and_the_feed_is_not_polled_inside_ten_minutes() -> None:
    cache = SourceCache()
    get = FakeGet(_table(response(_actual_cap())))
    clock = [1000.0]
    for _ in range(3):
        met_no.active_alerts(*BERGEN, cache=cache, now=LIVE_NOW, get=get, clock=_at(clock))
        clock[0] += 120  # two minutes later
    assert len([c for c in get.calls if "current?" in c]) == 1, "no repeat inside ten minutes"
    first_cap_calls = len([c for c in get.calls if "cap=" in c])
    clock[0] = 1000.0 + 11 * 60
    met_no.active_alerts(*BERGEN, cache=cache, now=LIVE_NOW, get=get, clock=_at(clock))
    assert len([c for c in get.calls if "current?" in c]) == 2, "polled again after ten minutes"
    assert len([c for c in get.calls if "cap=" in c]) == first_cap_calls, "a CAP is fetched once"


def test_the_feed_replys_expires_header_can_only_lengthen_the_wait() -> None:
    start = datetime(2026, 11, 28, 18, 0, tzinfo=UTC).timestamp()
    later = response(b"", Expires="Sat, 28 Nov 2026 19:00:00 GMT")
    assert met_no._expires_epoch(later, start) == start + 3600
    soon = response(b"", Expires="Sat, 28 Nov 2026 18:01:00 GMT")
    assert met_no._expires_epoch(soon, start) == start + met_no.MIN_POLL_SECONDS


def test_an_alert_whose_cap_cannot_be_read_is_still_told_from_the_feed() -> None:
    throttled = urllib.error.HTTPError(LINK, 429, "slow down", {}, None)  # type: ignore[arg-type]
    get = FakeGet(_table(throttled))
    alerts = met_no.active_alerts(
        *BERGEN, cache=SourceCache(), now=LIVE_NOW, get=get, clock=lambda: 1.0
    )
    assert alerts, "a throttled CAP file must never turn an alert into silence"
    assert "Kraftige vindkast" in alerts[0].headline


def test_test_alerts_from_the_feed_are_never_shown_as_real() -> None:
    get = FakeGet(_table(response(load_bytes("metalerts_cap_test.xml"))))
    alerts = met_no.active_alerts(
        *BERGEN, cache=SourceCache(), now=LIVE_NOW, get=get, clock=lambda: 1.0
    )
    assert alerts == []


def test_a_cap_link_pointing_elsewhere_is_never_followed() -> None:
    items = [
        {
            "id": "x",
            "link": "https://evil.example/cap.xml",
            "title": "Alert, here",
            "description": "",
        }
    ]
    get = FakeGet({})
    [alert] = met_no.alerts_from_items(items, SourceCache(), now=LIVE_NOW, get=get)
    assert get.calls == [] and alert.id == "x"


def test_the_feed_url_truncates_coordinates_to_four_decimals() -> None:
    assert met_no.feed_url(60.391234567, 5.329876543).endswith("lat=60.3912&lon=5.3299")


def test_a_feed_that_cannot_be_reached_or_read_is_an_error() -> None:
    down = FakeGet({"https://api.met.no/": urllib.error.URLError("offline")})
    with pytest.raises(met_no.MetNoError):
        met_no.active_alerts(*BERGEN, cache=SourceCache(), get=down)
    with pytest.raises(met_no.MetNoError):
        met_no.items_from_rss(b"<<<not xml")
