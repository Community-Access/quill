"""Which weather source speaks for which place, and what each one is owed.

Quill Weather asks a source only about places it covers: Environment Canada
about Canada, MET Norway about Norway, the National Weather Service, the Storm
Prediction Center and the National Hurricane Center about the United States,
and Open-Meteo about everywhere. A place outside a source's coverage never
reaches it, so nothing is asked, nothing fails and nothing is said about it.

The outlines below are deliberately coarse (a few dozen points, good to about 20
km). They only decide who to ask; the service itself still has the last word
(the National Weather Service answers "out of bounds" for a point it does not
cover, and that is read as "not covered", never as a failure).

Everything the licences require to be shown (Environment Canada, MET Norway,
Open-Meteo) lives in :data:`ATTRIBUTIONS`, so About, the user guide and the
alert text all say the same words.

wx-free, strict-typed, no network.
"""

from __future__ import annotations

import locale
import os
from dataclasses import dataclass

from quill.core.weather.geo import ring_contains_latlon

NWS = "nws"
ECCC = "eccc"
METNO = "metno"
METEOALARM = "meteoalarm"

#: The alert sources, in the order they are asked and listed.
ALERT_SOURCES = (NWS, ECCC, METNO, METEOALARM)


@dataclass(frozen=True, slots=True)
class SourceInfo:
    source_id: str
    #: How a sentence names it ("Environment Canada").
    name: str
    #: The people who issue it, for "from ...".
    issuer: str
    #: The attribution its licence asks to be shown, verbatim.
    attribution: str
    licence: str


SOURCES: dict[str, SourceInfo] = {
    NWS: SourceInfo(
        NWS,
        "the National Weather Service",
        "National Weather Service",
        "Data from the U.S. National Weather Service, National Hurricane Center and "
        "Storm Prediction Center (public domain).",
        "United States government works, public domain.",
    ),
    ECCC: SourceInfo(
        ECCC,
        "Environment Canada",
        "Environment and Climate Change Canada",
        "Data Source: Environment and Climate Change Canada. Contains information licenced "
        "under the Data Server End-use Licence of Environment and Climate Change Canada.",
        "Environment and Climate Change Canada Data Servers End-use Licence 2.1.1. "
        "Alert text is shown exactly as issued.",
    ),
    METNO: SourceInfo(
        METNO,
        "MET Norway",
        "The Norwegian Meteorological Institute",
        "Data from MET Norway (The Norwegian Meteorological Institute), licensed under "
        "Creative Commons 4.0 BY and the Norwegian Licence for Open Government Data. "
        "Changes: alerts are shown in the language you use and sorted by your alert choices.",
        "Creative Commons Attribution 4.0 International, and NLOD 2.0.",
    ),
    METEOALARM: SourceInfo(
        METEOALARM,
        "MeteoAlarm",
        "EUMETNET - MeteoAlarm",
        "Warnings from the national weather services of Europe, shown through MeteoAlarm "
        "(EUMETNET - MeteoAlarm, www.meteoalarm.org), on terms equivalent to Creative "
        "Commons 4.0 BY. Each warning names its national service and when it was issued. "
        "Time delays between this website and the www.meteoalarm.org website are possible. "
        "For the most up-to-date awareness information as published by the participating "
        "National Meteorological and Hydrological Services, please refer to www.meteoalarm.org.",
        "Terms equivalent to Creative Commons Attribution 4.0 International, with "
        "MeteoAlarm's added conditions. No payment or registration is needed.",
    ),
    "open_meteo": SourceInfo(
        "open_meteo",
        "Open-Meteo",
        "Open-Meteo",
        "Weather data by Open-Meteo.com (CC BY 4.0), using Copernicus ERA5 for history.",
        "Creative Commons Attribution 4.0 International; free for non-commercial use.",
    ),
}

#: What About and the user guide print, in this order.
ATTRIBUTIONS: tuple[str, ...] = tuple(
    SOURCES[key].attribution for key in (NWS, ECCC, METNO, METEOALARM, "open_meteo")
)

# -- outlines, as (latitude, longitude) -----------------------------------------

#: Southern edge of Canada, then up the east, around the north and back along
#: the west: a coarse outline that follows the border closely enough to tell
#: Seattle from Vancouver and Detroit from Windsor.
_CANADA = [
    (48.3, -123.2),
    (49.0, -123.2),
    (49.0, -95.2),
    (48.7, -94.6),
    (48.0, -89.6),
    (48.1, -88.4),
    (46.8, -84.4),
    (46.2, -83.9),
    (45.9, -83.4),
    (45.3, -82.5),
    (44.0, -82.2),
    (43.0, -82.5),
    (42.3, -83.1),
    (42.0, -83.1),
    (41.7, -82.6),
    (41.7, -80.0),
    (42.8, -78.9),
    (43.2, -79.0),
    (43.6, -76.3),
    (44.3, -75.3),
    (45.0, -74.7),
    (45.0, -71.5),
    (45.3, -70.9),
    (46.2, -70.0),
    (47.4, -69.2),
    (47.3, -68.3),
    (46.7, -67.8),
    (45.8, -67.4),
    (45.0, -66.9),
    (44.2, -66.0),
    (43.4, -65.5),
    (43.4, -59.0),
    (47.0, -52.0),
    (50.0, -52.0),
    (55.0, -55.0),
    (60.0, -60.0),
    (68.0, -60.0),
    (84.0, -60.0),
    (84.0, -140.9),
    (69.6, -141.0),
    (60.3, -141.0),
    (60.0, -139.0),
    (59.0, -137.5),
    (55.5, -130.0),
    (54.6, -130.6),
    (53.0, -132.5),
    (50.5, -130.0),
    (48.3, -125.0),
]

