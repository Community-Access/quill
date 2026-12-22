"""QUILL Weather settings -- a rich, persisted preferences model (PRD 13).

Text-only 2.1.0 scope, but deliberately broad so the Settings surface feels
complete: units, what Weather Now shows and in what order, how many forecast
periods, the alert severity floor and event filters, the refresh cadence
(never below the NWS 30-second alert-poll floor), and the Quick Weather line's
composition. Speech-only fields (voices, earcons, interruption) are out of
scope until the speech phase and are intentionally absent rather than stubbed.

wx-free, strict-typed, JSON-persisted atomically.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path

from quill.core.settings_portable import (
    PortabilityReport,
    portable_export,
    portable_import,
)

_STORE_NAME = "weather_settings.json"

TEMPERATURE_UNITS = ("F", "C")
WIND_UNITS = ("mph", "km/h", "kts", "m/s")
#: NWS asks for no more than one alert poll per 30 s (PRD 10.2); the UI floor.
MIN_REFRESH_MINUTES = 1
#: Severity floor options, least-to-most severe. "" (Unknown) is the lowest.
SEVERITY_FLOOR = ("all", "Minor", "Moderate", "Severe", "Extreme")
#: What Quill Weather shows when it starts: the weather report on its home
#: screen, the Weather Center (lists), or nothing (it stays in the tray).
STARTUP_VIEWS = ("report", "center", "tray")
#: How the home report is written: whole sentences (the default), or compact --
#: a heading line for each section and one "Label: value" line per figure, which
#: fits a 40-cell braille display in a pan or two (Weather 3.0.1).
REPORT_STYLES = ("sentences", "compact")


def _default_sections() -> list[str]:
    return ["alerts", "current", "forecast"]


@dataclass(slots=True)
class WeatherSettings:
    # -- units (PRD 11.5) --
    temperature_unit: str = "F"
    wind_unit: str = "mph"
    #: True once the user has picked a wind unit. Until then the unit follows the
    #: country of the first place saved (country_units.py); after, never.
    wind_unit_chosen: bool = False

    # -- Weather Now layout --
    #: Section order/visibility; a section absent from the list is hidden.
    section_order: list[str] = field(default_factory=_default_sections)
    #: 14 periods = the full ~7-day NWS forecast (day + night for each). NWS's
    #: public forecast product does not extend beyond about 7 days.
    forecast_period_count: int = 14
    show_detailed_forecast: bool = True
    #: Extended daily outlook length (Open-Meteo), for reaching past NWS's 7
    #: days. 0 disables it; capped at 16 (Open-Meteo's own limit).
    daily_outlook_days: int = 10
    #: Hour-by-hour forecast length (NWS forecastHourly). 0 disables it;
    #: capped at 48 hours.
    hourly_hours: int = 24

    # -- current-conditions data points to include (all on by default;
    #    temperature and the sky condition always show) --
    show_feels_like: bool = True
    show_humidity: bool = True
    show_dew_point: bool = True
    show_wind: bool = True
    show_pressure: bool = True
    show_visibility: bool = True
    show_cloud_cover: bool = True
    show_precip_chance: bool = True
    show_sunrise_sunset: bool = True
    show_moon: bool = True
    show_uv_index: bool = True
    show_air_quality: bool = True
    #: Show the current local time at the searched location.
    show_local_time: bool = True
    #: The next hours (one Open-Meteo request, nowcast.py): rain or snow
    #: starting soon, a four-hour glance ahead, and today's daylight against
    #: yesterday's.
    show_rain_soon: bool = True
    show_glance_ahead: bool = True
    show_daylight_change: bool = True
    #: Pollen is shown only in Europe (Copernicus CAMS covers nowhere else);
    #: the sea line only where Open-Meteo has marine data.
    show_pollen: bool = True
    show_marine: bool = True
    #: Extra Open-Meteo fields added to the report, in the order read
    #: (Report Fields...; ids from nowcast.FIELD_CATALOG).
    report_fields: list[str] = field(default_factory=list)
    #: REPORT_STYLES: sentences or compact (View > Compact Report).
    report_style: str = "sentences"
    #: How many years Weather History looks back for one date (1-85).
    history_years: int = 20
    alert_browser_severity: str = ""
    alert_browser_hazard: str = ""
    alert_browser_filter: str = ""

    # -- alerts (PRD 13.3) --
    #: Only show alerts at or above this severity ("all" shows every one).
    alert_severity_floor: str = "all"
    #: Event names to hide even if above the floor (e.g. "Special Weather
    #: Statement"); matched case-insensitively.
    muted_events: list[str] = field(default_factory=list)
    announce_alert_count_on_open: bool = True
    #: Play a sound when a new alert is announced by the watch. Alerts are still
    #: shown/spoken when this is off -- the sound is purely an extra cue.
    alert_sound_enabled: bool = True
    #: A user-chosen .wav to play for alerts; "" uses the bundled default.
    alert_sound_path: str = ""
    #: How many times to play the alert sound per new alert (1-10).
    alert_sound_repeat: int = 1

    # -- refresh --
    refresh_minutes: int = 15
    refresh_on_open: bool = True

    # -- standalone Quill Weather app behavior (ignored by embedded QUILL) --
    #: Closing the window minimizes to the tray (keeping the alert watch alive)
    #: rather than exiting -- the whole point of a dedicated weather watcher.
    app_close_to_tray: bool = True
    #: Launch straight into the tray with no window (pairs with run-at-login).
    #: Kept, and written, for older builds; ``app_startup_view`` decides now.
    app_start_in_tray: bool = False
    #: What a launch shows (STARTUP_VIEWS). A file from before it existed is
    #: migrated from ``app_start_in_tray`` in ``load_settings``.
    app_startup_view: str = "report"

    # -- Quick Weather line composition (PRD 6.2) --
    quick_include_feels_like: bool = True
    quick_include_wind: bool = True
    quick_include_humidity: bool = False
    quick_include_alert_count: bool = True
    quick_include_data_age: bool = True

    # -- Suggest My Location (Weather 3.0.3) --
    #: Ask before Suggest My Location sends the lookup that reveals this
    #: connection's internet address to the location service. Cleared by
    #: "Don't ask me again"; Preferences turns it back on.
    suggest_location_ask_first: bool = True

    def normalized(self) -> WeatherSettings:
        """Clamp every field to a legal value (defensive after load/edit)."""
        self.temperature_unit = (
            self.temperature_unit if self.temperature_unit in TEMPERATURE_UNITS else "F"
        )
        self.wind_unit = self.wind_unit if self.wind_unit in WIND_UNITS else "mph"
        self.forecast_period_count = max(1, min(14, int(self.forecast_period_count)))
        self.daily_outlook_days = max(0, min(16, int(self.daily_outlook_days)))
        self.hourly_hours = max(0, min(48, int(self.hourly_hours)))
        self.alert_sound_repeat = max(1, min(10, int(self.alert_sound_repeat)))
        self.alert_severity_floor = (
            self.alert_severity_floor if self.alert_severity_floor in SEVERITY_FLOOR else "all"
        )
        self.refresh_minutes = max(MIN_REFRESH_MINUTES, min(180, int(self.refresh_minutes)))
        if self.report_style not in REPORT_STYLES:
            self.report_style = "sentences"
        if self.app_startup_view not in STARTUP_VIEWS:
            self.app_startup_view = "tray" if self.app_start_in_tray else "report"
        self.app_start_in_tray = self.app_startup_view == "tray"
        allowed = {"alerts", "current", "forecast"}
        seen: list[str] = []
        for name in self.section_order:
            if name in allowed and name not in seen:
                seen.append(name)
        self.section_order = seen or _default_sections()
        self.muted_events = [str(e).strip() for e in self.muted_events if str(e).strip()]
        self.history_years = max(1, min(85, int(self.history_years)))
        if self.alert_browser_severity not in (
            "",
            "Extreme",
            "Severe",
            "Moderate",
            "Minor",
            "Unknown",
        ):
            self.alert_browser_severity = ""
        self.alert_browser_hazard = self.alert_browser_hazard.strip()[:160]
        self.alert_browser_filter = self.alert_browser_filter.strip()[:160]
        from quill.core.weather.nowcast import FIELD_CATALOG

        chosen: list[str] = []
        for key in self.report_fields:
            if key in FIELD_CATALOG and key not in chosen:
                chosen.append(key)
        self.report_fields = chosen
        return self

    def alert_passes(self, severity: str, event: str) -> bool:
        """Whether an alert of this severity/event clears the user's filters."""
        if any(event.strip().lower() == m.lower() for m in self.muted_events):
            return False
        if self.alert_severity_floor == "all":
            return True
        floor = SEVERITY_FLOOR.index(self.alert_severity_floor)
        rank = SEVERITY_FLOOR.index(severity) if severity in SEVERITY_FLOOR else 0
        return rank >= floor


