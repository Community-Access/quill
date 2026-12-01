"""A general Common Alerting Protocol (CAP 1.2) reader for weather alert feeds.

CAP is the international format for public warnings. MET Norway publishes its
MetAlerts as CAP, and most national weather services do the same, so this module
reads the format once and turns any CAP message into the :class:`WeatherAlert`
the rest of Quill Weather already understands (alert choices, quiet hours,
Guardian announcements, the alert list and feed health all see one kind of
alert, whoever issued it).

The reader is strict about safety, not about completeness:

* The XML is parsed with ``defusedxml``, so a hostile feed cannot use entity
  tricks.
* Test and exercise messages, cancellations and expired alerts are never shown
  as live alerts (``is_live``).
* The words a person reads are the issuer's own, in the language asked for; the
  severity, certainty and urgency are the CAP values, copied, never scored.

wx-free, strict-typed, no network.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from quill.core import safe_xml
from quill.core.weather.models import WeatherAlert


@dataclass(slots=True)
class CapArea:
    description: str = ""
    #: Rings as ``[lon, lat]`` pairs (GeoJSON order), from CAP ``polygon`` text.
    rings: list[list[list[float]]] = field(default_factory=list)


@dataclass(slots=True)
class CapInfo:
    """One language's version of the warning (a CAP message has one or more)."""

    language: str = ""
    event: str = ""
    urgency: str = ""
    severity: str = ""
    certainty: str = ""
    response_types: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    onset: str = ""
    effective: str = ""
    expires: str = ""
    sender_name: str = ""
    headline: str = ""
    description: str = ""
    instruction: str = ""
    web: str = ""
    parameters: dict[str, str] = field(default_factory=dict)
    areas: list[CapArea] = field(default_factory=list)


@dataclass(slots=True)
class CapMessage:
    identifier: str = ""
    sender: str = ""
    sent: str = ""
    status: str = ""  # Actual | Exercise | System | Test | Draft
    msg_type: str = ""  # Alert | Update | Cancel | Ack | Error
    scope: str = ""
    infos: list[CapInfo] = field(default_factory=list)


def _local(tag: object) -> str:
    return str(tag).rsplit("}", 1)[-1]


def _text(element: Any, name: str) -> str:
    for child in element:
        if _local(child.tag) == name:
            return (child.text or "").strip()
    return ""


def _texts(element: Any, name: str) -> list[str]:
    return [(c.text or "").strip() for c in element if _local(c.tag) == name and (c.text or "")]


def _ring(text: str) -> list[list[float]]:
    """CAP polygons are ``lat,lon`` pairs separated by spaces."""
    ring: list[list[float]] = []
    for pair in text.split():
        lat_text, _, lon_text = pair.partition(",")
        try:
            ring.append([float(lon_text), float(lat_text)])
        except ValueError:
            return []
    return ring


def _parse_info(info: Any) -> CapInfo:
    parsed = CapInfo(
        language=_text(info, "language"),
        event=_text(info, "event"),
        urgency=_text(info, "urgency"),
        severity=_text(info, "severity"),
        certainty=_text(info, "certainty"),
        response_types=_texts(info, "responseType"),
        categories=_texts(info, "category"),
        onset=_text(info, "onset"),
        effective=_text(info, "effective"),
        expires=_text(info, "expires"),
        sender_name=_text(info, "senderName"),
        headline=_text(info, "headline"),
        description=_text(info, "description"),
        instruction=_text(info, "instruction"),
        web=_text(info, "web"),
    )
    for child in info:
        tag = _local(child.tag)
        if tag == "parameter":
            name, value = _text(child, "valueName"), _text(child, "value")
            if name:
                parsed.parameters[name] = value
        elif tag == "area":
            area = CapArea(description=_text(child, "areaDesc"))
            for poly in _texts(child, "polygon"):
                ring = _ring(poly)
                if ring:
                    area.rings.append(ring)
            parsed.areas.append(area)
    return parsed


def parse_cap(xml: bytes | str) -> CapMessage:
    """Read one CAP message. Raises ``ValueError`` on anything that is not one."""
    try:
        root = safe_xml.fromstring(xml)
    except (safe_xml.ParseError, safe_xml.UnsafeXMLError, ValueError, TypeError) as error:
        raise ValueError(f"not a readable CAP message: {error}") from error
    if _local(root.tag) != "alert":
        raise ValueError("not a CAP alert")
    message = CapMessage(
        identifier=_text(root, "identifier"),
        sender=_text(root, "sender"),
        sent=_text(root, "sent"),
        status=_text(root, "status"),
        msg_type=_text(root, "msgType"),
        scope=_text(root, "scope"),
    )
    message.infos = [_parse_info(c) for c in root if _local(c.tag) == "info"]
    if not message.identifier:
        raise ValueError("a CAP alert needs an identifier")
    return message


def message_to_dict(message: CapMessage) -> dict[str, Any]:
    """A CAP message as plain JSON, without the polygons (a feed has already chosen
    the alerts for a place, and the shapes are most of the bytes)."""
    packed = asdict(message)
    for info in packed["infos"]:
        info["areas"] = [{"description": a["description"], "rings": []} for a in info["areas"]]
    return packed


