"""Reviewed egress for the keyless Weather sources (Quill Weather 3.0.0).

Split out of ``network_egress_entries`` under GATE-11 (extract, never rebaseline).
The shared Weather chokepoint ``http_json`` keeps its entry there; the raw-reply
twin ``http_get`` and the services reached through it are reviewed here.
"""

from __future__ import annotations

WEATHER_SOURCES_EGRESS: dict[str, str] = {
    "core/weather/_http.py::http_get": (
        "The raw-reply sibling of http_json in the same Weather chokepoint: HTTPS "
        "only, verified TLS, the project's identifying User-Agent exactly as "
        "http_client.user_agent builds it, a bounded timeout. It reaches the keyless "
        "alert and data services Quill Weather asks only about places they cover: "
        "MET Norway's MetAlerts RSS feed and CAP files at api.met.no (met_no.py: an "
        "alert feed no more often than every ten minutes, each CAP file once, "
        "coordinates cut to four decimals), and, through http_json, Environment "
        "Canada's weather-alerts API at api.weather.gc.ca (eccc.py), the National "
        "MeteoAlarm's per-country ATOM feeds and warning texts at feeds.meteoalarm.org "
        "(meteoalarm.py: a feed no more often than every five minutes while a European place "
        "is watched, each warning's text once) and, once, the MeteoAlarm area list from "
        "gitlab.com/meteoalarm-pm-group (about 30 MB, only when a European place is first "
        "checked), the National Weather Service's station readings and forecast discussion "
        "products "
        "(nws_extra.py), the Storm Prediction Center's severe storm outlook at "
        "www.spc.noaa.gov and the National Hurricane Center's active storms at "
        "www.nhc.noaa.gov (severe_outlook.py), and Open-Meteo's UV index and "
        "archive services (open_meteo_extra.py, through open_meteo_limits). Every "
        "answer is remembered (source_cache.py) so a service is not asked again "
        "before its terms allow. Reached by the Weather Guardian watch, Weather Now "
        "and the Weather menu's own commands; disabled in Safe Mode through "
        "nws.refuse_in_safe_mode in alert_sources.fetch_alerts and the Weather "
        "commands' Safe Mode check. No key or credential is ever sent."
    ),
}
