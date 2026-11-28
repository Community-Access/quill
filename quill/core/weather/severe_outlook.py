"""The Storm Prediction Center's severe storm outlook and the National Hurricane
Center's active storms, for places in the United States.

**Outlook.** Each day the Storm Prediction Center draws, for the next three
days, where severe thunderstorms are possible, in five levels: marginal (1),
slight (2), enhanced (3), moderate (4) and high (5). The map is published as
GeoJSON; the place is tested against its shapes and the highest level that
contains it is the answer.

**Storms.** The Hurricane Center lists each active tropical or subtropical storm
with its position, strength and movement. Each is said with its distance and
direction from the place.

Two promises, both about honesty:

* **An outlook is not a warning.** Nothing here is called a warning or a watch;
  a risk level is the chance that severe weather *could* develop, and the words
  say "outlook" and "risk", never "warning".
* **Silent unless there is something to say.** The default summary mentions the
  outlook only when some level of severe risk touches the place, and a storm only
  when it is near. A service that cannot be reached is a sentence saying so,
  never a missing line that reads as "all quiet".

Positions are for awareness only, not for navigation.

wx-free, strict-typed, HTTPS-only through ``_http``.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.weather import geo
from quill.core.weather._http import http_json
from quill.core.weather.source_cache import SourceCache

_SPC = "https://www.spc.noaa.gov/products/outlook/day{day}otlk_cat.lyr.geojson"
NHC_URL = "https://www.nhc.noaa.gov/CurrentStorms.json"
SPC_SECONDS = 30 * 60
NHC_SECONDS = 30 * 60
#: A storm farther away than this is not mentioned in the everyday summary.
NEAR_STORM_MILES = 1000.0

NOT_A_WARNING = "An outlook is not a warning."
NOT_FOR_NAVIGATION = "Storm positions are for awareness only, not for navigation."

Get = Callable[[str], Any]

#: The outlook's own labels, by the DN number the shapes carry, with the level
#: out of five. General thunderstorms are level 0: not a severe risk.
CATEGORIES: dict[str, tuple[str, int]] = {
    "TSTM": ("general thunderstorms, below the severe levels", 0),
    "MRGL": ("marginal risk of severe storms", 1),
    "SLGT": ("slight risk of severe storms", 2),
    "ENH": ("enhanced risk of severe storms", 3),
    "MDT": ("moderate risk of severe storms", 4),
    "HIGH": ("high risk of severe storms", 5),
}


@dataclass(slots=True)
class DayOutlook:
    day: int
    label: str = ""  # TSTM, MRGL, ... or "" when the point is in no shape
    valid: str = ""
    expires: str = ""

    @property
    def level(self) -> int:
        return CATEGORIES.get(self.label, ("", -1))[1]


def category_at(data: object, lat: float, lon: float, day: int) -> DayOutlook:
    """Pure: the highest category whose shape contains the point."""
    features = data.get("features") if isinstance(data, dict) else None
    best = DayOutlook(day=day)
    for feature in features or []:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties")
        if not isinstance(props, dict):
            continue
        label = str(props.get("LABEL", "")).strip().upper()
        if label not in CATEGORIES or CATEGORIES[label][1] <= best.level:
            continue
        if geo.geometry_contains(feature.get("geometry"), lat, lon):
            best = DayOutlook(
                day=day,
                label=label,
                valid=str(props.get("VALID_ISO", "")),
                expires=str(props.get("EXPIRE_ISO", "")),
            )
    return best


def fetch_days(
    lat: float, lon: float, *, cache: SourceCache, get: Get = http_json, days: int = 3
) -> list[DayOutlook]:
    """Days 1 to 3 for the point. Any request that fails raises, so the caller
    can say it could not look (the three days are asked one after another and
    each is cached for half an hour)."""
    out: list[DayOutlook] = []
    for day in range(1, days + 1):
        key = f"spc:day{day}"
        data = cache.get(key, SPC_SECONDS)
        if data is None:
            data = get(_SPC.format(day=day))
            cache.put(key, data)
        out.append(category_at(data, lat, lon, day))
    return out


def day_sentence(outlook: DayOutlook) -> str:
    words, level = CATEGORIES.get(outlook.label, ("", -1))
    if level < 0:
        return f"Day {outlook.day}: no thunderstorms in the outlook for your area."
    if level == 0:
        return f"Day {outlook.day}: {words}."
    return f"Day {outlook.day}: {words}, level {level} of 5."


def summary_line(days: list[DayOutlook]) -> str:
    """For Weather Now: only the days with a severe risk, or '' when none."""
    risky = [d for d in days if d.level >= 1]
    if not risky:
        return ""
    return "Severe storm outlook: " + " ".join(day_sentence(d) for d in risky) + " " + NOT_A_WARNING


def full_text(days: list[DayOutlook]) -> str:
    """For the command: every day, including the quiet ones."""
    risky = [d for d in days if d.level >= 1]
    lines = [day_sentence(d) for d in days]
    if not risky:
        return (
            "No severe storms are in the Storm Prediction Center outlook for your area "
            "for the next three days. " + " ".join(lines) + " " + NOT_A_WARNING
        )
    return "Severe storm outlook for the next three days. " + " ".join(lines) + " " + NOT_A_WARNING


# -- hurricanes ---------------------------------------------------------------------

_CLASSES = {
    "TD": "Tropical Depression",
    "TS": "Tropical Storm",
    "HU": "Hurricane",
    "STD": "Subtropical Depression",
    "STS": "Subtropical Storm",
    "PTC": "Potential Tropical Cyclone",
    "PC": "Post-Tropical Cyclone",
    "TY": "Typhoon",
}


@dataclass(slots=True)
class Storm:
    name: str = ""
    classification: str = ""
    latitude: float | None = None
    longitude: float | None = None
    wind_knots: float | None = None
    moving_degrees: float | None = None
    moving_mph: float | None = None
    advisory_url: str = ""

    @property
    def title(self) -> str:
        kind = _CLASSES.get(self.classification.upper(), "Tropical system")
        return f"{kind} {self.name.title()}".strip()


def _number(value: object) -> float | None:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def storms_from_json(data: object) -> list[Storm]:
    """Pure: the active storms. An empty list means the service listed none."""
    raw = data.get("activeStorms") if isinstance(data, dict) else None
    storms: list[Storm] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        advisory = item.get("publicAdvisory")
        storms.append(
            Storm(
                name=str(item.get("name", "")),
                classification=str(item.get("classification", "")),
                latitude=_number(item.get("latitudeNumeric")),
                longitude=_number(item.get("longitudeNumeric")),
                wind_knots=_number(item.get("intensity")),
                moving_degrees=_number(item.get("movementDir")),
                moving_mph=_number(item.get("movementSpeed")),
                advisory_url=str(advisory.get("url", "")) if isinstance(advisory, dict) else "",
            )
        )
    return storms


def fetch_storms(*, cache: SourceCache, get: Get = http_json) -> list[Storm]:
    data = cache.get("nhc:storms", NHC_SECONDS)
    if data is None:
        data = get(NHC_URL)
        cache.put("nhc:storms", data)
    return storms_from_json(data)


def storm_sentence(storm: Storm, lat: float, lon: float, *, metric: bool = False) -> str:
    """'Hurricane Ian is 320 miles southwest of you, moving north at 10 miles per
    hour, with winds near 90 miles per hour.'"""
    if storm.latitude is None or storm.longitude is None:
        return f"{storm.title} is active; its position was not given."
    km = geo.distance_km(lat, lon, storm.latitude, storm.longitude)
    away = round(km) if metric else round(geo.km_to_miles(km))
    unit = "kilometres" if metric else "miles"
    toward = geo.direction_word(geo.bearing_degrees(lat, lon, storm.latitude, storm.longitude))
    sentence = f"{storm.title} is {away:,} {unit} {toward} of you"
    if storm.moving_degrees is not None and storm.moving_mph:
        speed = round(storm.moving_mph * (1.609344 if metric else 1))
        speed_unit = "kilometres per hour" if metric else "miles per hour"
        sentence += f", moving {geo.direction_word(storm.moving_degrees)} at {speed} {speed_unit}"
    if storm.wind_knots:
        wind = round(storm.wind_knots * (1.852 if metric else 1.15078))
        sentence += (
            f", with winds near {wind} {'kilometres per hour' if metric else 'miles per hour'}"
        )
    return sentence + "."


def near_storms(storms: list[Storm], lat: float, lon: float) -> list[Storm]:
    out = []
    for storm in storms:
        if storm.latitude is None or storm.longitude is None:
            continue
        miles = geo.km_to_miles(geo.distance_km(lat, lon, storm.latitude, storm.longitude))
        if miles <= NEAR_STORM_MILES:
            out.append(storm)
    return out


def storms_summary(storms: list[Storm], lat: float, lon: float, *, metric: bool = False) -> str:
    """For Weather Now: storms near the place, or '' when there are none."""
    near = near_storms(storms, lat, lon)
    if not near:
        return ""
    return " ".join(storm_sentence(s, lat, lon, metric=metric) for s in near) + (
        " Check the National Hurricane Center for advisories."
    )


def storms_full_text(storms: list[Storm], lat: float, lon: float, *, metric: bool = False) -> str:
    if not storms:
        return "The National Hurricane Center lists no active tropical storms right now."
    lines = [storm_sentence(s, lat, lon, metric=metric) for s in storms]
    count = len(storms)
    lead = f"The National Hurricane Center lists {count} active storm{'s' if count != 1 else ''}."
    return " ".join([lead, *lines, NOT_FOR_NAVIGATION])
