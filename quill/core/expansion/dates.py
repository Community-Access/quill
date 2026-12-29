"""One date engine for every expansion: formats, named formats and date maths.

Abbreviations and snippets used to disagree about ``${date}`` -- "December 28,
2026" in one, "2026-12-28" in the other (parity item 2.5). This module is the
one meaning, used by abbreviations, snippets, Quick Insert, QUILL Lite and Quill
Inkwell alike:

``${date}``
    The long date exactly as abbreviations have always typed it
    ("December 08, 2026"): a library written years ago types what it typed.
``${time}`` / ``${datetime}``
    Likewise unchanged ("09:05 AM", and the two together).
``${date:yyyy-MM-dd}``, ``${date:dddd d MMMM}``, ``${time:HH:mm}``
    A pattern in the letters Windows itself uses for its date formats
    (:data:`PATTERN_LETTERS`), not Python's ``%`` codes. Text in single quotes
    is typed as it is: ``${date:'Week of' d MMMM}``.
``${date:short}``, ``${date:long}``, ``${time:short}``, ``${time:long}``
    The formats chosen in the Windows region settings. ``${date:iso}`` is
    ``yyyy-MM-dd`` everywhere.
``${time:12-hour}``, ``${time:24-hour}``
    The two clocks by name: "2:30 PM" (``h:mm tt``) and "14:30" (``HH:mm``).
    ``${datetime:12-hour}`` and ``${datetime:24-hour}`` put the long date first.
    The bare ``${time}`` and ``${datetime}`` follow the plain time style
    (:func:`set_plain_time_style`), which is "as before" until somebody
    chooses: nothing anyone already wrote types differently.
``${date+7d}``, ``${date-1m}``, ``${date+2 workdays}``, ``${time+30 minutes}``
    Date maths. Units are words or their first letter: ``d``/``days``,
    ``w``/``weeks``, ``m``/``months``, ``y``/``years``, ``workdays``,
    ``h``/``hours`` and ``minutes``. A month step that lands past the end of a
    short month stops on its last day.
``${date:next monday}``, ``${date:last friday}``, ``${date:tomorrow}``
    A day named in words. Any of these takes a format after it:
    ``${date+7d:yyyy-MM-dd}`` or ``${date:next monday; format=dddd d MMMM}``.

Pure and wx-free. The region formats are read through :func:`region_pattern`,
which asks Windows once and falls back to United States English anywhere else.
"""

from __future__ import annotations

import calendar
import datetime
import functools
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.error_codes import CodedError

#: The long date abbreviations have always typed for ``${date}`` (it was
#: ``strftime("%B %d, %Y")``), in this module's pattern letters.
LEGACY_DATE_PATTERN = "MMMM dd, yyyy"
#: ``${time}`` as abbreviations have always typed it (``%I:%M %p``).
LEGACY_TIME_PATTERN = "hh:mm tt"
#: ``${datetime}`` (``%B %d, %Y %I:%M %p``).
LEGACY_DATETIME_PATTERN = LEGACY_DATE_PATTERN + " " + LEGACY_TIME_PATTERN

#: What the bare ``${time}`` (and the time in a bare ``${datetime}``) types:
#: ``as_before`` keeps each product's old meaning (an abbreviation's 09:05 AM,
#: a snippet's 14:30), ``12-hour`` is 2:30 PM, ``24-hour`` is 14:30 and
#: ``windows`` is the short time chosen in the Windows region settings.
PLAIN_TIME_STYLES: tuple[str, ...] = ("as_before", "12-hour", "24-hour", "windows")

#: The two clocks by name, for ``${time:12-hour}`` and the plain time style.
TWELVE_HOUR_PATTERN = "h:mm tt"
TWENTY_FOUR_HOUR_PATTERN = "HH:mm"

_plain_time_style = "as_before"


def set_plain_time_style(style: str) -> str:
    """Choose what the bare ``${time}`` types, for this process; returns the
    style kept (an unknown one is ``as_before``)."""
    global _plain_time_style
    _plain_time_style = style if style in PLAIN_TIME_STYLES else "as_before"
    return _plain_time_style


