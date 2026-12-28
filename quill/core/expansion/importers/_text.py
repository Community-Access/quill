"""Shared reading and translation helpers for the importers.

Three jobs every importer needs and none should do its own way:

- :func:`decode_text` -- bytes to text, whatever the other program saved, with
  a remark when it had to guess.
- :func:`render_date_parts` -- the date and time pieces Inkwell can type
  (``${date}``, ``${time}``, ``${datetime}``, ``${year}``, ``${month}``,
  ``${day}``), from a list of parts each importer builds from its own
  date language. A format with any part Inkwell cannot type is refused by
  name rather than approximated: a date that comes out "nearly" right is the
  worst kind of wrong, because nobody hears it.
- :func:`load_json` -- JSON with the size and nesting already bounded.

Pure; nothing here touches the disk.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence

from quill.core.expansion.importers.model import MAX_FILE_BYTES, ImportRefusedError

# -- text -------------------------------------------------------------------

_BOMS: tuple[tuple[bytes, str], ...] = (
    (b"\xef\xbb\xbf", "utf-8"),
    (b"\xff\xfe", "utf-16-le"),
    (b"\xfe\xff", "utf-16-be"),
)

#: Said once in a report when a file was not UTF-8 and was read as the older
#: Windows encoding instead.
LEGACY_ENCODING_WARNING = (
    "This file was not saved as UTF-8, so it was read as Windows Western text. "
    "Accented letters may need checking."
)


def too_large(source_name: str) -> ImportRefusedError:
    """The refusal for a file larger than any snippet library could be."""
    megabytes = MAX_FILE_BYTES // (1024 * 1024)
    return ImportRefusedError(
        f"{source_name} is larger than {megabytes} MB, which is far more than "
        "a snippet library needs, so it was not read."
    )


def check_size(data: bytes, source_name: str) -> None:
    """Refuse *data* when it is larger than any snippet library could be."""
    if len(data) > MAX_FILE_BYTES:
        raise too_large(source_name)


def decode_text(data: bytes, source_name: str) -> tuple[str, str]:
    """``(text, warning)``: *data* decoded, and a remark if the encoding was a guess.

    A byte-order mark is believed; otherwise strict UTF-8 is tried, then the
    Windows Western code page that older Windows programs save in. A file with
    NUL bytes and no UTF-16 mark is not text at all, and is refused rather
    than read as nonsense.
    """
    check_size(data, source_name)
    for bom, encoding in _BOMS:
        if data.startswith(bom):
            try:
                return data[len(bom) :].decode(encoding), ""
            except UnicodeDecodeError as exc:
                raise ImportRefusedError(
                    f"{source_name} says it is {encoding.upper()} text but is damaged."
                ) from exc
    if b"\x00" in data:
        raise ImportRefusedError(f"{source_name} is not a text file.")
    try:
        return data.decode("utf-8"), ""
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1252"), LEGACY_ENCODING_WARNING
    except UnicodeDecodeError as exc:
        raise ImportRefusedError(f"{source_name} is not readable text.") from exc


def load_json(text: str, source_name: str) -> object:
    """Parse *text* as JSON, turning every failure into a plain refusal."""
    try:
        return json.loads(text)
    except RecursionError as exc:
        raise ImportRefusedError(f"{source_name} is nested too deeply to read.") from exc
    except ValueError as exc:
        raise ImportRefusedError(f"{source_name} is not valid JSON: {exc}.") from exc


def as_text(value: object) -> str:
    """A JSON or YAML scalar as text; anything else (a list, a map) as ``""``."""
    if isinstance(value, bool):
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    return ""


def normalise_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


# -- dates ------------------------------------------------------------------

#: Date and time parts every importer translates its own format letters into.
YEAR = "year"
MONTH_NAME = "month name"
DAY = "day"
DAY_PADDED = "day, two digits"
HOUR12_PADDED = "hour, 12-hour clock, two digits"
MINUTE_PADDED = "minutes, two digits"
AMPM = "AM or PM"

#: A date part, or literal text. Literals are tagged so a literal "year"
#: can never be mistaken for the part.
DatePart = tuple[str, str]


def part(name: str) -> DatePart:
    return ("part", name)


def literal(text: str) -> DatePart:
    return ("text", text)


#: Exactly what Inkwell's own variables type (``resolve_expansion``): the long
#: date is ``%B %d, %Y`` and the time ``%I:%M %p``.
_LONG_DATE: tuple[DatePart, ...] = (
    part(MONTH_NAME),
    literal(" "),
    part(DAY_PADDED),
    literal(", "),
    part(YEAR),
)
_TIME: tuple[DatePart, ...] = (
    part(HOUR12_PADDED),
    literal(":"),
    part(MINUTE_PADDED),
    literal(" "),
    part(AMPM),
)
_COMPOSITES: tuple[tuple[tuple[DatePart, ...], str], ...] = (
    ((*_LONG_DATE, literal(" "), *_TIME), "${datetime}"),
    (_LONG_DATE, "${date}"),
    (_TIME, "${time}"),
)
_SINGLES: dict[str, str] = {YEAR: "${year}", MONTH_NAME: "${month}", DAY: "${day}"}


def _merge_literals(parts: Sequence[DatePart]) -> list[DatePart]:
    merged: list[DatePart] = []
    for kind, value in parts:
        if kind == "text" and merged and merged[-1][0] == "text":
            merged[-1] = ("text", merged[-1][1] + value)
        elif kind != "text" or value:
            merged.append((kind, value))
    return merged


def _split_literals(parts: Sequence[DatePart]) -> list[DatePart]:
    """One literal per character, so composites match across literal runs."""
    out: list[DatePart] = []
    for kind, value in parts:
        if kind == "text":
            out.extend(("text", character) for character in value)
        else:
            out.append((kind, value))
    return out


def render_date_parts(parts: Sequence[DatePart]) -> tuple[str, str]:
    """``(inkwell_text, unsupported_part)``; the second is ``""`` on success."""
    flat = _split_literals(parts)
    composites = [(_split_literals(seq), text) for seq, text in _COMPOSITES]
    out: list[str] = []
    index = 0
    while index < len(flat):
        for sequence, text in composites:
            if tuple(flat[index : index + len(sequence)]) == tuple(sequence):
                out.append(text)
                index += len(sequence)
                break
        else:
            kind, value = flat[index]
            if kind == "text":
                out.append(value)
            elif value in _SINGLES:
                out.append(_SINGLES[value])
            else:
                return "", f"the date part '{value}' on its own"
            index += 1
    return "".join(out), ""


_STRFTIME: dict[str, str] = {
    "Y": YEAR,
    "B": MONTH_NAME,
    "d": DAY_PADDED,
    "-d": DAY,
    "#d": DAY,
    "I": HOUR12_PADDED,
    "M": MINUTE_PADDED,
    "p": AMPM,
}

_STRFTIME_TOKEN = re.compile(r"%([-#_0^]?)([A-Za-z%])")


def strftime_parts(fmt: str) -> tuple[list[DatePart], str]:
    """``(parts, unsupported)`` for a C-style format such as ``%B %d, %Y``."""
    parts: list[DatePart] = []
    position = 0
    for match in _STRFTIME_TOKEN.finditer(fmt):
        parts.append(literal(fmt[position : match.start()]))
        position = match.end()
        flag, letter = match.groups()
        if letter == "%":
            parts.append(literal("%"))
            continue
        name = _STRFTIME.get(flag + letter)
        if name is None:
            return [], f"the date code {match.group(0)}"
        parts.append(part(name))
    parts.append(literal(fmt[position:]))
    return _merge_literals(parts), ""


#: Unicode / Qt pattern letters (``yyyy-MM-dd``, ``MMMM d, yyyy``).
_PATTERN: dict[str, str] = {
    "yyyy": YEAR,
    "MMMM": MONTH_NAME,
    "d": DAY,
    "dd": DAY_PADDED,
    "hh": HOUR12_PADDED,
    "mm": MINUTE_PADDED,
    "a": AMPM,
    "AP": AMPM,
    "ap": AMPM,
}

_PATTERN_TOKEN = re.compile(r"'([^']*)'|AP|ap|([A-Za-z])\2*")


def pattern_parts(pattern: str) -> tuple[list[DatePart], str]:
    """``(parts, unsupported)`` for a letter pattern such as ``MMMM d, yyyy``."""
    parts: list[DatePart] = []
    position = 0
    for match in _PATTERN_TOKEN.finditer(pattern):
        parts.append(literal(pattern[position : match.start()]))
        position = match.end()
        if match.group(0).startswith("'"):
            parts.append(literal(match.group(1) or "'"))
            continue
        name = _PATTERN.get(match.group(0))
        if name is None:
            return [], f"the date pattern {match.group(0)}"
        parts.append(part(name))
    parts.append(literal(pattern[position:]))
    return _merge_literals(parts), ""


def date_from_strftime(fmt: str) -> tuple[str, str]:
    """``(inkwell_text, unsupported)`` for a strftime format."""
    parts, problem = strftime_parts(fmt)
    if problem:
        return "", problem
    return render_date_parts(parts)


def date_from_pattern(pattern: str) -> tuple[str, str]:
    """``(inkwell_text, unsupported)`` for a letter pattern."""
    parts, problem = pattern_parts(pattern)
    if problem:
        return "", problem
    return render_date_parts(parts)


def first_cursor(text: str, marker: str) -> str:
    """Replace the first *marker* with ``${cursor}`` and drop any others."""
    before, found, after = text.partition(marker)
    if not found:
        return text
    return before + "${cursor}" + after.replace(marker, "")
