"""What the Weather Alert window shows, and how the start summary names an alert.

Pure text, no wx: every sentence here is testable without a window.

The window shows an alert **in its issuer's own words**. Nothing here rewords,
shortens or summarises the headline, description or instructions; the only
change is reflowing the hard line breaks the National Weather Service wraps its
text at (about 69 characters), so a word-wrapped box reads in sentences rather
than in short broken lines. Paragraph breaks and bullet lines are kept, and
every word is kept in order.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

_WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)

_NL = "\n"

#: How many alerts the start summary names for one place before "and N more".
SUMMARY_NAMED_LIMIT = 3


def _parse(iso: str) -> datetime | None:
    if not isinstance(iso, str) or "T" not in iso:
        return None
    try:
        return datetime.fromisoformat(iso.strip())
    except (ValueError, TypeError):
        return None


def _clock(moment: datetime) -> str:
    """'11 AM', '11:30 AM' -- the minutes only when there are some."""
    suffix = "AM" if moment.hour < 12 else "PM"
    hour = moment.hour % 12 or 12
    return f"{hour} {suffix}" if moment.minute == 0 else f"{hour}:{moment.minute:02d} {suffix}"


def when_text(iso: str) -> str:
    """'Tuesday, December 1 at 2:16 AM', in the time the issuer wrote it.

    The National Weather Service writes each time with the offset of the place
    the alert is for, so this is that place's local time. "" when *iso* does
    not parse, so a line is left out rather than shown wrong."""
    moment = _parse(iso)
    if moment is None:
        return ""
    day = f"{_WEEKDAYS[moment.weekday()]}, {_MONTHS[moment.month - 1]} {moment.day}"
    return f"{day} at {_clock(moment)}"


def until_phrase(alert: Any, now: datetime | None = None) -> str:
    """'until 11 AM Wednesday' from when the hazard ends (else when the alert
    expires); 'today' or 'tomorrow' in place of the weekday when that is what it
    is, in the alert's own time. "" when the alert gives neither."""
    moment = _parse(getattr(alert, "ends", "")) or _parse(getattr(alert, "expires", ""))
    if moment is None:
        return ""
    day = _WEEKDAYS[moment.weekday()]
    if moment.tzinfo is not None:
        here = (now or datetime.now(moment.tzinfo)).astimezone(moment.tzinfo).date()
        gap = (moment.date() - here).days
        day = {0: "today", 1: "tomorrow"}.get(gap, day)
    return f"until {_clock(moment)} {day}"


def summary_phrase(alert: Any, now: datetime | None = None) -> str:
    """How the start summary names one alert: 'Wind Advisory until 11 AM Wednesday'."""
    until = until_phrase(alert, now)
    return f"{alert.event} {until}" if until else str(alert.event)


def named_phrases(
    alerts: list[Any], limit: int = SUMMARY_NAMED_LIMIT, now: datetime | None = None
) -> list[str]:
    """The start summary's names for one place's alerts, most severe first, the
    rest counted: ['Tornado Warning until 4 PM today', 'and 2 more']."""
    ordered = sorted(alerts, key=lambda a: getattr(a, "tier_rank", 99))
    names = [summary_phrase(a, now) for a in ordered[:limit]]
    extra = len(ordered) - limit
    if extra > 0:
        names.append(f"and {extra} more")
    return names


def reflow(text: str) -> str:
    """Join the hard-wrapped lines of one issuer text into paragraphs.

    Blank lines stay paragraph breaks; a line that starts a bullet ('* ', '- ')
    or is indented stays on its own line. Words are never changed or dropped."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    paragraphs: list[str] = []
    current: list[str] = []
    for raw in lines:
        line = raw.strip()
        if not line:
            if current:
                paragraphs.append("\n".join(current))
                current = []
            continue
        starts_own_line = line.startswith(("* ", "- ")) or raw[:1] in (" ", "\t")
        if current and not starts_own_line:
            current[-1] = f"{current[-1]} {line}"
        else:
            current.append(line)
    if current:
        paragraphs.append("\n".join(current))
    return "\n\n".join(paragraphs)


def window_text(alert: Any, place_label: str = "", *, test: bool = False) -> str:
    """The whole alert as the Weather Alert window shows it, paragraph by paragraph.

    In the order a listener reading line by line needs it: the event, the watched
    place, the headline and when it ends, then the full description and the
    instructions; the area, the grades, the other times and the sender come last,
    because an area can be a long list of counties. The issuer's text is verbatim
    apart from :func:`reflow`. Paragraphs are separated by one blank line."""
    paragraphs: list[str] = []
    event = str(alert.event)
    head = [event if not test or "test" in event.lower() else f"TEST: {event}"]
    if place_label:
        head.append(f"Watched place: {place_label}")
    paragraphs.append(_NL.join(head))
    lead = [reflow(alert.headline)] if alert.headline else []
    ends = when_text(alert.ends)
    if ends:
        lead.append(f"Ends: {ends}")
    paragraphs.append(_NL.join(lead))
    if alert.description:
        paragraphs.append(reflow(alert.description))
    if alert.instruction:
        paragraphs.append("Instructions:" + _NL + reflow(alert.instruction))

    facts = [f"Area: {alert.area_description}"] if alert.area_description else []
    grades = [
        f"{name} {value}"
        for name, value in (
            ("Severity", alert.severity),
            ("urgency", alert.urgency),
            ("certainty", alert.certainty),
        )
        if value
    ]
    if grades:
        facts.append(", ".join(grades) + ".")
    issued = when_text(getattr(alert, "sent", ""))
    effective = when_text(alert.effective)
    facts += [
        f"{name}: {text}"
        for name, text in (
            ("Issued", issued),
            ("Effective", "" if effective == issued else effective),
            ("Begins", when_text(alert.onset)),
            ("Message expires", when_text(alert.expires)),
        )
        if text
    ]
    paragraphs.append(_NL.join(facts))
    credit = getattr(alert, "credit", "")
    if credit:
        paragraphs.append(reflow(credit))
    elif alert.sender_name:
        paragraphs.append(f"Sent by {alert.sender_name}.")
    return (_NL * 2).join(p for p in paragraphs if p)


def sample_test_alert(severity: str = "Severe") -> Any:
    """The sample alert Weather > Test Alert shows, clearly marked as a test."""
    from quill.core.weather.models import WeatherAlert

    return WeatherAlert(
        id="quill-weather-test-alert",
        event="Test Alert",
        severity=severity,
        urgency="Expected",
        certainty="Observed",
        headline="This is a TEST of Quill Weather alerts. No action is needed.",
        description=(
            "This window shows how a real alert from the National Weather Service "
            "appears: its event, area, severity and times, then its full description "
            "and instructions in the Weather Service's own words."
        ),
        instruction=(
            "This is only a test. When a real alert is issued, its official "
            "instructions appear here. Follow them."
        ),
        area_description="Your area (test)",
        sender_name="Quill Weather (test)",
    )
