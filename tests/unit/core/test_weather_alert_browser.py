"""Regional alert browsing keeps coverage and failures visible."""

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from quill.core.net_read import ReplyTooLarge
from quill.core.weather import alert_browser as browser
from quill.core.weather import coverage, geocoding
from quill.core.weather.models import WeatherAlert
from quill.core.weather.settings import WeatherSettings, load_settings, save_settings


def _warning(identifier="a", *, event="Flood Warning", ends="2999-01-01T00:00:00Z"):
    return {
        "properties": {
            "id": identifier,
            "event": event,
            "severity": "Severe",
            "urgency": "Immediate",
            "description": "Official description.",
            "instruction": "Official instructions.",
            "areaDesc": "Pima, Arizona",
            "ends": ends,
        }
    }


def test_nws_browser_follows_pages_and_retains_the_issued_instructions() -> None:
    calls = []
    second = "https://api.weather.gov/alerts?active=true&cursor=next"

    def get(url):
        calls.append(url)
        if url == second:
            return {"features": [_warning("a"), _warning("b", event="Heat Advisory")]}
        return {
            "features": [_warning("a"), _warning("ended", ends="2000-01-01T00:00:00Z")],
            "pagination": {"next": second},
        }

    result = browser.regional(browser.NWS, "az", get=get)
    assert parse_qs(urlsplit(calls[0]).query) == {"status": ["actual"], "area": ["AZ"]}
    assert calls[1:] == [second]
    assert [alert.id for alert in result.alerts] == ["a", "b"]
    assert result.alerts[0].instruction == "Official instructions."
    assert not result.problem


def test_page_failure_keeps_results_and_cross_origin_link_is_never_fetched() -> None:
    calls = []

    def get(url):
        calls.append(url)
        return {
            "features": [_warning()],
            "pagination": {"next": "https://example.net/alerts"},
        }

    result = browser.regional(browser.NWS, "", get=get)
    assert len(calls) == 1
    assert len(result.alerts) == 1
    assert "Some alert pages" in result.problem


def test_empty_and_malformed_nws_replies_are_distinct() -> None:
    assert not browser.regional(browser.NWS, "", get=lambda _url: {"features": []}).problem
    assert browser.regional(browser.NWS, "", get=lambda _url: {}).problem
    assert browser.regional(browser.NWS, "", get=lambda _url: {"features": [{}]}).problem


def test_oversized_nationwide_alerts_split_by_severity_then_land_and_marine() -> None:
    calls = []
    shared = _warning("shared")
    shared["properties"]["sent"] = "2026-12-22T01:00:00Z"

    def get(url):
        query = parse_qs(urlsplit(url).query)
        severity = query.get("severity", [""])[0]
        region = query.get("region_type", [""])[0]
        calls.append((severity, region))
        assert query["status"] == ["actual"]
        if not severity or (severity == "Severe" and not region):
            raise ReplyTooLarge(32 * 1024 * 1024)
        if severity == "Severe":
            return {"features": [shared, _warning(region)]}
        return {"features": [_warning(severity), _warning("expired", ends="2000-01-01T00:00:00Z")]}

    result = browser.regional(browser.NWS, "", get=get)
    assert calls == [
        ("", ""),
        ("Extreme", ""),
        ("Severe", ""),
        ("Severe", "land"),
        ("Severe", "marine"),
        ("Moderate", ""),
        ("Minor", ""),
        ("Unknown", ""),
    ]
    assert {alert.id for alert in result.alerts} == {
        "Extreme",
        "shared",
        "land",
        "marine",
        "Moderate",
        "Minor",
        "Unknown",
    }
    assert len(result.alerts) == 7
    original = next(alert for alert in result.alerts if alert.id == "shared")
    assert original.sent == "2026-12-22T01:00:00Z"
    assert original.description == "Official description."
    assert original.instruction == "Official instructions."
    assert not result.problem


