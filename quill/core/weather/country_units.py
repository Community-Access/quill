"""Which wind unit a country's weather services speak in, so Quill Weather can
start a new user on the unit they would hear from their own forecaster.

Wind is not simply metric or imperial: the Nordic, Baltic, former-Soviet and
several East Asian services report metres per second, most of the rest of the
world kilometres per hour, and only the United States and the United Kingdom
miles per hour. The default is applied only while the user has never chosen a
unit (``WeatherSettings.wind_unit_chosen``) and only from a place's country
code -- never over a choice, never guessed from coordinates.

The country sets follow the table in Kelly Ford's WeatherFast
(https://github.com/theideaplace/weatherfast, ``windows/fastweather/locale_units.py``,
MIT licence), which he wrote after hearing from users in these countries. The
national services behind them -- met.no and SMHI, FMI, DMI, the Icelandic Met
Office, Roshydromet, KNMI, CMA and JMA, the Korean Meteorological Administration
and the Baltic hydrometeorological services -- publish wind in metres per second.

wx-free, strict-typed.
"""

from __future__ import annotations

from typing import Protocol

#: ISO 3166-1 alpha-2 codes whose public forecasts give wind in metres per second.
MS_COUNTRIES: frozenset[str] = frozenset({
    "NO", "SE", "FI", "DK", "IS",  # Nordic
    "EE", "LV", "LT",  # Baltic
    "RU", "UA", "BY",  # former Soviet
    "CN", "JP", "KR",  # East Asia
    "NL",  # KNMI
})  # fmt: skip

#: Miles per hour: the two countries that still say it.
MPH_COUNTRIES: frozenset[str] = frozenset({"US", "GB"})


def wind_unit_for_country(country_code: str) -> str | None:
    """The default wind unit (a member of ``settings.WIND_UNITS``) for a country
    code, or None when no country is known -- the caller then changes nothing."""
    code = (country_code or "").strip().upper()
    if len(code) != 2 or not code.isalpha():
        return None
    if code in MPH_COUNTRIES:
        return "mph"
    if code in MS_COUNTRIES:
        return "m/s"
    return "km/h"


class _HasWindChoice(Protocol):
    wind_unit: str
    wind_unit_chosen: bool


def apply_country_default(settings: _HasWindChoice, country_code: str) -> bool:
    """Set the wind unit for *country_code* unless the user has chosen one.

    Returns True when the unit changed, so the caller saves and says so."""
    if settings.wind_unit_chosen:
        return False
    unit = wind_unit_for_country(country_code)
    if unit is None or unit == settings.wind_unit:
        return False
    settings.wind_unit = unit
    return True
