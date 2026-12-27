"""National Weather Service client (api.weather.gov) for QUILL Weather.

A free, no-account, open-government API. The flow (PRD 11.1): resolve a point to
its forecast office/grid/zones and provider URLs, then fetch the period
forecast, the latest observation from the nearest station, and any active
alerts. Point metadata changes rarely and is cached by the caller; alerts are
never polled more than every 30 seconds (PRD 10.2), enforced by the UI's
refresh cadence, not here.

Parsing is split into pure ``*_from_json`` helpers so the whole normalization
path is unit-tested against saved fixtures with no network. Fetching degrades
gracefully: a failed observation or forecast is recorded as a note and the rest
of the report still returns -- but a failure to resolve the point (no forecast
possible at all) raises. wx-free, strict-typed, HTTPS-only, egress-audited,
Safe-Mode-gated.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.weather._http import HTTP_ERRORS, http_json
from quill.core.weather.models import (
    CurrentConditions,
    ForecastPeriod,
    HourlyPeriod,
    WeatherAlert,
    WeatherLocation,
    WeatherReport,
)
from quill.core.weather.nws_observations import (
    finite_number,
    select_observation,
    stations_from_json,
    terrain_elevation,
)

_API = "https://api.weather.gov"


class WeatherError(CodedError):
    """An NWS request failed (network, Safe Mode, or an unusable response)."""

    code = "QUILL-WEATHER-NWS-REQUEST"


def refuse_in_safe_mode(safe_mode: bool) -> None:
    if safe_mode:
        raise WeatherError("Weather is a network service and is disabled in Safe Mode.")


@dataclass(slots=True)
class PointMetadata:
    office: str
    grid_x: int
    grid_y: int
    forecast_url: str
    hourly_forecast_url: str
    observation_stations_url: str
    forecast_zone: str
    county_zone: str
    city: str
    state: str
    time_zone: str = ""  # IANA name, e.g. "America/Phoenix"


# -- unit helpers -------------------------------------------------------------


def c_to_f(celsius: float | None) -> float | None:
    return None if celsius is None else round(celsius * 9 / 5 + 32, 1)


def mps_to_mph(mps: float | None) -> float | None:
    return None if mps is None else round(mps * 2.236936, 1)


def kmh_to_mph(kmh: float | None) -> float | None:
    return None if kmh is None else round(kmh * 0.621371, 1)


def _value_and_unit(field: object) -> tuple[float | None, str]:
    """Pull (value, unitCode) from an NWS quantitative-value object; the API
    reports SI with an explicit unitCode, so conversions must read it rather
    than assume (wind is km/h, temperature usually degC -- but not always)."""
    if not isinstance(field, dict):
        return None, ""
    value = field.get("value")
    unit = str(field.get("unitCode", ""))
    return finite_number(value), unit


def degrees_to_compass(degrees: float | None) -> str:
    if degrees is None:
        return ""
    points = (
        "N",
        "NNE",
        "NE",
        "ENE",
        "E",
        "ESE",
        "SE",
        "SSE",
        "S",
        "SSW",
        "SW",
        "WSW",
        "W",
        "WNW",
        "NW",
        "NNW",
    )
    return points[int((degrees % 360) / 22.5 + 0.5) % 16]


# -- pure parsers -------------------------------------------------------------


def _opt_int(value: object) -> int | None:
    """A whole number from a reply field, or None when it is null, missing or
    not a finite number. One odd field must never blank the whole forecast
    (#2767): the field is left out and the rest of the reply still reads."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return round(number) if math.isfinite(number) else None


def _text(value: object, default: str = "") -> str:
    """A text field, with null read as *default* rather than the word "None"."""
    return default if value is None else str(value)


def point_from_json(data: object) -> PointMetadata:
    if not isinstance(data, dict):
        raise WeatherError("The weather service returned no location metadata.")
    props = data.get("properties")
    if not isinstance(props, dict):
        raise WeatherError("The weather service returned no location metadata.")
    rel = (props.get("relativeLocation") or {}).get("properties") or {}
    try:
        return PointMetadata(
            office=str(props.get("gridId", "")),
            grid_x=_opt_int(props.get("gridX")) or 0,
            grid_y=_opt_int(props.get("gridY")) or 0,
            forecast_url=str(props.get("forecast", "")),
            hourly_forecast_url=str(props.get("forecastHourly", "")),
            observation_stations_url=str(props.get("observationStations", "")),
            forecast_zone=str(props.get("forecastZone", "")).rsplit("/", 1)[-1],
            county_zone=str(props.get("county", "")).rsplit("/", 1)[-1],
            city=str(rel.get("city", "")),
            state=str(rel.get("state", "")),
            time_zone=str(props.get("timeZone", "")),
        )
    except (TypeError, ValueError) as error:
        raise WeatherError("The weather service location metadata was unreadable.") from error


def periods_from_json(data: object, *, limit: int = 14) -> list[ForecastPeriod]:
    props = data.get("properties") if isinstance(data, dict) else None
    raw = props.get("periods") if isinstance(props, dict) else None
    periods: list[ForecastPeriod] = []
    for item in raw or []:
        if not isinstance(item, dict) or not item.get("name"):
            continue
        precip = (item.get("probabilityOfPrecipitation") or {}).get("value")
        periods.append(
            ForecastPeriod(
                name=str(item["name"]),
                temperature=_opt_int(item.get("temperature")),
                temperature_unit=_text(item.get("temperatureUnit"), "F"),
                short_forecast=_text(item.get("shortForecast")),
                detailed_forecast=_text(item.get("detailedForecast")),
                wind_speed=_text(item.get("windSpeed")),
                wind_direction=_text(item.get("windDirection")),
                precipitation_percent=int(precip) if isinstance(precip, (int, float)) else None,
                is_daytime=bool(item.get("isDaytime", True)),
            )
        )
        if len(periods) >= limit:
            break
    return periods


def _friendly_hour(iso: object) -> str:
    """'2026-07-19T15:00:00-07:00' -> '3 PM' (or '3:30 PM' off the hour). Pure:
    it reads the wall-clock time already localized in the NWS timestamp, never
    the system clock. '' on anything unparseable."""
    if not isinstance(iso, str) or "T" not in iso:
        return ""
    clock = iso.split("T", 1)[1][:5]
    try:
        hour, minute = (int(part) for part in clock.split(":"))
    except (ValueError, IndexError):
        return ""
    suffix = "AM" if hour < 12 else "PM"
    hour12 = hour % 12 or 12
    return f"{hour12} {suffix}" if minute == 0 else f"{hour12}:{minute:02d} {suffix}"


def hourly_from_json(data: object, *, limit: int = 24) -> list[HourlyPeriod]:
    """Parse an NWS forecastHourly product into HourlyPeriod rows (pure)."""
    props = data.get("properties") if isinstance(data, dict) else None
    raw = props.get("periods") if isinstance(props, dict) else None
    hours: list[HourlyPeriod] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        precip = (item.get("probabilityOfPrecipitation") or {}).get("value")
        hours.append(
            HourlyPeriod(
                time=_friendly_hour(item.get("startTime")),
                temperature=_opt_int(item.get("temperature")),
                temperature_unit=_text(item.get("temperatureUnit"), "F"),
                short_forecast=_text(item.get("shortForecast")),
                precipitation_percent=int(precip) if isinstance(precip, (int, float)) else None,
                wind_speed=_text(item.get("windSpeed")),
                wind_direction=_text(item.get("windDirection")),
                is_daytime=bool(item.get("isDaytime", True)),
                start=str(item.get("startTime") or ""),
            )
        )
        if len(hours) >= limit:
            break
    return hours


def observation_from_json(data: object) -> CurrentConditions:
    props = data.get("properties") if isinstance(data, dict) else None
    if not isinstance(props, dict):
        return CurrentConditions()

    temp_value, temp_unit = _value_and_unit(props.get("temperature"))
    if temp_value is None:
        temp_c = temp_f = None
    elif "degF" in temp_unit:
        temp_f = round(temp_value, 1)
        temp_c = round((temp_value - 32) * 5 / 9, 1)
    else:  # degC (the NWS default)
        temp_c = round(temp_value, 1)
        temp_f = c_to_f(temp_value)

    wind_value, wind_unit = _value_and_unit(props.get("windSpeed"))
    if wind_value is None:
        wind_mph = None
    elif "m_s" in wind_unit:
        wind_mph = mps_to_mph(wind_value)
    else:  # km_h-1 (the NWS default for observations)
        wind_mph = kmh_to_mph(wind_value)

    humidity, _ = _value_and_unit(props.get("relativeHumidity"))
    wind_deg, _ = _value_and_unit(props.get("windDirection"))

    # Feels-like: NWS reports heatIndex (hot) or windChill (cold), degC; use
    # whichever the station sent, else leave None (renderer falls back to temp).
    feel_c, _ = _value_and_unit(props.get("heatIndex"))
    if feel_c is None:
        feel_c, _ = _value_and_unit(props.get("windChill"))
    dewpoint_c, _ = _value_and_unit(props.get("dewpoint"))
    pressure_pa, _ = _value_and_unit(props.get("barometricPressure"))
    gust_value, gust_unit = _value_and_unit(props.get("windGust"))
    gust_mph = (
        None
        if gust_value is None
        else (mps_to_mph(gust_value) if "m_s" in gust_unit else kmh_to_mph(gust_value))
    )
    vis_m, _ = _value_and_unit(props.get("visibility"))

    return CurrentConditions(
        text_description=_text(props.get("textDescription")),
        temperature_c=temp_c,
        temperature_f=temp_f,
        feels_like_f=c_to_f(feel_c),
        humidity_percent=round(humidity) if humidity is not None else None,
        dewpoint_f=c_to_f(dewpoint_c),
        wind_speed_mph=wind_mph,
        wind_gust_mph=gust_mph,
        wind_direction=degrees_to_compass(wind_deg) if wind_deg is not None else "",
        pressure_inhg=round(pressure_pa / 3386.389, 2) if pressure_pa else None,
        visibility_mi=round(vis_m / 1609.344, 1) if vis_m else None,
        station_id=_text(props.get("station")).rsplit("/", 1)[-1],
        observed_at=_text(props.get("timestamp")),
    )


def alerts_from_json(data: object) -> list[WeatherAlert]:
    from quill.core.weather.alert_revisions import nws_references

    features = data.get("features") if isinstance(data, dict) else None
    alerts: list[WeatherAlert] = []
    for feature in features or []:
        props = feature.get("properties") if isinstance(feature, dict) else None
        if not isinstance(props, dict) or not props.get("event"):
            continue
        alerts.append(
            WeatherAlert(
                id=str(props.get("id", feature.get("id", ""))),
                event=str(props["event"]),
                severity=str(props.get("severity", "") or ""),
                urgency=str(props.get("urgency", "") or ""),
                certainty=str(props.get("certainty", "") or ""),
                headline=str(props.get("headline", "") or ""),
                description=str(props.get("description", "") or ""),
                instruction=str(props.get("instruction", "") or ""),
                area_description=str(props.get("areaDesc", "") or ""),
                effective=str(props.get("effective", "") or ""),
                onset=str(props.get("onset", "") or ""),
                expires=str(props.get("expires", "") or ""),
                ends=str(props.get("ends", "") or ""),
                sender_name=str(props.get("senderName", "") or ""),
                sent=str(props.get("sent", "") or ""),
                references=nws_references(props.get("references")),
            )
        )
    alerts.sort(key=lambda a: a.tier_rank)
    return alerts


# -- fetchers -----------------------------------------------------------------


def resolve_point(latitude: float, longitude: float, *, safe_mode: bool = False) -> PointMetadata:
    """Resolve coordinates to NWS office/grid/zones + provider URLs."""
    refuse_in_safe_mode(safe_mode)
    try:
        data = http_json(f"{_API}/points/{latitude:.4f},{longitude:.4f}")
    except HTTP_ERRORS as error:
        raise WeatherError(f"Could not reach the weather service: {error}") from error
    return point_from_json(data)


def active_alerts(
    latitude: float, longitude: float, *, safe_mode: bool = False, zone: str = ""
) -> list[WeatherAlert]:
    """Active watches/warnings/advisories for a point, or for a whole forecast
    zone or county when ``zone`` is given (its own endpoint, so an alert check
    never depends on a successful forecast fetch)."""
    refuse_in_safe_mode(safe_mode)
    where = f"zone={zone}" if zone else f"point={latitude:.4f},{longitude:.4f}"
    try:
        data = http_json(f"{_API}/alerts/active?{where}")
    except HTTP_ERRORS as error:
        raise WeatherError(f"Could not reach the weather service: {error}") from error
    features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(features, list):
        raise WeatherError("The National Weather Service sent an unreadable alert response.")
    alerts = alerts_from_json(data)
    if features and not alerts:
        raise WeatherError("The National Weather Service sent no readable alert records.")
    return alerts


def fetch_report_worldwide(
    location: WeatherLocation,
    *,
    safe_mode: bool = False,
    daily_days: int = 10,
    hourly_hours: int = 24,
    temperature_unit: str = "F",
    data_dir: Path | None = None,
) -> WeatherReport:
    """US locations get the authoritative NWS report; everywhere else falls back
    to the worldwide Open-Meteo report (#1187).

    The NWS covers only the United States. A location whose geocoder supplied a
    non-US country code goes straight to Open-Meteo instead of spending the
    whole NWS point-resolution timeout on a request known in advance to miss.
    Older or hand-entered locations have no country code, so they keep the
    point-resolution fallback. A fallback report still gets alerts from
    whichever service covers the place, so Canada and Norway are not told "no
    alerts" merely because the National Weather Service is not theirs.
    """
    from quill.core.weather import open_meteo

    country = location.country_code.strip().upper()
    if country and country != "US" and not location.zone_id:
        try:
            return _fetch_open_meteo_worldwide(
                location,
                safe_mode=safe_mode,
                daily_days=daily_days,
                temperature_unit=temperature_unit,
                data_dir=data_dir,
            )
        except open_meteo.OpenMeteoError as exc:
            raise WeatherError(str(exc)) from exc

    try:
        return fetch_report(
            location,
            safe_mode=safe_mode,
            daily_days=daily_days,
            hourly_hours=hourly_hours,
            temperature_unit=temperature_unit,
        )
    except WeatherError:
        try:
            return _fetch_open_meteo_worldwide(
                location,
                safe_mode=safe_mode,
                daily_days=daily_days,
                temperature_unit=temperature_unit,
                data_dir=data_dir,
            )
        except open_meteo.OpenMeteoError as exc:
            raise WeatherError(str(exc)) from exc


def _fetch_open_meteo_worldwide(
    location: WeatherLocation,
    *,
    safe_mode: bool,
    daily_days: int,
    temperature_unit: str,
    data_dir: Path | None,
) -> WeatherReport:
    """Worldwide forecast and its alert services, independently and in parallel."""
    from quill.core.weather import alert_sources, open_meteo

    alert_holder = WeatherReport(location=location)
    with ThreadPoolExecutor(max_workers=2, thread_name_prefix="weather-worldwide") as pool:
        report_future = pool.submit(
            open_meteo.fetch_report,
            location,
            unit=temperature_unit,
            days=daily_days,
            safe_mode=safe_mode,
        )
        alerts_future = pool.submit(
            alert_sources.attach_alerts,
            alert_holder,
            safe_mode=safe_mode,
            data_dir=data_dir,
        )
        report = report_future.result()
        try:
            alerts_future.result()
        except Exception:  # noqa: BLE001 - a failed alert feed never blanks a forecast
            report.notes.append("Active alerts could not be checked -- try Refresh.")
        else:
            report.alerts = alert_holder.alerts
            report.notes.extend(alert_holder.notes)
    return report


def fetch_report(
    location: WeatherLocation,
    *,
    safe_mode: bool = False,
    daily_days: int = 10,
    hourly_hours: int = 24,
    temperature_unit: str = "F",
) -> WeatherReport:
    """Gather a full Weather Now report for a location. Point resolution is
    required (raises on failure); the NWS forecast, hourly forecast, observation,
    and alerts, and the Open-Meteo extended daily outlook, each degrade to a note
    so one dead sub-request never blanks the whole screen."""
    refuse_in_safe_mode(safe_mode)
    point = resolve_point(location.latitude, location.longitude)
    report = WeatherReport(
        location=location,
        office=point.office,
        forecast_zone=point.forecast_zone,
        county_zone=point.county_zone,
        time_zone=point.time_zone,
    )
    if point.city and not location.resolved_name:
        location.resolved_name = f"{point.city}, {point.state}".strip(", ")

    # Once the point is known, every remaining request is independent.  The
    # old serial path paid each provider's network latency in full; run the
    # jobs together, then apply their answers in the original order so report
    # wording and partial-failure notes stay deterministic.
    jobs: dict[str, Any] = {
        "forecast": lambda: periods_from_json(http_json(point.forecast_url)),
        "alerts": lambda: active_alerts(
            location.latitude, location.longitude, zone=location.zone_id
        ),
    }
    if hourly_hours > 0 and point.hourly_forecast_url:
        jobs["hourly"] = lambda: hourly_from_json(
            http_json(point.hourly_forecast_url), limit=hourly_hours
        )
    if daily_days > 0:
        from quill.core.weather import open_meteo

        jobs["daily"] = lambda: open_meteo.fetch(
            location.latitude, location.longitude, days=daily_days, unit=temperature_unit
        )
        jobs["air_quality"] = lambda: open_meteo.air_quality(location.latitude, location.longitude)

    futures: dict[str, Future[Any]]
    with ThreadPoolExecutor(max_workers=len(jobs) + 1, thread_name_prefix="weather-report") as pool:
        futures = {name: pool.submit(work) for name, work in jobs.items()}

        def estimated_elevation() -> float | None:
            # This DEM estimate is already in the existing extended forecast.
            # No new request, especially when extended forecasts are disabled.
            if "daily" not in futures:
                return None
            try:
                return terrain_elevation(getattr(futures["daily"].result(), "elevation_m", None))
            except open_meteo.OpenMeteoError:
                return None

        futures["current"] = pool.submit(
            _fetch_latest_observation,
            point.observation_stations_url,
            location,
            estimated_elevation,
        )

        try:
            report.periods = futures["forecast"].result()
        except HTTP_ERRORS:
            report.notes.append("The forecast is temporarily unavailable.")

        if "hourly" in futures:
            try:
                report.hourly = futures["hourly"].result()
            except HTTP_ERRORS:
                report.notes.append("The hourly forecast is temporarily unavailable.")

        try:
            report.current = futures["current"].result()
        except HTTP_ERRORS:
            report.current = None
        if report.current is None:
            report.notes.append(
                "Current conditions are temporarily unavailable: no usable station observation."
            )

        try:
            report.alerts = futures["alerts"].result()
        except WeatherError:
            report.notes.append("Active alerts could not be checked -- try Refresh.")

        if "daily" in futures:
            try:
                extended = futures["daily"].result()
                report.daily = extended.daily
                if report.current is not None and extended.cloud_cover_percent is not None:
                    report.current.cloud_cover_percent = extended.cloud_cover_percent
            except open_meteo.OpenMeteoError:
                report.notes.append("The extended daily outlook is temporarily unavailable.")

            try:
                report.air_quality = futures["air_quality"].result()
            except open_meteo.OpenMeteoError:
                report.air_quality = None

    return report


def _fetch_latest_observation(
    stations_url: str,
    location: WeatherLocation,
    estimated_elevation: Callable[[], float | None],
) -> CurrentConditions | None:
    if not stations_url:
        return None
    stations = stations_from_json(http_json(stations_url), location)
    if not stations:
        return None

    def get_observation(station: str) -> CurrentConditions:
        return observation_from_json(http_json(f"{_API}/stations/{station}/observations/latest"))

    return select_observation(stations, estimated_elevation(), get_observation)