def test_oversized_state_retries_by_severity_and_retains_partial_results() -> None:
    calls = []

    def get(url):
        query = parse_qs(urlsplit(url).query)
        severity = query.get("severity", [""])[0]
        calls.append(severity)
        assert query["area"] == ["AZ"] and "region_type" not in query
        if severity in ("", "Severe"):
            raise ReplyTooLarge(32 * 1024 * 1024)
        if severity == "Minor":
            raise TimeoutError
        return {"features": [_warning("valid")] if severity == "Moderate" else []}

    result = browser.regional(browser.NWS, "az", get=get)
    assert calls == ["", "Extreme", "Severe", "Moderate", "Minor", "Unknown"]
    assert [alert.id for alert in result.alerts] == ["valid"]
    assert "Severe: The alert response was too large" in result.problem
    assert "Minor: The alert feed could not be checked" in result.problem


def test_terminal_oversize_stays_explicit_and_keeps_successful_pages() -> None:
    def get(url):
        query = parse_qs(urlsplit(url).query)
        severity = query.get("severity", [""])[0]
        region = query.get("region_type", [""])[0]
        if query.get("cursor") or not severity or severity == "Extreme":
            if region == "land":
                return {"features": []}
            raise ReplyTooLarge(32 * 1024 * 1024)
        if severity == "Severe" and not region:
            return {"features": [_warning()], "pagination": {"next": "?cursor=oversize"}}
        return {"features": []}

    result = browser.regional(browser.NWS, "", get=get)
    assert [alert.id for alert in result.alerts] == ["a"]
    assert result.problem == "Extreme marine: The alert response was too large to read."


def test_failed_nws_lookup_does_not_retry_or_report_an_empty_success() -> None:
    calls = []

    def get(url):
        calls.append(url)
        raise TimeoutError

    result = browser.regional(browser.NWS, "", get=get)
    assert len(calls) == 1
    assert not result.alerts and result.problem


@pytest.mark.parametrize("limit", ["_NWS_ALERT_LIMIT", "_NWS_TEXT_LIMIT"])
def test_nws_alert_output_limits_keep_the_available_results(monkeypatch, limit) -> None:
    monkeypatch.setattr(browser, limit, 1 if limit == "_NWS_ALERT_LIMIT" else 120)
    result = browser.regional(
        browser.NWS, "", get=lambda _url: {"features": [_warning("a"), _warning("b")]}
    )
    assert [alert.id for alert in result.alerts] == ["a"]
    assert "display limit" in result.problem


def test_nws_request_limit_applies_across_split_groups(monkeypatch) -> None:
    monkeypatch.setattr(browser, "_NWS_REQUEST_LIMIT", 3)
    calls = []

    def get(url):
        calls.append(url)
        if len(calls) == 1:
            raise ReplyTooLarge(32 * 1024 * 1024)
        return {"features": [_warning(str(len(calls)))]}

    result = browser.regional(browser.NWS, "", get=get)
    assert len(calls) == 3
    assert [alert.id for alert in result.alerts] == ["2", "3"]
    assert "request or time limit" in result.problem


def test_nws_page_limit_is_explicit(monkeypatch) -> None:
    monkeypatch.setattr(browser, "PAGE_LIMIT", 1)
    result = browser.regional(
        browser.NWS,
        "",
        get=lambda _url: {"features": [_warning()], "pagination": {"next": "?cursor=next"}},
    )
    assert [alert.id for alert in result.alerts] == ["a"]
    assert "more pages" in result.problem


def test_nws_retries_stop_when_the_time_budget_is_used(monkeypatch) -> None:
    now = 0
    monkeypatch.setattr(browser, "monotonic", lambda: now)

    def get(_url):
        nonlocal now
        now = browser._NWS_TIME_LIMIT
        raise ReplyTooLarge(32 * 1024 * 1024)

    result = browser.regional(browser.NWS, "", get=get)
    assert not result.alerts
    assert "request or time limit" in result.problem


def test_canada_browser_does_not_require_a_point_or_drop_french_text(monkeypatch) -> None:
    monkeypatch.setattr(coverage, "preferred_language", lambda _lang: "fr")
    reply = {
        "features": [
            {
                "id": "ca",
                "properties": {
                    "alert_name_en": "Snowfall warning",
                    "alert_name_fr": "Avertissement de neige",
                    "alert_text_fr": "Texte original.",
                    "province": "QC",
                    "expiration_datetime": "2999-01-01T00:00:00Z",
                },
            }
        ]
    }
    result = browser.regional(browser.CANADA, "", get=lambda _url: reply)
    assert result.area == "Canada"
    assert result.alerts[0].description == "Texte original."


