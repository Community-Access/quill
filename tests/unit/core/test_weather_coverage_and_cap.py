"""Coverage routing and the general CAP reader (Quill Weather 2.3.0)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from quill.core.weather import cap, coverage
from tests.unit.core.weather_source_fixtures import load_bytes

NOW = datetime(2026, 11, 20, 13, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("name", "lat", "lon", "expected"),
    [
        ("Seattle", 47.61, -122.33, ["nws"]),
        ("Honolulu", 21.31, -157.86, ["nws"]),
        ("Vancouver", 49.28, -123.12, ["nws", "eccc"]),  # the US asks and says "not mine"
        ("Calgary", 51.05, -114.07, ["eccc"]),
        ("Halifax", 44.65, -63.57, ["eccc"]),
        ("Bergen", 60.39, 5.32, ["metno"]),
        ("Tromso", 69.65, 18.96, ["metno"]),
        ("Longyearbyen", 78.22, 15.63, ["metno"]),
        ("Stockholm", 59.33, 18.07, ["meteoalarm"]),  # asked once, then remembered as no area
        ("Vienna", 48.21, 16.37, ["meteoalarm"]),
        ("Sydney", -33.87, 151.21, []),
    ],
)
def test_each_place_is_asked_only_the_services_that_cover_it(
    name: str, lat: float, lon: float, expected: list[str]
) -> None:
    assert coverage.alert_sources_for(lat, lon) == expected, name


def test_a_place_no_service_covers_is_said_to_be_uncovered_not_clear() -> None:
    assert not coverage.has_alert_coverage(-33.87, 151.21)
    assert "not the same as no alerts" in coverage.no_alert_coverage_sentence()


def test_the_united_states_does_not_include_canadian_cities_near_the_border() -> None:
    assert coverage.in_united_states(47.61, -122.33)
    assert not coverage.in_united_states(49.28, -123.12)
    assert not coverage.in_united_states(43.65, -79.38)  # Toronto


@pytest.mark.parametrize(
    ("setting", "expected"),
    [("fr-CA", "fr"), ("fr_FR", "fr"), ("nb-NO", "no"), ("en-US", "en"), ("de-DE", "en")],
)
def test_preferred_language_is_french_norwegian_or_english(setting: str, expected: str) -> None:
    assert coverage.preferred_language(setting) == expected


def test_every_licence_attribution_is_present() -> None:
    text = " ".join(coverage.ATTRIBUTIONS)
    assert "Environment and Climate Change Canada" in text
    assert "Data Server End-use Licence" in text
    assert "MET Norway" in text and "Creative Commons 4.0 BY" in text
    assert "Open-Meteo" in text


# -- CAP ---------------------------------------------------------------------------


def test_a_real_met_norway_cap_message_is_read_in_both_languages() -> None:
    message = cap.parse_cap(load_bytes("metalerts_cap_test.xml"))
    assert message.identifier == "2.49.0.1.578.0.20261120115155.086"
    assert [i.language for i in message.infos] == ["no", "en-GB"]
    english = cap.pick_info(message, ("en",))
    norwegian = cap.pick_info(message, ("no",))
    assert english is not None and norwegian is not None
    assert english.event == "Wind gusts" and norwegian.event == "Vindkast"
    assert english.parameters["awareness_level"] == "2; yellow; Moderate"
    assert english.areas[0].rings, "the polygon is kept for point tests"


def test_test_messages_are_never_live_alerts() -> None:
    message = cap.parse_cap(load_bytes("metalerts_cap_test.xml"))
    info = message.infos[1]
    assert message.status == "Test"
    assert not cap.is_live(message, info, NOW)
    message.status = "Actual"
    assert cap.is_live(message, info, NOW)


def test_expired_and_cancelled_messages_are_not_live() -> None:
    message = cap.parse_cap(load_bytes("metalerts_cap_test.xml"))
    message.status = "Actual"
    info = message.infos[1]
    assert not cap.is_live(message, info, datetime(2026, 11, 20, 15, 0, tzinfo=UTC))
    message.msg_type = "Cancel"
    assert not cap.is_live(message, info, NOW)


def test_cap_becomes_the_alert_the_rest_of_the_app_already_understands() -> None:
    message = cap.parse_cap(load_bytes("metalerts_cap_test.xml"))
    english, norwegian = message.infos[1], message.infos[0]
    alert = cap.cap_to_alert(message, norwegian, english, sender="MET Norway")
    assert alert.event == "Vindkast Advisory" or alert.event.startswith("Vindkast")
    assert alert.event_key == "Wind gusts Advisory"
    assert alert.severity == "Moderate" and alert.sender_name == "MET Norway"
    from quill.core.weather import alert_rules

    assert alert_rules.category_of(alert.event_key) == "Wind"
    assert alert_rules.kind_of(alert.event_key) == "Advisory"


def test_a_severe_alert_is_never_called_less_than_a_warning() -> None:
    info = cap.CapInfo(event="Flooding", severity="Severe", response_types=["Monitor"])
    assert cap.kind_word(info) == "Warning"
    assert cap.event_name(info) == "Flooding Warning"


def test_xml_that_tries_entity_expansion_is_refused() -> None:
    hostile = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "boom">]><alert>&x;</alert>'
    with pytest.raises(ValueError):
        cap.parse_cap(hostile)


def test_something_that_is_not_cap_is_refused() -> None:
    with pytest.raises(ValueError):
        cap.parse_cap(b"<rss></rss>")
    with pytest.raises(ValueError):
        cap.parse_cap(b"not xml at all")
