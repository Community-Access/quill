"""Explain changes in linked, localized NWS active alerts without replacing CAP text."""

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from quill.core.weather.models import WeatherAlert


def nws_references(records: object) -> tuple[str, ...]:
    if not isinstance(records, list):
        return ()
    return tuple(
        row["identifier"]
        for row in records
        if isinstance(row, dict) and isinstance(row.get("identifier"), str) and row["identifier"]
    )


def _id(value: str) -> str:
    return value.removeprefix("https://api.weather.gov/alerts/")


def _timestamp(text: str) -> datetime | None:
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp if stamp.utcoffset() is not None else None


def _clock(stamp: datetime, zone: str) -> str:
    if zone:
        try:
            stamp = stamp.astimezone(ZoneInfo(zone))
        except (ValueError, ZoneInfoNotFoundError):
            pass
    return stamp.strftime("%B %d at %I:%M %p %Z").strip()


def summarize_revisions(
    previous: list[WeatherAlert],
    current: list[WeatherAlert],
    zone: str = "",
) -> dict[str, str]:
    """Summaries for CAP-linked replacements only. Missing is not cancellation."""
    known = {_id(alert.id): alert for alert in previous if alert.id}
    summaries: dict[str, str] = {}
    for new in current:
        if not new.id or _id(new.id) in known or not new.references:
            continue
        new_sent = _timestamp(new.sent)
        candidates: list[tuple[datetime, WeatherAlert]] = []
        for ref in dict.fromkeys(new.references):
            old = known.get(_id(ref))
            if old is None or old.event != new.event:
                continue
            old_sent = _timestamp(old.sent)
            if old_sent is not None and new_sent is not None and old_sent < new_sent:
                candidates.append((old_sent, old))
        if not candidates:
            continue
        candidates.sort(key=lambda item: item[0], reverse=True)
        if len(candidates) > 1 and candidates[0][0] == candidates[1][0]:
            continue
        old = candidates[0][1]
        changes: list[str] = []
        # CAP expires is message expiry, not necessarily the hazard end.
        old_end, new_end = _timestamp(old.ends), _timestamp(new.ends)
        if old_end is not None and new_end is not None and old_end != new_end:
            changes.append(
                ("Extended until " if new_end > old_end else "Now ends ")
                + _clock(new_end, zone)
                + "."
            )
        if new.area_description != old.area_description:
            changes.append("Affected areas changed.")
        if new.instruction != old.instruction:
            changes.append("Official instructions changed.")
        if (new.severity, new.urgency, new.certainty) != (old.severity, old.urgency, old.certainty):
            changes.append("The issuer changed the alert priority or certainty.")
        if changes:
            summaries[new.id] = "Alert update: " + " ".join(changes)
    return summaries