def test_meteoalarm_country_scope_loads_summaries_and_preserves_the_full_alert_link(
    monkeypatch, tmp_path
) -> None:
    from quill.core.weather import meteoalarm

    row = {"code": "AT001", "event": "Rain", "cap": f"{meteoalarm.CAP_BASE}rain.xml"}
    monkeypatch.setattr(meteoalarm, "_feed", lambda *args: [row, {**row, "status": "Test"}])
    result = browser.europe("AT", "Austria", tmp_path)
    assert len(result.alerts) == 1
    assert result.detail_rows[result.alerts[0].id]["cap"] == row["cap"]


def test_unsupported_place_and_partial_provider_results_are_distinct(monkeypatch, tmp_path) -> None:
    unsupported = geocoding.GeocodeResult(-33.86, 151.21, "Sydney", "", "Sydney")
    result = browser.for_place(unsupported, tmp_path)
    assert not result.alerts and "does not have a weather alert service" in result.problem

    def partial(*args, on_partial=None, **kwargs):
        on_partial(["Provider A"])
        return [WeatherAlert("x", "Wind Warning")]

    monkeypatch.setattr(browser.alert_sources, "fetch_alerts", partial)
    supported = geocoding.GeocodeResult(32.22, -110.97, "Tucson", "AZ", "Tucson")
    result = browser.for_place(supported, tmp_path)
    assert result.alerts[0].event == "Wind Warning"
    assert "Provider A" in result.problem


def test_hazard_and_area_filter_and_digest_are_independent_of_saved_alert_choices() -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    alerts = [
        WeatherAlert("a", "Flood Warning", severity="Severe", area_description="Pima, AZ"),
        WeatherAlert("b", "Flood Warning", severity="Moderate", area_description="Pinal, AZ"),
    ]
    assert browser.filtered(alerts, "flood pima", "Severe", now=now) == alerts[:1]
    digest = browser.hazard_digest(alerts, now=now)
    assert digest == "Flood Warning. 2 alerts. 2 affected area listings."


def test_defaults_are_persisted_without_changing_monitor_filters(tmp_path) -> None:
    save_settings(
        tmp_path,
        WeatherSettings(
            alert_browser_severity="Extreme",
            alert_browser_hazard="Flood Warning",
            alert_browser_filter="Pima",
            alert_severity_floor="all",
            muted_events=["wind"],
        ),
    )
    settings = load_settings(tmp_path)
    assert settings.alert_browser_severity == "Extreme"
    assert settings.alert_browser_hazard == "Flood Warning"
    assert settings.alert_browser_filter == "Pima"
    assert settings.alert_severity_floor == "all" and settings.muted_events == ["wind"]


def test_browser_hazard_family_uses_the_english_key_of_a_translated_alert() -> None:
    alert = WeatherAlert("a", "Avertissement de neige", event_key="Snowfall Warning")
    alerts = [alert, WeatherAlert("b", "Flood Warning")]
    category = "Category: Winter weather"
    assert category in browser.hazard_options(alerts)
    assert browser.filtered(alerts, "", hazard=category) == [alert]
    assert browser.filtered(alerts, "winter") == [alert]


def test_norway_browses_one_national_index_before_fetching_any_full_alerts() -> None:
    from quill.core.weather import met_no
    from quill.core.weather._http import HttpResponse
    from quill.core.weather.source_cache import SourceCache

    calls = []
    now = 1_800_000_000.0

    def get(url, *, accept):
        calls.append(url)
        return HttpResponse(
            200,
            b"""<rss><channel><item>
            <guid>norway-1</guid><title>Wind, yellow warning</title>
            <link>https://api.met.no/weatherapi/metalerts/2.0/cap/norway-1</link>
            </item></channel></rss>""",
            {},
        )

    cache = SourceCache(clock=lambda: now)
    alerts, details, checked = met_no.country_summaries(cache, get=get, clock=lambda: now)
    again, _, again_checked = met_no.country_summaries(cache, get=get, clock=lambda: now)
    assert calls == ["https://api.met.no/weatherapi/metalerts/2.0/current.rss"]
    assert alerts == again
    assert checked == again_checked == now
    assert details["norway-1"]["link"].endswith("/norway-1")