def _store_path(data_dir: Path) -> Path:
    return data_dir / _STORE_NAME


def load_settings(data_dir: Path) -> WeatherSettings:
    """Read settings (absent or broken reads as defaults), always normalized.

    A number that is not finite (``1e309``, ``NaN``) keeps its default rather
    than raising while the app is being built (plan.md, settings review); the
    file is kept beside itself and Quill Weather says so once it is up.
    """
    import math

    from quill.core.settings_recovery import keep_damaged, read_json_keeping

    # A file that is there but is not JSON is kept beside itself and said once;
    # the next save must not silently write defaults over it (#3932).
    raw = read_json_keeping(_store_path(data_dir), app="Quill Weather")
    if not isinstance(raw, dict):
        if raw != {}:
            keep_damaged(_store_path(data_dir), app="Quill Weather")
        return WeatherSettings()
    if not raw:  # no file, or one that was kept aside: a new user, not an old file
        return WeatherSettings()
    s = WeatherSettings()
    for f in (
        "temperature_unit",
        "wind_unit",
        "alert_severity_floor",
        "alert_browser_severity",
        "alert_browser_hazard",
        "alert_browser_filter",
        "alert_sound_path",
        "app_startup_view",
        "report_style",
    ):
        if isinstance(raw.get(f), str):
            setattr(s, f, raw[f])
    for f in (
        "forecast_period_count",
        "refresh_minutes",
        "daily_outlook_days",
        "hourly_hours",
        "alert_sound_repeat",
        "history_years",
    ):
        value = raw.get(f)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        if not math.isfinite(value):
            from quill.core.settings_recovery import keep_damaged

            keep_damaged(_store_path(data_dir), app="Quill Weather")
            continue
        setattr(s, f, int(value))
    for f in (
        "show_detailed_forecast",
        "show_feels_like",
        "show_humidity",
        "show_dew_point",
        "show_wind",
        "show_pressure",
        "show_visibility",
        "show_cloud_cover",
        "show_precip_chance",
        "show_sunrise_sunset",
        "show_moon",
        "show_uv_index",
        "show_air_quality",
        "show_local_time",
        "show_rain_soon",
        "show_glance_ahead",
        "show_daylight_change",
        "show_pollen",
        "show_marine",
        "announce_alert_count_on_open",
        "alert_sound_enabled",
        "refresh_on_open",
        "app_close_to_tray",
        "app_start_in_tray",
        "wind_unit_chosen",
        "quick_include_feels_like",
        "quick_include_wind",
        "quick_include_humidity",
        "quick_include_alert_count",
        "quick_include_data_age",
        "suggest_location_ask_first",
    ):
        if isinstance(raw.get(f), bool):
            setattr(s, f, raw[f])
    if not isinstance(raw.get("app_startup_view"), str):
        # Written before the startup view existed: "start in the tray" was the
        # only choice, and it carries over as the tray view.
        s.app_startup_view = "tray" if s.app_start_in_tray else "report"
    if "wind_unit_chosen" not in raw:
        # A file written before the flag existed: its unit may be a choice, and a
        # choice is never overridden, so it counts as one.
        s.wind_unit_chosen = True
    if isinstance(raw.get("section_order"), list):
        s.section_order = [str(x) for x in raw["section_order"]]
    if isinstance(raw.get("muted_events"), list):
        s.muted_events = [str(x) for x in raw["muted_events"]]
    if isinstance(raw.get("report_fields"), list):
        s.report_fields = [str(x) for x in raw["report_fields"]]
    return s.normalized()


