"""Regional alert browsing keeps coverage and failures visible."""

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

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