def plain_time_style() -> str:
    """The plain time style in effect (:data:`PLAIN_TIME_STYLES`)."""
    return _plain_time_style


def plain_time_pattern(as_before: str = "hh:mm tt") -> str | None:
    """The pattern a bare ``${time}`` takes under the plain time style, or
    None for *as before*, when the caller's own meaning (*as_before*) stands."""
    style = _plain_time_style
    if style == "12-hour":
        return TWELVE_HOUR_PATTERN
    if style == "24-hour":
        return TWENTY_FOUR_HOUR_PATTERN
    if style == "windows":
        return region_pattern("short time")
    return None


#: Every pattern letter, with what it types, for the Insert Variable help and
#: the user guide. Runs of one letter choose the width.
PATTERN_LETTERS: tuple[tuple[str, str], ...] = (
    ("d", "day of the month, 8"),
    ("dd", "day of the month, two digits, 08"),
    ("ddd", "short day name, Tue"),
    ("dddd", "day name, Tuesday"),
    ("M", "month number, 12"),
    ("MM", "month number, two digits, 03"),
    ("MMM", "short month name, Dec"),
    ("MMMM", "month name, December"),
    ("yy", "year, two digits, 26"),
    ("yyyy", "year, 2026"),
    ("h", "hour, 12-hour clock, 9"),
    ("hh", "hour, 12-hour clock, two digits, 09"),
    ("H", "hour, 24-hour clock, 21"),
    ("HH", "hour, 24-hour clock, two digits, 09"),
    ("m", "minutes, 5"),
    ("mm", "minutes, two digits, 05"),
    ("s", "seconds, 7"),
    ("ss", "seconds, two digits, 07"),
    ("t", "A or P"),
    ("tt", "AM or PM"),
)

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
_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")

_PATTERN_TOKEN = re.compile(r"'([^']*)'|([dMyhHmst])\2*")


def format_moment(moment: datetime.datetime, pattern: str) -> str:
    """*moment* written with a Windows-style *pattern* (``dddd d MMMM yyyy``)."""
    out: list[str] = []
    position = 0
    for match in _PATTERN_TOKEN.finditer(pattern):
        out.append(pattern[position : match.start()])
        position = match.end()
        if match.group(0).startswith("'"):
            # '' is a quote mark, as in Windows' own formats.
            out.append(match.group(1) if match.group(1) else "'")
            continue
        out.append(_letter_run(moment, match.group(0)))
    out.append(pattern[position:])
    return "".join(out)


def _letter_run(moment: datetime.datetime, run: str) -> str:
    letter, width = run[0], len(run)
    hour12 = moment.hour % 12 or 12
    if letter == "d":
        if width >= 4:
            return _DAYS[moment.weekday()]
        if width == 3:
            return _DAYS[moment.weekday()][:3]
        return f"{moment.day:0{width}d}"
    if letter == "M":
        if width >= 4:
            return _MONTHS[moment.month - 1]
        if width == 3:
            return _MONTHS[moment.month - 1][:3]
        return f"{moment.month:0{width}d}"
    if letter == "y":
        if width in (1, 2):
            return f"{moment.year % 100:0{width}d}"
        return f"{moment.year:0{width}d}"
    if letter == "h":
        return f"{hour12:0{min(width, 2)}d}"
    if letter == "H":
        return f"{moment.hour:0{min(width, 2)}d}"
    if letter == "m":
        return f"{moment.minute:0{min(width, 2)}d}"
    if letter == "s":
        return f"{moment.second:0{min(width, 2)}d}"
    # t / tt
    marker = "AM" if moment.hour < 12 else "PM"
    return marker[:1] if width == 1 else marker


# -- region formats ---------------------------------------------------------

