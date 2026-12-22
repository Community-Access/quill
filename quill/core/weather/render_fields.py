"""Current conditions as "Label: value" pairs, for the compact report style.

The compact style (Settings > Report > Report style, or View > Compact Report)
was asked for by a braille reader on a 40-cell display: one figure to a line
("Temperature: 60 degrees Fahrenheit") pans once or twice, where the sentence
form ("Right now it is 60 degrees Fahrenheit and clear. It feels like ...")
takes several pans to find one number.

The pairs follow :func:`quill.core.weather.render.current_conditions_block`
exactly -- the same figures, in the same order, behind the same Settings
switches -- so the two styles never show different things, only the same
things laid out differently. The words are the same spoken words too: no
symbols and no abbreviations ("degrees", "miles per hour").

wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.weather import render
from quill.core.weather.models import CurrentConditions, DailyOutlook, HourlyPeriod, friendly_date
from quill.core.weather.settings import WeatherSettings

__all__ = ["current_conditions_fields", "daily_text", "hourly_text", "wind_value"]


def wind_value(
    mph: float | None, direction: str, gust_mph: float | None, settings: WeatherSettings
) -> str:
    """'from the west at 5 miles per hour, gusting to 12 miles per hour', or 'calm'."""
    value = render.convert_wind_mph(mph, settings.wind_unit)
    if value is None:
        return "unavailable"
    if int(round(value)) == 0:
        return "calm"
    unit = render._WIND_UNIT_WORDS.get(settings.wind_unit, settings.wind_unit)
    heading = render._WIND_WORDS.get(direction, "")
    text = f"from the {heading} at " if heading else ""
    text += f"{int(round(value))} {unit}"
    gust = render.convert_wind_mph(gust_mph, settings.wind_unit)
    if gust is not None and int(round(gust)) > int(round(value)):
        text += f", gusting to {int(round(gust))} {unit}"
    return text


def _uv_value(index: int | None) -> str:
    sentence = render.uv_phrase(index)  # "... reaches 6 today, which is high."
    if not sentence:
        return ""
    level = sentence.rsplit("which is ", 1)[-1].rstrip(".")
    return f"{index}, {level}"


def current_conditions_fields(
    current: CurrentConditions,
    today: DailyOutlook | None,
    settings: WeatherSettings,
    air_quality: object = None,
) -> list[tuple[str, str]]:
    """The figures of the current-conditions block, one ``(label, value)`` each."""
    pairs: list[tuple[str, str]] = []
    if current.temperature_f is not None:
        pairs.append(("Temperature", render.temp_phrase(current.temperature_f, settings)))
    if current.text_description:
        pairs.append(("Sky", current.text_description))
    if (
        settings.show_feels_like
        and current.feels_like_f is not None
        and current.temperature_f is not None
        and abs(current.feels_like_f - current.temperature_f) >= 1
    ):
        pairs.append((
            "Feels like",
            render.temp_phrase(current.feels_like_f, settings, with_unit=False),
        ))
    if settings.show_humidity and current.humidity_percent is not None:
        pairs.append(("Humidity", f"{int(current.humidity_percent)} percent"))
    if settings.show_dew_point and current.dewpoint_f is not None:
        pairs.append((
            "Dew point",
            render.temp_phrase(current.dewpoint_f, settings, with_unit=False),
        ))
    if settings.show_wind:
        pairs.append((
            "Wind",
            wind_value(
                current.wind_speed_mph, current.wind_direction, current.wind_gust_mph, settings
            ),
        ))
    if settings.show_cloud_cover and current.cloud_cover_percent is not None:
        pairs.append(("Cloud cover", f"{int(current.cloud_cover_percent)} percent"))
    if settings.show_pressure and current.pressure_inhg is not None:
        pairs.append(("Pressure", f"{current.pressure_inhg} inches of mercury"))
    if settings.show_visibility and current.visibility_mi is not None:
        pairs.append(("Visibility", f"{current.visibility_mi:g} miles"))
    if (
        settings.show_precip_chance
        and today is not None
        and today.precipitation_percent is not None
    ):
        pairs.append(("Chance of precipitation today", f"{today.precipitation_percent} percent"))
    if settings.show_sunrise_sunset and today is not None and today.sunrise and today.sunset:
        pairs.append(("Sunrise", today.sunrise))
        pairs.append(("Sunset", today.sunset))
    if settings.show_moon and today is not None and today.moon_phase:
        moon = today.moon_phase.lower()
        if today.moon_illumination_percent is not None:
            moon += f", {today.moon_illumination_percent} percent lit"
        pairs.append(("Moon", moon))
        if today.moonrise:
            pairs.append(("Moonrise", today.moonrise))
        if today.moonset:
            pairs.append(("Moonset", today.moonset))
    if settings.show_uv_index and today is not None:
        uv = _uv_value(today.uv_index)
        if uv:
            pairs.append(("Ultraviolet index today", uv))
    if settings.show_air_quality:
        aqi = getattr(air_quality, "us_aqi", None)
        if aqi is not None:
            category = getattr(air_quality, "category", "")
            pairs.append((
                "Air quality index",
                f"{aqi}, {category.lower()}" if category else str(aqi),
            ))
    return pairs


def _compact_temperature(value: int | None, unit: str) -> str:
    return "unavailable" if value is None else f"{value} degrees {unit}"


def _compact_precipitation(value: int | None) -> str:
    return "unavailable" if value is None else f"{value} percent"


def hourly_text(hour: HourlyPeriod, settings: WeatherSettings) -> str:
    if settings.report_style == "sentences":
        return hour.line
    fields = [
        f"{hour.time}: {_compact_temperature(hour.temperature, hour.temperature_unit)}",
        f"Conditions: {hour.short_forecast or 'unavailable'}",
        f"Precipitation chance: {_compact_precipitation(hour.precipitation_percent)}",
    ]
    if hour.wind_speed:
        wind = " ".join(filter(None, (hour.wind_direction, hour.wind_speed)))
        fields.append(f"Wind: {wind}")
    return "\n".join(fields)


def daily_text(day: DailyOutlook, settings: WeatherSettings) -> str:
    if settings.report_style == "sentences":
        return day.line
    fields = [
        f"{day.weekday}, {friendly_date(day.date)}",
        f"Conditions: {day.condition or 'unavailable'}",
        f"High: {_compact_temperature(day.high_temp, day.temperature_unit)}",
        f"Low: {_compact_temperature(day.low_temp, day.temperature_unit)}",
        f"Precipitation chance: {_compact_precipitation(day.precipitation_percent)}",
    ]
    for label, value in (
        ("Sunrise", day.sunrise),
        ("Sunset", day.sunset),
        ("Moon", day.moon_phase),
        ("Moonrise", day.moonrise),
        ("Moonset", day.moonset),
    ):
        if value:
            fields.append(f"{label}: {value}")
    if day.moon_illumination_percent is not None:
        fields.append(f"Moon illumination: {day.moon_illumination_percent} percent")
    if day.uv_index is not None:
        fields.append(f"Ultraviolet index: {day.uv_index}")
    return "\n".join(fields)