def save_settings(data_dir: Path, settings: WeatherSettings) -> None:
    """Persist settings atomically."""
    from quill.core.storage import write_json_atomic

    settings.normalized()
    write_json_atomic(
        _store_path(data_dir),
        {
            "temperature_unit": settings.temperature_unit,
            "wind_unit": settings.wind_unit,
            "wind_unit_chosen": settings.wind_unit_chosen,
            "section_order": list(settings.section_order),
            "forecast_period_count": settings.forecast_period_count,
            "daily_outlook_days": settings.daily_outlook_days,
            "hourly_hours": settings.hourly_hours,
            "show_detailed_forecast": settings.show_detailed_forecast,
            "show_feels_like": settings.show_feels_like,
            "show_humidity": settings.show_humidity,
            "show_dew_point": settings.show_dew_point,
            "show_wind": settings.show_wind,
            "show_pressure": settings.show_pressure,
            "show_visibility": settings.show_visibility,
            "show_cloud_cover": settings.show_cloud_cover,
            "show_precip_chance": settings.show_precip_chance,
            "show_sunrise_sunset": settings.show_sunrise_sunset,
            "show_moon": settings.show_moon,
            "show_uv_index": settings.show_uv_index,
            "show_air_quality": settings.show_air_quality,
            "show_local_time": settings.show_local_time,
            "show_rain_soon": settings.show_rain_soon,
            "show_glance_ahead": settings.show_glance_ahead,
            "show_daylight_change": settings.show_daylight_change,
            "show_pollen": settings.show_pollen,
            "show_marine": settings.show_marine,
            "history_years": settings.history_years,
            "alert_browser_severity": settings.alert_browser_severity,
            "alert_browser_hazard": settings.alert_browser_hazard,
            "alert_browser_filter": settings.alert_browser_filter,
            "report_fields": list(settings.report_fields),
            "report_style": settings.report_style,
            "alert_severity_floor": settings.alert_severity_floor,
            "muted_events": list(settings.muted_events),
            "announce_alert_count_on_open": settings.announce_alert_count_on_open,
            "alert_sound_enabled": settings.alert_sound_enabled,
            "alert_sound_path": settings.alert_sound_path,
            "alert_sound_repeat": settings.alert_sound_repeat,
            "refresh_minutes": settings.refresh_minutes,
            "refresh_on_open": settings.refresh_on_open,
            "app_close_to_tray": settings.app_close_to_tray,
            "app_start_in_tray": settings.app_start_in_tray,
            "app_startup_view": settings.app_startup_view,
            "quick_include_feels_like": settings.quick_include_feels_like,
            "quick_include_wind": settings.quick_include_wind,
            "quick_include_humidity": settings.quick_include_humidity,
            "quick_include_alert_count": settings.quick_include_alert_count,
            "quick_include_data_age": settings.quick_include_data_age,
            "suggest_location_ask_first": settings.suggest_location_ask_first,
        },
    )


#: Settings that describe *this machine* rather than how the app behaves, and so
#: are left out of a portable backup. The alert sound is a file on this
#: computer; every other Weather setting -- units, which panels show, refresh
#: rate, the alert floor -- is a preference that travels (#1501).
LOCAL_SETTINGS: frozenset[str] = frozenset({
    "alert_sound_path",
})


def export_portable(settings: WeatherSettings) -> tuple[dict[str, object], PortabilityReport]:
    """These settings as a portable file, and what was left behind."""
    return portable_export(settings, app="weather", local_fields=LOCAL_SETTINGS)


def import_portable(raw: object) -> tuple[dict[str, object], PortabilityReport]:
    """The settings in *raw* this build can use, and what was different."""
    known = frozenset(field.name for field in fields(WeatherSettings))
    return portable_import(raw, known=known, local_fields=LOCAL_SETTINGS)