_NORWAY = [
    (57.9, 3.0),
    (72.0, 3.0),
    (72.0, 31.8),
    (70.0, 31.2),
    (69.05, 28.9),
    (68.9, 28.2),
    (69.0, 26.5),
    (68.5, 23.5),
    (68.6, 21.0),
    (69.06, 20.55),
    (68.4, 20.0),
    (68.0, 18.1),
    (67.0, 16.1),
    (66.0, 14.2),
    (65.0, 13.0),
    (64.0, 12.1),
    (63.0, 12.2),
    (62.0, 12.2),
    (61.0, 12.5),
    (60.0, 12.4),
    (59.0, 11.8),
    (58.9, 11.1),
    (57.9, 11.0),
]

#: Svalbard and Jan Mayen are Norwegian too (boxes are plenty out there).
_NORWAY_BOXES = ((73.5, 81.5, 9.0, 36.0), (70.5, 71.5, -9.5, -7.5))

#: The places the National Weather Service answers for (boxes: it says "out of
#: bounds" itself for anything else, so these only avoid pointless requests).
_US_BOXES = (
    (24.0, 49.6, -125.5, -66.5),  # the lower 48
    (51.0, 71.6, -170.0, -129.0),  # Alaska
    (51.0, 56.0, 172.0, 180.0),  # the western Aleutians
    (18.5, 22.5, -161.0, -154.0),  # Hawaii
    (17.5, 18.8, -68.0, -64.4),  # Puerto Rico and the Virgin Islands
    (13.0, 15.0, 144.0, 146.5),  # Guam and the Marianas
)


def _in_boxes(lat: float, lon: float, boxes: tuple[tuple[float, float, float, float], ...]) -> bool:
    return any(s <= lat <= n and w <= lon <= e for s, n, w, e in boxes)


def in_united_states(lat: float, lon: float) -> bool:
    return _in_boxes(lat, lon, _US_BOXES) and not in_canada(lat, lon)


def in_canada(lat: float, lon: float) -> bool:
    return ring_contains_latlon(_CANADA, lat, lon)


def in_norway(lat: float, lon: float) -> bool:
    return ring_contains_latlon(_NORWAY, lat, lon) or _in_boxes(lat, lon, _NORWAY_BOXES)


#: A box around Europe. MeteoAlarm answers for the countries it has areas for; a
#: place in the box that is in none of them is found out once and remembered.
_EUROPE = (34.0, 72.0, -25.0, 45.0)


def in_meteoalarm_europe(lat: float, lon: float) -> bool:
    """Where MeteoAlarm might speak. Norway has MET Norway's own, fuller, service."""
    return _in_boxes(lat, lon, (_EUROPE,)) and not in_norway(lat, lon)


def alert_sources_for(lat: float, lon: float) -> list[str]:
    """The alert sources that cover a place, in the order they are asked. Empty
    when none does (most of the world, today)."""
    found: list[str] = []
    if _in_boxes(lat, lon, _US_BOXES):
        found.append(NWS)
    if in_canada(lat, lon):
        found.append(ECCC)
    if in_norway(lat, lon):
        found.append(METNO)
    if in_meteoalarm_europe(lat, lon):
        found.append(METEOALARM)
    return found


def has_alert_coverage(lat: float, lon: float) -> bool:
    return bool(alert_sources_for(lat, lon))


def no_alert_coverage_sentence() -> str:
    """Said where a person asks about alerts for a place no source covers."""
    return (
        "Quill Weather does not have a weather alert service for this place yet. "
        "That is not the same as no alerts: check your national weather service."
    )


def severe_outlook_applies(lat: float, lon: float) -> bool:
    """The Storm Prediction Center outlook and hurricane center cover the US."""
    return in_united_states(lat, lon) or _in_boxes(lat, lon, _US_BOXES[3:5])


def language_code(override: str = "") -> str:
    """The two-letter language the person uses (``de``, ``fr``...), or ``en``."""
    raw = (override or "").strip().lower()
    if not raw:
        raw = (os.environ.get("QUILL_LANGUAGE") or "").strip().lower()
    if not raw:
        try:
            raw = (locale.getlocale()[0] or "").lower()
        except (ValueError, TypeError):
            raw = ""
    if not raw:
        raw = _windows_language()
    head = raw.replace("_", "-").split("-", 1)[0]
    names = {"french": "fr", "norwegian": "no", "nb": "no", "nn": "no", "german": "de"}
    head = names.get(head, head)
    return head if len(head) == 2 and head.isalpha() else "en"


def preferred_language(override: str = "") -> str:
    """``fr`` when the person uses French, ``no`` for Norwegian, else ``en``.

    Read from the system language (or an override), because Environment Canada
    publishes every alert in English and French and MET Norway in Norwegian and
    English, and a person should read their own."""
    raw = (override or "").strip().lower()
    if not raw:
        raw = (os.environ.get("QUILL_LANGUAGE") or "").strip().lower()
    if not raw:
        try:
            raw = (locale.getlocale()[0] or "").lower()
        except (ValueError, TypeError):
            raw = ""
    if not raw:
        raw = _windows_language()
    head = raw.replace("_", "-").split("-", 1)[0]
    if head in ("fr", "french"):
        return "fr"
    if head in ("no", "nb", "nn", "norwegian"):
        return "no"
    return "en"


def _windows_language() -> str:
    if os.name != "nt":
        return ""
    try:
        import ctypes

        buffer = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buffer, 85):  # type: ignore[attr-defined]
            return str(buffer.value).lower()
    except (AttributeError, OSError):
        return ""
    return ""
