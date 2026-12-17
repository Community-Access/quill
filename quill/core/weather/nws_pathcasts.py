"""Copy a place-specific time only when an active NWS warning actually gives one."""

import re
from datetime import UTC, datetime, timedelta, timezone

from quill.core.weather.models import WeatherAlert, WeatherLocation

_OFFSETS = {
    "EDT": -4,
    "EST": -5,
    "CDT": -5,
    "CST": -6,
    "MDT": -6,
    "MST": -7,
    "PDT": -7,
    "PST": -8,
    "AKDT": -8,
    "AKST": -9,
    "HST": -10,
}
_TIMED_PLACE = re.compile(
    r"(?P<name>[^\n.]{1,120}?) around (?P<hour>\d{1,2}):?(?P<minute>[0-5]\d)"
    r" (?P<period>AM|PM) (?P<zone>[A-Z]{3,4})\.",
    re.IGNORECASE,
)


def _stamp(text: str) -> datetime | None:
    try:
        value = datetime.fromisoformat(text)
    except ValueError:
        return None
    return value if value.utcoffset() is not None else None


def official_timing(
    alert: WeatherAlert, location: WeatherLocation, *, now: datetime | None = None
) -> str | None:
    """Return the issuer's named-place wording, not a projection from a polygon."""
    identifier = alert.id.removeprefix("https://api.weather.gov/alerts/")
    if (
        not identifier.startswith("urn:oid:2.49.0.1.840.0.")
        or alert.event not in {"Severe Thunderstorm Warning", "Tornado Warning"}
        or location.zone_id
        or location.country_code.upper() != "US"
        or not location.resolved_name
    ):
        return None
    issued = _stamp(alert.sent)
    expires = _stamp(alert.expires)
    ends = _stamp(alert.ends)
    current = now if now is not None else datetime.now(UTC)
    if not issued or not expires or current.utcoffset() is None:
        return None
    deadline = min(expires, ends) if ends else expires
    if not issued <= current < deadline:
        return None
    # The heading and each place/time row must be independent, complete lines.
    # A folded, multi-place, undated, or otherwise ambiguous row is left verbatim
    # in the official warning instead of being interpreted.
    name = location.resolved_name.partition(",")[0].strip().casefold()
    matches: set[str] = set()
    for section in re.split(r"\n\s*\n", alert.description):
        lines = section.strip().splitlines()
        if not lines or not re.fullmatch(
            r"(?:(?:the|this) )?(?:severe )?(?:thunderstorm|storm|tornado) will be near\.\.\.",
            lines[0].strip(),
            re.IGNORECASE,
        ):
            continue
        for line in lines[1:]:
            match = _TIMED_PLACE.fullmatch(line.strip())
            if match is None or match["name"].strip().casefold() != name:
                continue
            offset = _OFFSETS.get(match["zone"].upper())
            hour, minute = int(match["hour"]), int(match["minute"])
            if offset is None or not 1 <= hour <= 12:
                continue
            local = issued.astimezone(timezone(timedelta(hours=offset)))
            candidate = local.replace(
                hour=hour % 12 + (12 if match["period"].upper() == "PM" else 0),
                minute=minute,
                second=0,
                microsecond=0,
            )
            times = (candidate, candidate + timedelta(days=1))
            if any(current <= time <= deadline for time in times):
                matches.add(line.strip())
    if len(matches) == 1:
        return "National Weather Service timing: " + matches.pop()
    return None