#: What each named format falls back to where Windows cannot be asked.
_REGION_FALLBACKS: dict[str, str] = {
    "short date": "M/d/yyyy",
    "long date": "dddd, MMMM d, yyyy",
    "short time": "h:mm tt",
    "long time": "h:mm:ss tt",
}

_LOCALE_CODES: dict[str, int] = {
    "short date": 0x1F,  # LOCALE_SSHORTDATE
    "long date": 0x20,  # LOCALE_SLONGDATE
    "short time": 0x79,  # LOCALE_SSHORTTIME
    "long time": 0x1003,  # LOCALE_STIMEFORMAT
}


def _windows_region_pattern(name: str) -> str:
    if sys.platform != "win32":
        return ""
    try:
        import ctypes  # noqa: PLC0415 - only on Windows, only once per format

        buffer = ctypes.create_unicode_buffer(128)
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        if kernel32.GetLocaleInfoEx(None, _LOCALE_CODES[name], buffer, 128):
            return str(buffer.value)
    except Exception:  # noqa: BLE001 - an unreadable region is the fallback
        return ""
    return ""


#: Replaced in tests; the real one asks Windows once per format.
region_provider: Callable[[str], str] = functools.lru_cache(maxsize=8)(_windows_region_pattern)


def region_pattern(name: str) -> str:
    """The Windows region's pattern for ``short date``, ``long date``,
    ``short time`` or ``long time``."""
    return region_provider(name) or _REGION_FALLBACKS[name]


# -- date maths -------------------------------------------------------------

_UNITS: dict[str, str] = {
    "d": "days",
    "day": "days",
    "days": "days",
    "w": "weeks",
    "week": "weeks",
    "weeks": "weeks",
    "m": "months",
    "month": "months",
    "months": "months",
    "y": "years",
    "year": "years",
    "years": "years",
    "workday": "workdays",
    "workdays": "workdays",
    "h": "hours",
    "hour": "hours",
    "hours": "hours",
    "min": "minutes",
    "mins": "minutes",
    "minute": "minutes",
    "minutes": "minutes",
}

_OFFSET = re.compile(r"\s*([+-])\s*(\d{1,5})\s*([A-Za-z]+)")


class DateSyntaxError(CodedError, ValueError):
    """A date token that cannot be read; ``args[0]`` is said to the user."""

    code = "QUILL-CORE-EXPANSION-DATE-SYNTAX"
    user_hint = "Correct the date in the entry; the user guide lists every form."


def add_months(moment: datetime.datetime, months: int) -> datetime.datetime:
    """*moment* moved by whole months, stopping on a short month's last day."""
    index = moment.year * 12 + (moment.month - 1) + months
    year, month = divmod(index, 12)
    last = calendar.monthrange(year, month + 1)[1]
    return moment.replace(year=year, month=month + 1, day=min(moment.day, last))


def add_workdays(moment: datetime.datetime, count: int) -> datetime.datetime:
    """*moment* moved by *count* Monday-to-Friday days (backwards when negative)."""
    step = 1 if count >= 0 else -1
    remaining = abs(count)
    while remaining:
        moment += datetime.timedelta(days=step)
        if moment.weekday() < 5:
            remaining -= 1
    return moment


def apply_offsets(moment: datetime.datetime, text: str) -> datetime.datetime:
    """Apply every ``+7d`` / ``-1 month`` / ``+2 workdays`` step in *text*.

    Raises :class:`DateSyntaxError` for anything else, so a typo is said when the
    entry is saved rather than typed as a wrong date.
    """
    position = 0
    stripped = text.strip()
    while position < len(stripped):
        match = _OFFSET.match(stripped, position)
        if match is None:
            raise DateSyntaxError(f"'{stripped[position:].strip()}' is not a date step")
        sign, amount_text, unit_text = match.groups()
        unit = _UNITS.get(unit_text.lower())
        if unit is None:
            raise DateSyntaxError(f"'{unit_text}' is not a unit of time")
        amount = int(amount_text) * (1 if sign == "+" else -1)
        if unit == "days":
            moment += datetime.timedelta(days=amount)
        elif unit == "weeks":
            moment += datetime.timedelta(weeks=amount)
        elif unit == "months":
            moment = add_months(moment, amount)
        elif unit == "years":
            moment = add_months(moment, amount * 12)
        elif unit == "workdays":
            moment = add_workdays(moment, amount)
        elif unit == "hours":
            moment += datetime.timedelta(hours=amount)
        else:
            moment += datetime.timedelta(minutes=amount)
        position = match.end()
    return moment