def message_from_dict(data: dict[str, Any]) -> CapMessage:
    """The inverse of :func:`message_to_dict`."""
    message = CapMessage(
        identifier=str(data.get("identifier", "")),
        sender=str(data.get("sender", "")),
        sent=str(data.get("sent", "")),
        status=str(data.get("status", "")),
        msg_type=str(data.get("msg_type", "")),
        scope=str(data.get("scope", "")),
    )
    for raw in data.get("infos", []):
        info = CapInfo(**{k: v for k, v in raw.items() if k != "areas"})
        info.areas = [CapArea(description=a.get("description", "")) for a in raw.get("areas", [])]
        message.infos.append(info)
    return message


def parse_time(value: str) -> datetime | None:
    """An ISO 8601 / CAP timestamp as an aware UTC datetime, or None."""
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def is_live(message: CapMessage, info: CapInfo, now: datetime) -> bool:
    """Whether this is a real, current alert: ``Actual`` (never a test or
    exercise), not a cancellation, and not past its expiry."""
    if message.status.lower() != "actual":
        return False
    if message.msg_type.lower() in ("cancel", "ack", "error"):
        return False
    expires = parse_time(info.expires)
    return expires is None or expires > now


def pick_info(message: CapMessage, languages: tuple[str, ...]) -> CapInfo | None:
    """The info block in the first language asked for (matched by its leading
    letters, so ``en`` finds ``en-GB``), else the first block there is."""
    for wanted in languages:
        prefix = wanted.lower().split("-", 1)[0]
        for info in message.infos:
            if info.language.lower().split("-", 1)[0] == prefix:
                return info
    return message.infos[0] if message.infos else None


def info_contains(info: CapInfo, lat: float, lon: float) -> bool:
    """Whether the point is inside any of the alert's polygons. An alert that
    carries no polygon at all (a district name only) is treated as applying,
    because the feed already filtered it to the place."""
    from quill.core.weather.geo import _ring_contains

    rings = [ring for area in info.areas for ring in area.rings]
    if not rings:
        return True
    return any(_ring_contains(ring, lat, lon) for ring in rings)


_KIND_BY_RESPONSE = {
    "monitor": "Advisory",
    "prepare": "Watch",
    "execute": "Warning",
    "shelter": "Warning",
    "evacuate": "Warning",
    "avoid": "Warning",
    "assess": "Statement",
    "allclear": "Statement",
    "none": "Statement",
}
_KIND_WORDS = ("warning", "watch", "advisory", "statement")


def kind_word(info: CapInfo) -> str:
    """Warning, Watch, Advisory or Statement for a CAP info block.

    From the recommended response (Monitor is an advisory, Prepare a watch,
    Execute, Shelter or Evacuate a warning). A Severe or Extreme alert is never
    called less than a Warning, so a choice such as "warnings only" cannot hide
    it by the accident of a phrase."""
    kind = "Statement"
    for response in info.response_types:
        candidate = _KIND_BY_RESPONSE.get(response.strip().lower())
        if candidate == "Warning":
            kind = "Warning"
            break
        if candidate in ("Watch", "Advisory") and kind in ("Statement", "Advisory"):
            kind = candidate
    if info.severity.strip().lower() in ("severe", "extreme"):
        kind = "Warning"
    return kind


def event_name(info: CapInfo) -> str:
    """The issuer's event name, with the kind appended unless it already ends in
    one ("Wind gusts" becomes "Wind Gusts Advisory"; "Flood warning" is kept)."""
    base = info.event.strip() or "Weather alert"
    if base.lower().endswith(_KIND_WORDS):
        return base
    return f"{base.title() if base.islower() else base} {kind_word(info)}"


def cap_to_alert(
    message: CapMessage,
    display: CapInfo,
    key: CapInfo | None = None,
    *,
    sender: str = "",
    verbatim: bool = False,
) -> WeatherAlert:
    """The :class:`WeatherAlert` for one CAP message.

    ``display`` is the language the person reads; ``key`` (usually the English
    block) names the event for alert choices, so a French or Norwegian name is
    still sorted into the right category and kind."""
    key = key or display
    # ``verbatim``: the issuer's event name exactly as written, for feeds whose terms
    # forbid changing the information (the kind word is only added to the sorting key).
    shown = (display.event.strip() or "Weather alert") if verbatim else event_name(display)
    areas = "; ".join(a.description for a in display.areas if a.description)
    return WeatherAlert(
        id=message.identifier,
        event=shown,
        event_key=event_name(key),
        severity=display.severity if display.severity.lower() != "unknown" else "",
        urgency=display.urgency if display.urgency.lower() != "unknown" else "",
        certainty=display.certainty if display.certainty.lower() != "unknown" else "",
        headline=display.headline,
        description=display.description,
        instruction=display.instruction,
        area_description=areas,
        effective=display.effective or message.sent,
        onset=display.onset,
        expires=display.expires,
        sender_name=sender or display.sender_name or message.sender,
        sent=message.sent,
    )
