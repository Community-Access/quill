"""Watch a US forecast zone or county directly, by its National Weather Service
code (``MDZ013`` for a forecast zone, ``MDC031`` for a county).

A place saved by coordinates is asked for the alerts that cover that one point.
Some people want the whole zone or county instead: the alerts the Weather Service
issues are written for those areas, and a point near a boundary can miss one that
applies a mile away. Typing the code in Add Location saves a place that carries it,
and from then on its alerts are asked for by zone.

The code is looked up once, when the place is added, to get its name and a point in
the middle (so the forecast, hourly forecast and observations still work); after
that nothing about the code needs a request except the alert check itself.

wx-free, strict-typed, HTTPS-only through ``_http``.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.weather import geo
from quill.core.weather._http import HTTP_ERRORS, http_json

ZONE_RE = re.compile(r"^\s*([A-Za-z]{2})([ZzCc])(\d{3})\s*$")
_API = "https://api.weather.gov/zones"


class ZoneError(CodedError):
    """A zone or county code could not be looked up."""

    code = "QUILL-WEATHER-ZONE-REQUEST"


@dataclass(slots=True)
class ZoneInfo:
    code: str
    kind: str  # "forecast zone" or "county"
    name: str
    state: str
    latitude: float
    longitude: float

    @property
    def label(self) -> str:
        return f"{self.name}, {self.state} ({self.kind} {self.code})"


def parse_code(text: str) -> str:
    """The normalized code (``MDZ013``) if the text is one, else ''."""
    match = ZONE_RE.match(text or "")
    if not match:
        return ""
    return f"{match.group(1).upper()}{match.group(2).upper()}{match.group(3)}"


def zone_url(code: str) -> str:
    kind = "county" if code[2] == "C" else "forecast"
    return f"{_API}/{kind}/{code}"


def zone_from_json(code: str, data: object) -> ZoneInfo:
    """Pure: the name and middle point from a zone reply."""
    props = data.get("properties") if isinstance(data, dict) else None
    if not isinstance(props, dict) or not props.get("name"):
        raise ZoneError(f"The Weather Service did not describe {code}.")
    centre = geo.geometry_center(data.get("geometry") if isinstance(data, dict) else None)
    if centre is None:
        raise ZoneError(f"The Weather Service gave no area for {code}.")
    return ZoneInfo(
        code=code,
        kind="county" if code[2] == "C" else "forecast zone",
        name=str(props["name"]),
        state=str(props.get("state") or code[:2]),
        latitude=round(centre[0], 4),
        longitude=round(centre[1], 4),
    )


def resolve(code: str, *, get: Callable[[str], Any] = http_json) -> ZoneInfo:
    """Look the code up. Raises :class:`ZoneError` with a plain sentence when it is
    not a zone, or the service cannot be reached."""
    try:
        data = get(zone_url(code))
    except HTTP_ERRORS as error:
        status = getattr(error, "code", 0)
        if status in (400, 404):
            raise ZoneError(f"{code} is not a National Weather Service zone or county.") from error
        raise ZoneError(f"Could not look up {code}: the Weather Service did not answer.") from error
    return zone_from_json(code, data)
