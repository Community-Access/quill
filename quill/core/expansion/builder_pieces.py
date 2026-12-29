"""The pieces a template is built from, said in words: the Template Builder's model.

A template is text the same every time with *pieces* in it that change: a
question, today's date, an optional section, a key to press. The Template
Builder (:mod:`quill.ui.template_builder_dialog`) lets a person put those pieces
in without ever typing ``${...}``; this module is what it means by a piece.

* :class:`Piece` -- one piece, by kind, with only the parts that kind uses.
* :func:`opening` / :func:`closing` / :func:`middle` -- the template code for a
  piece (a section has an opening, an ``${end}``, and an if may have an
  ``${else}`` between).
* :func:`piece_from_token` -- the other way: a ``${...}`` token read back into a
  piece, so a template written by hand can be opened in the builder. Anything it
  cannot model is kept as a ``code`` piece, exactly as written.
* :func:`describe` and :func:`marker` -- the piece in plain words, long for the
  pieces list ("Question: Customer name, one line, remembered") and short for
  the text box ("[Question: Customer name]").

Pure and wx-free. The syntax itself is :mod:`.template`'s; this module only
writes and reads it.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass

from quill.core.expansion import dates, keys
from quill.core.expansion.formatting import _mark as _format_mark
from quill.core.expansion.template import FIELD_KINDS, _parse_choices, _split_options, fold

#: Every kind of piece. ``code`` is a token the builder cannot model, kept as
#: written; it is never offered when adding.
KINDS: tuple[str, ...] = (
    "question",
    "when",
    "optional",
    "if",
    "calc",
    "repeat",
    "nested",
    "key",
    "format",
    "special",
    "code",
)
#: Kinds that open a section closed by ``${end}``.
SECTION_KINDS: frozenset[str] = frozenset({"optional", "if", "repeat", "format"})

#: A question's style -> the template keyword that asks it.
QUESTION_KEYWORDS: dict[str, str] = {
    "text": "field",
    "area": "area",
    "number": "number",
    "date": "datefield",
    "choice": "choice",
    "choices": "choices",
}
#: How each question style is said.
QUESTION_WORDS: dict[str, str] = {
    "text": "one line",
    "area": "several lines",
    "number": "a number",
    "date": "a date",
    "choice": "one choice",
    "choices": "several choices",
}
#: A multi-select's joining text, as written after ``join=``.
JOIN_WRITTEN: dict[str, str] = {", ": "", "\n": "new line", " ": "space"}

#: Formatting styles, as written, and how each is said.
FORMAT_WORDS: dict[str, str] = {
    "bold": "Bold",
    "italic": "Italic",
    "underline": "Underline",
    "link": "Link",
    "list": "Bulleted list",
    "numbered list": "Numbered list",
}
#: Things from elsewhere, and how each is said.
SPECIAL_WORDS: dict[str, str] = {
    "cursor": "Cursor goes here",
    "clipboard": "Clipboard",
    "username": "Your user name",
    "selection": "Selected text",
    "capture": "Pattern part",
}
_WHEN_WORDS: dict[str, str] = {
    "date": "Date",
    "time": "Time",
    "datetime": "Date and time",
    "day": "Day of the month",
    "month": "Month name",
    "year": "Year",
}

_OFFSET = re.compile(r"\s*([+-])\s*(\d{1,5})\s*([A-Za-z]+)")
_UNIT_WORDS: dict[str, str] = {
    "days": "day",
    "weeks": "week",
    "months": "month",
    "years": "year",
    "workdays": "workday",
    "hours": "hour",
    "minutes": "minute",
}

#: The text-box marker for an ``${else}``.
ELSE_MARKER = "[Otherwise]"


@dataclass(frozen=True, slots=True)
class Piece:
    """One piece of a template. Each kind uses only some of the parts.

    ``question``: *style* (``text`` ``area`` ``number`` ``date`` ``choice``
    ``choices``), *label*, *default*, *options*, *remember*, *join*, *places*,
    and for a date *pattern* (its default is a step or a day, in *default*).
    ``when``: *style* (``date`` ``time`` ``datetime`` ``day`` ``month``
    ``year``), *shift* (steps as written, ``+7d``), *day* (``next monday``),
    *pattern*. ``optional``: *label*, *default* ``no`` when it starts unchecked.
    ``if``: *label* (the question), *value* (the answer; empty is "answered at
    all"), *otherwise*. ``calc``: *value* (the formula), *places*. ``repeat``:
    *label*, *default* (rows to start with). ``nested``: *style* ``abbr`` or
    ``snippet``, *value* the name. ``key``: *style* ``key`` or ``wait``, *value*.
    ``format``: *style*, *value* (a link's address). ``special``: *style*,
    *value* (a capture's number). ``code``: *raw*, the token as written.
    """

    kind: str
    style: str = ""
    label: str = ""
    default: str = ""
    options: tuple[str, ...] = ()
    remember: bool = False
    join: str = ", "
    places: int | None = None
    shift: str = ""
    day: str = ""
    pattern: str = ""
    value: str = ""
    otherwise: bool = False
    raw: str = ""

    @property
    def is_section(self) -> bool:
        return self.kind in SECTION_KINDS


# -- writing ------------------------------------------------------------------


def _token(keyword: str, body: str = "", options: tuple[str, ...] = ()) -> str:
    inner = f"{keyword}:{body}" if body else keyword
    return "${" + inner + "".join(f"; {option}" for option in options) + "}"


def _question_code(piece: Piece) -> str:
    keyword = QUESTION_KEYWORDS.get(piece.style, "field")
    options: list[str] = []
    if piece.style in ("choice", "choices"):
        body = "|".join((piece.label, *piece.options))
        if piece.style == "choices" and JOIN_WRITTEN.get(piece.join, piece.join):
            options.append("join=" + JOIN_WRITTEN.get(piece.join, piece.join))
    else:
        body = piece.label + (f"={piece.default}" if piece.default else "")
        if piece.style == "number" and piece.places is not None:
            options.append(f"places={piece.places}")
        if piece.style == "date" and piece.pattern:
            options.append(f"format={piece.pattern}")
    if piece.remember:
        options.append("remember")
    return _token(keyword, body, tuple(options))


def _when_code(piece: Piece) -> str:
    if piece.style in ("day", "month", "year"):
        return "${" + piece.style + "}"
    rest = piece.shift.strip()
    if piece.day:
        rest += ":" + piece.day
        if piece.pattern:
            rest += "; format=" + piece.pattern
    elif piece.pattern:
        rest += ":" + piece.pattern
    return "${" + (piece.style or "date") + rest + "}"


def opening(piece: Piece) -> str:  # noqa: PLR0911 - one branch per kind
    """The code a piece starts with: the whole of it, unless it is a section."""
    kind = piece.kind
    if kind == "question":
        return _question_code(piece)
    if kind == "when":
        return _when_code(piece)
    if kind == "optional":
        return _token("optional", piece.label + ("=no" if fold(piece.default) == "no" else ""))
    if kind == "if":
        return _token("if", piece.label + (f"={piece.value}" if piece.value else ""))
    if kind == "repeat":
        rows = piece.default if piece.default not in ("", "1") else ""
        return _token("repeat", piece.label + (f"={rows}" if rows else ""))
    if kind == "calc":
        places = (f"places={piece.places}",) if piece.places is not None else ()
        return _token("calc", piece.value, places)
    if kind in ("nested", "key"):
        return _token(piece.style, piece.value)
    if kind == "format":
        return _token("link", piece.value) if piece.style == "link" else _token(piece.style)
    if kind == "special":
        return _token("capture", piece.value) if piece.style == "capture" else _token(piece.style)
    return piece.raw


def closing(piece: Piece) -> str:
    """The code that closes a section; empty for anything else."""
    return "${end}" if piece.is_section else ""


def middle(piece: Piece) -> str:
    """The ``${else}`` of an if with other text for when it is not."""
    return "${else}" if piece.kind == "if" and piece.otherwise else ""


# -- reading ------------------------------------------------------------------


def _places(raw: str | None) -> int | None:
    if raw is None or not raw.strip().isdigit():
        return None
    return min(int(raw.strip()), 10)


def _join(raw: str | None) -> str:
    if raw is None:
        return ", "
    words = fold(raw)
    if words in ("new line", "newline", "line"):
        return "\n"
    if words == "space":
        return " "
    return raw.lstrip() if raw.strip() else raw


def _question(keyword: str, body: str) -> Piece | None:
    style = FIELD_KINDS[keyword]
    main, options = _split_options(body, frozenset({"remember", "join", "format", "places"}))
    remember = "remember" in options
    if style in ("choice", "choices"):
        label, _bar, rest = main.partition("|")
        if not label.strip():
            return None
        return Piece(
            "question",
            style,
            label.strip(),
            options=_parse_choices(rest),
            remember=remember,
            join=_join(options.get("join")) if style == "choices" else ", ",
        )
    label, _eq, default = main.partition("=")
    if not label.strip():
        return None
    return Piece(
        "question",
        style,
        label.strip(),
        default.strip(),
        remember=remember,
        places=_places(options.get("places")) if style == "number" else None,
        pattern=options.get("format", "").strip() if style == "date" else "",
    )


def _when(kind: str, rest: str) -> Piece | None:
    try:
        dates.parse_date_token(kind, rest)
    except dates.DateSyntaxError:
        return None
    head, _semi, options = rest.partition(";")
    offsets, _colon, spec = head.partition(":")
    spec = spec.strip()
    pattern = ""
    day = ""
    if spec:
        probe = datetime.datetime(2000, 1, 3)
        first, colon, tail = spec.partition(":")
        if dates.relative_day(probe, spec) is not None:
            day = spec
        elif colon and dates.relative_day(probe, first) is not None:
            day, pattern = first.strip(), tail.strip()
        else:
            pattern = spec
    for option in options.split(";") if options else ():
        name, _eq, value = option.partition("=")
        if name.strip().lower() == "format":
            pattern = value.strip()
    return Piece("when", kind, shift=offsets.strip(), day=day, pattern=pattern)


def _section(word: str, body: str) -> Piece | None:
    if word == "if":
        name, equals, value = body.partition("=")
        if not name.strip():
            return None
        return Piece("if", label=name.strip(), value=value.strip() if equals else "")
    argument, _eq, default = body.partition("=")
    if not argument.strip():
        return None
    default = default.strip()
    if word == "optional":
        unchecked = fold(default) in ("no", "off", "false", "unticked")  # template_fill's words
        return Piece("optional", label=argument.strip(), default="no" if unchecked else "")
    rows = default if default.isdigit() and int(default) > 0 else "1"
    return Piece("repeat", label=argument.strip(), default=rows)


def _format(content: str) -> Piece | None:
    mark = _format_mark(content)
    if mark is None or mark[0] == "end":
        return None
    if mark[0] == "link":
        return Piece("format", "link", value=mark[1])
    keyword = " ".join(content.split()).casefold()
    return Piece("format", "list" if keyword == "bullet list" else keyword)


def piece_from_token(raw: str) -> Piece:  # noqa: PLR0911 - one branch per kind
    """A ``${...}`` token as a piece; one the builder cannot model is ``code``.

    ``${else}`` and ``${end}`` are not pieces of their own -- they belong to the
    section around them -- so on their own they come back as ``code`` too.
    """
    code = Piece("code", raw=raw)
    if not (raw.startswith("${") and raw.endswith("}")):
        return code
    content = raw[2:-1]
    keyword, colon, body = content.partition(":")
    word = fold(keyword)
    if colon and word in FIELD_KINDS:
        return _question(word, body) or code
    if colon and word == "calc":
        expression, options = _split_options(body, frozenset({"places"}))
        return Piece("calc", value=expression.strip(), places=_places(options.get("places")))
    if colon and word in ("optional", "if", "repeat"):
        return _section(word, body) or code
    formatted = _format(content)
    if formatted is not None:
        return formatted
    date_match = dates.DATE_TOKEN.fullmatch(raw)
    if date_match is not None:
        return _when(date_match.group(1), date_match.group(2)) or code
    if not colon and word in ("day", "month", "year"):
        return Piece("when", word)
    if not colon and word in ("cursor", "clipboard", "username", "selection"):
        return Piece("special", word)
    if colon and word == "capture" and body.strip().isdigit():
        return Piece("special", "capture", value=body.strip())
    if colon and word in ("abbr", "snippet") and body.strip():
        return Piece("nested", word, value=body.strip())
    if colon and word == "key":
        try:
            keys.parse_key(body)
        except keys.KeySyntaxError:
            return code
        return Piece("key", "key", value=body.strip())
    if colon and word == "wait":
        try:
            keys.parse_wait(body)
        except keys.KeySyntaxError:
            return code
        return Piece("key", "wait", value=body.strip())
    return code


# -- saying -------------------------------------------------------------------


def _plural(amount: int, unit: str) -> str:
    word = _UNIT_WORDS.get(unit, unit)
    return f"{amount} {word}" + ("" if amount == 1 else "s")


def shift_words(shift: str, *, time: bool = False) -> str:
    """``+7d`` -> "7 days from today"; ``-1 month`` -> "1 month before today"."""
    parts: list[str] = []
    for match in _OFFSET.finditer(shift):
        sign, amount, unit = match.groups()
        name = dates._UNITS.get(unit.lower(), unit)
        parts.append(_plural(int(amount), name) + (" from" if sign == "+" else " before"))
    if not parts:
        return ""
    return " and ".join(parts) + (" now" if time else " today")


def day_words(day: str) -> str:
    """``next monday`` -> "next Monday"."""
    words = day.split()
    return " ".join(w.capitalize() if fold(w) in dates._DAY_NAMES else w.lower() for w in words)


def _pattern_words(style: str, pattern: str) -> str:
    named = fold(pattern)
    if not pattern:
        return ""
    if named in ("short", "long"):
        return f"your Windows {named} {'time' if style == 'time' else 'date'}"
    if named == "iso":
        return "year, month and day in numbers"
    return f"the pattern {pattern}"


def when_example(piece: Piece, now: datetime.datetime | None = None) -> str:
    """What a date or time piece types at *now*, or ``""`` if it cannot be read."""
    moment = now or datetime.datetime.now()
    code = _when_code(piece)
    if piece.style in ("day", "month", "year"):
        values = {
            "day": str(moment.day),
            "month": moment.strftime("%B"),
            "year": str(moment.year),
        }
        return values[piece.style]
    return "" if dates.date_problems(code) else dates.resolve_dates(code, moment)


def start_words(default: str) -> str:
    """A date question's start in words: "today", "next Monday", "7 days from today"."""
    if not default.strip():
        return "today"
    if dates.relative_day(datetime.datetime(2000, 1, 3), default) is not None:
        return day_words(default)
    return shift_words(default) or default


def _when_short(piece: Piece) -> str:
    noun = _WHEN_WORDS.get(piece.style, "Date")
    when = day_words(piece.day) if piece.day else ""
    steps = shift_words(piece.shift, time=piece.style == "time")
    detail = ", ".join(part for part in (when, steps) if part)
    if piece.style == "date" and not detail:
        return "Today's date"
    return f"{noun}, {detail}" if detail else noun


def formula_words(formula: str) -> str:
    """``Quantity*Price`` -> "Quantity times Price"."""
    text = re.sub(r"\bsum\(\s*([^()]*?)\s*\)", r"the total of \1", formula)
    for symbol, words in (("*", " times "), ("/", " divided by "), ("+", " plus ")):
        text = text.replace(symbol, words)
    text = re.sub(r"(?<=\S)\s*-\s*(?=\S)", " minus ", text)
    return " ".join(text.split())


def _question_long(piece: Piece) -> str:
    parts = [f"Question: {piece.label}", QUESTION_WORDS.get(piece.style, "one line")]
    if piece.style in ("choice", "choices") and piece.options:
        joiner = " or " if piece.style == "choice" else " and "
        shown = list(piece.options)
        listed = ", ".join(shown[:-1]) + joiner + shown[-1] if len(shown) > 1 else shown[0]
        parts.append(f"from {listed}")
    elif piece.style == "date":
        parts.append(f"starting {start_words(piece.default)}")
    elif piece.default:
        parts.append(f"starts with {piece.default}")
    if piece.remember:
        parts.append("remembered")
    return ", ".join(parts)


def describe(piece: Piece, now: datetime.datetime | None = None) -> str:  # noqa: PLR0911
    """The piece in plain words, for the pieces list."""
    kind = piece.kind
    if kind == "question":
        return _question_long(piece)
    if kind == "when":
        example = when_example(piece, now)
        written = _pattern_words(piece.style, piece.pattern)
        tail = f", written as {written}" if written else ""
        return _when_short(piece) + tail + (f", such as {example}" if example else "")
    if kind == "optional":
        start = "unchecked" if piece.default == "no" else "checked"
        return f"Optional section: {piece.label}, {start} at first"
    if kind == "if":
        other = ", with other text otherwise" if piece.otherwise else ""
        return f"Section used when {_condition_words(piece)}{other}"
    if kind == "repeat":
        rows = int(piece.default) if piece.default.isdigit() else 1
        return f"Repeated rows: {piece.label}, starting with {rows} row" + ("s" * (rows != 1))
    if kind == "calc":
        places = f", {piece.places} decimal places" if piece.places is not None else ""
        return f"Calculation: {formula_words(piece.value)}{places}"
    return _other_words(piece, long=True)


def _condition_words(piece: Piece) -> str:
    if piece.value:
        return f"{piece.label} is {piece.value}"
    return f"{piece.label} is checked or answered"


def _other_words(piece: Piece, *, long: bool) -> str:
    kind = piece.kind
    if kind == "nested":
        return ("Abbreviation: " if piece.style == "abbr" else "Snippet: ") + piece.value
    if kind == "key" and piece.style == "wait":
        return f"Wait {piece.value} milliseconds"
    if kind == "key":
        try:
            spoken = keys.parse_key(piece.value).spoken
        except keys.KeySyntaxError:  # pragma: no cover - piece_from_token refuses it
            spoken = piece.value
        return f"Press {spoken}" + (", Quick Insert only" if long else "")
    if kind == "format":
        if piece.style == "link":
            return f"Link to {piece.value}"
        return FORMAT_WORDS.get(piece.style, piece.style)
    if kind == "special":
        words = SPECIAL_WORDS.get(piece.style, piece.style)
        return f"{words} {piece.value}" if piece.style == "capture" else words
    return f"Code: {piece.raw[2:-1] if piece.raw.startswith('${') else piece.raw}"


def marker(piece: Piece) -> str:  # noqa: PLR0911 - one branch per kind
    """The short words that stand for the piece in the text box: "[Question: Name]"."""
    kind = piece.kind
    if kind == "question":
        return f"[Question: {piece.label}]"
    if kind == "when":
        return f"[{_when_short(piece)}]"
    if kind == "optional":
        return f"[Optional: {piece.label}]"
    if kind == "if":
        return f"[When {_condition_words(piece)}]"
    if kind == "repeat":
        return f"[Rows: {piece.label}]"
    if kind == "calc":
        return f"[Calculation: {formula_words(piece.value)}]"
    return f"[{_other_words(piece, long=False)}]"


def end_marker(piece: Piece) -> str:
    """The words that close a section in the text box: "[End of Optional: Extra]"."""
    return f"[End of {marker(piece)[1:-1]}]"


__all__ = [
    "ELSE_MARKER",
    "FORMAT_WORDS",
    "JOIN_WRITTEN",
    "KINDS",
    "QUESTION_KEYWORDS",
    "QUESTION_WORDS",
    "SECTION_KINDS",
    "SPECIAL_WORDS",
    "Piece",
    "closing",
    "day_words",
    "describe",
    "end_marker",
    "formula_words",
    "marker",
    "middle",
    "opening",
    "piece_from_token",
    "shift_words",
    "start_words",
    "when_example",
]