_RELATIVE_DAY = re.compile(r"^(next|last|this)\s+([a-z]+)$")
_DAY_NAMES = {name.lower(): index for index, name in enumerate(_DAYS)}
_DAY_NAMES.update({name.lower()[:3]: index for index, name in enumerate(_DAYS)})


def relative_day(moment: datetime.datetime, phrase: str) -> datetime.datetime | None:
    """``today``, ``tomorrow``, ``yesterday``, ``next monday``, ``last friday``,
    ``this friday`` -- or None when *phrase* is not one of them."""
    words = " ".join(phrase.lower().split())
    if words == "today":
        return moment
    if words == "tomorrow":
        return moment + datetime.timedelta(days=1)
    if words == "yesterday":
        return moment - datetime.timedelta(days=1)
    match = _RELATIVE_DAY.match(words)
    if match is None or match.group(2) not in _DAY_NAMES:
        return None
    which, target = match.group(1), _DAY_NAMES[match.group(2)]
    today = moment.weekday()
    if which == "next":
        return moment + datetime.timedelta(days=(target - today - 1) % 7 + 1)
    if which == "last":
        return moment - datetime.timedelta(days=(today - target - 1) % 7 + 1)
    return moment + datetime.timedelta(days=(target - today) % 7)


# -- tokens -------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class DateToken:
    """A parsed ``${date...}``, ``${time...}`` or ``${datetime...}``."""

    kind: str
    offsets: str = ""
    #: A relative day phrase (``next monday``), when there is one.
    phrase: str = ""
    #: The pattern to write it with, already resolved from a named format.
    pattern: str = ""

    def render(self, now: datetime.datetime) -> str:
        moment = now
        if self.phrase:
            moved = relative_day(moment, self.phrase)
            if moved is None:  # pragma: no cover - parse refuses this
                raise DateSyntaxError(f"'{self.phrase}' is not a day")
            moment = moved
        moment = apply_offsets(moment, self.offsets)
        return format_moment(moment, self.pattern)


#: ``${date...}`` and friends, for substitution: the keyword, then anything up
#: to the closing brace that does not open another token.
DATE_TOKEN = re.compile(r"\$\{(datetime|date|time)((?:[+\-:;\s][^{}]*)?)\}")

_NAMED: dict[tuple[str, str], str] = {
    ("date", "short"): "short date",
    ("date", "long"): "long date",
    ("time", "short"): "short time",
    ("time", "long"): "long time",
    ("datetime", "short"): "short date+short time",
    ("datetime", "long"): "long date+long time",
}

_CLOCKS: dict[str, str] = {
    "12-hour": TWELVE_HOUR_PATTERN,
    "12 hour": TWELVE_HOUR_PATTERN,
    "24-hour": TWENTY_FOUR_HOUR_PATTERN,
    "24 hour": TWENTY_FOUR_HOUR_PATTERN,
}

_DEFAULT_PATTERNS = {
    "date": LEGACY_DATE_PATTERN,
    "time": LEGACY_TIME_PATTERN,
    "datetime": LEGACY_DATETIME_PATTERN,
}


def named_pattern(kind: str, name: str) -> str | None:
    """The pattern a named format (``short``, ``long``, ``iso``) stands for."""
    lowered = name.strip().lower()
    if lowered == "iso":
        return {"date": "yyyy-MM-dd", "time": "HH:mm", "datetime": "yyyy-MM-dd HH:mm"}[kind]
    clock = _CLOCKS.get(lowered)
    if clock is not None and kind != "date":
        return clock if kind == "time" else LEGACY_DATE_PATTERN + " " + clock
    key = _NAMED.get((kind, lowered))
    if key is None:
        return None
    return " ".join(region_pattern(part) for part in key.split("+"))


def resolve_pattern(kind: str, text: str) -> str:
    """A format option's text as a pattern: a named format, or the pattern itself."""
    named = named_pattern(kind, text)
    return named if named is not None else text


def parse_date_token(kind: str, rest: str) -> DateToken:
    """Read what follows ``date`` / ``time`` / ``datetime`` inside the braces.

    ``rest`` is ``""``, ``"+7d"``, ``":yyyy-MM-dd"``, ``"+7d:short"``,
    ``":next monday"``, ``":next monday; format=dddd"`` and so on.
    """
    options = ""
    if ";" in rest:
        rest, options = rest.split(";", 1)
    offsets, _colon, spec = rest.partition(":")
    pattern = ""
    phrase = ""
    spec = spec.strip()
    if spec:
        probe = datetime.datetime(2000, 1, 3)
        head, colon, tail = spec.partition(":")
        if relative_day(probe, spec) is not None:
            phrase = spec
        elif colon and relative_day(probe, head) is not None:
            # ${date:next monday:dddd d} -- a named day, then its pattern.
            phrase, pattern = head.strip(), resolve_pattern(kind, tail.strip())
        else:
            pattern = resolve_pattern(kind, spec)
        if phrase and kind == "time":
            raise DateSyntaxError("a time cannot name a day; use date or datetime")
    for option in options.split(";"):
        name, _eq, value = option.partition("=")
        if name.strip().lower() == "format" and value.strip():
            pattern = resolve_pattern(kind, value.strip())
        elif name.strip():
            raise DateSyntaxError(f"'{name.strip()}' is not a date option; try format=")
    token = DateToken(
        kind=kind,
        offsets=offsets.strip(),
        phrase=phrase,
        pattern=pattern or _bare_pattern(kind),
    )
    # Read the steps now, so a mistake is found before anything is typed.
    apply_offsets(datetime.datetime(2000, 1, 3), token.offsets)
    return token


def _bare_pattern(kind: str) -> str:
    """The pattern a token with no format takes: the old one, unless the plain
    time style says otherwise for a time or a date and time."""
    clock = plain_time_pattern() if kind != "date" else None
    if clock is None:
        return _DEFAULT_PATTERNS[kind]
    return clock if kind == "time" else LEGACY_DATE_PATTERN + " " + clock


def render_token(kind: str, rest: str, now: datetime.datetime | None = None) -> str:
    """The text one date token types at *now* (default: this moment)."""
    return parse_date_token(kind, rest).render(now or datetime.datetime.now())


def resolve_dates(text: str, now: datetime.datetime | None = None) -> str:
    """Every date, time and datetime token in *text*, written out.

    A token that cannot be read is left exactly as written, so the mistake is
    visible in what arrives rather than silently becoming a wrong date; the
    manager reports it in words when the entry is saved
    (:func:`date_problems`).
    """
    moment = now or datetime.datetime.now()

    def _one(match: re.Match[str]) -> str:
        try:
            return render_token(match.group(1), match.group(2), moment)
        except DateSyntaxError:
            return match.group(0)

    return DATE_TOKEN.sub(_one, text)


def date_problems(text: str) -> list[str]:
    """Every date token in *text* that cannot be read, said in words."""
    problems: list[str] = []
    for match in DATE_TOKEN.finditer(text):
        try:
            parse_date_token(match.group(1), match.group(2))
        except DateSyntaxError as error:
            problems.append(f"{match.group(0)}: {error.args[0]}")
    return problems


def parse_date_answer(answer: str) -> datetime.date | None:
    """A date field's stored answer (``yyyy-MM-dd``), or None."""
    try:
        return datetime.date.fromisoformat(answer.strip())
    except ValueError:
        return None
