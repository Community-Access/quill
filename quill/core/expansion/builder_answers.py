"""A Template Builder step's answers, to and from a piece.

:mod:`.builder_steps` says what each step asks; this module says what the
answers mean:

* :func:`starting_answers` -- what a step opens with: a new piece's defaults,
  or the parts of the piece being changed.
* :func:`step_kind` -- which step changes a piece. A piece the step for its
  kind cannot show faithfully (a key the list does not offer, a date with both
  a day and steps) is changed as code instead, so changing it can never quietly
  change something else.
* :func:`piece_from_answers` -- the answers as a :class:`.Piece`.
* :func:`check_answers` -- the first thing wrong, in a sentence, with the name
  of the question it belongs to.

Pure and wx-free.
"""

from __future__ import annotations

import datetime
import re
from dataclasses import replace

from quill.core.expansion import calc, dates, keys
from quill.core.expansion.builder_pieces import Piece, opening, piece_from_token
from quill.core.expansion.builder_steps import (
    _CALC_SYMBOLS,
    _DATE_FORMATS,
    _DATETIME_FORMATS,
    _JOIN_TEXT,
    _TIME_FORMATS,
    KEY_CHOICES,
    Answers,
    Question,
)
from quill.core.expansion.template import fold

_SINGLE_STEP = re.compile(r"^\s*([+-])\s*(\d{1,5})\s*([A-Za-z]+)\s*$")
_ONE_TOKEN = re.compile(r"^\$\{[^{}]*\}$")
_BINARY = re.compile(r"^\s*([^*+\-/()]+?)\s*([*+\-/])\s*([^*+\-/()]+?)\s*$")
_SUM = re.compile(r"^\s*sum\(\s*([^()]+?)\s*\)\s*$")
_FULL_DAYS = {
    name[:3]: name
    for name in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
}
_SINGULAR = {
    "days": "day",
    "weeks": "week",
    "months": "month",
    "years": "year",
    "workdays": "workday",
    "hours": "hour",
    "minutes": "minute",
}
_NEW: dict[str, dict[str, str]] = {
    "question": {"style": "text", "join": "comma", "format": "", "places": ""},
    "when": {"what": "date", "format": ""},
    "optional": {"checked": "yes"},
    "if": {},
    "calc": {"mode": "times", "places": ""},
    "repeat": {"rows": "1"},
    "nested": {"style": "abbr"},
    "key": {"style": "key", "key": "Tab", "wait": "500"},
    "format": {"style": "bold", "value": "https://"},
    "special": {"style": "cursor"},
    "code": {},
}


def _day_defaults(prefix: str) -> dict[str, str]:
    return {
        prefix + "which": "today",
        prefix + "amount": "7",
        prefix + "unit": "days",
        prefix + "weekday": "monday",
        prefix + "steps": "",
    }


def _day_answers(prefix: str, shift: str, day: str) -> dict[str, str]:
    """A step from today, or a named day, as the which-day questions' answers."""
    out = _day_defaults(prefix)
    words = fold(day).split()
    if day and not shift:
        if len(words) == 1 and words[0] in ("today", "tomorrow", "yesterday"):
            out[prefix + "which"] = words[0]
            return out
        if len(words) == 2 and words[0] in ("next", "last", "this"):
            out[prefix + "which"] = words[0]
            out[prefix + "weekday"] = _FULL_DAYS.get(words[1][:3], words[1])
            return out
    match = _SINGLE_STEP.match(shift) if not day else None
    unit = dates._UNITS.get(match.group(3).lower(), "") if match else ""
    if match and unit:
        out[prefix + "which"] = "after" if match.group(1) == "+" else "before"
        out[prefix + "amount"] = match.group(2)
        out[prefix + "unit"] = unit
        return out
    if shift or day:
        out[prefix + "which"] = "steps"
        out[prefix + "steps"] = shift or day
    return out


def _shift_from(answers: Answers, prefix: str) -> tuple[str, str]:
    """``(shift, day)`` from the which-day answers."""
    which = answers.get(prefix + "which", "today")
    if which in ("tomorrow", "yesterday"):
        return "", which
    if which in ("next", "last", "this"):
        return "", f"{which} {answers.get(prefix + 'weekday', 'monday')}"
    if which in ("after", "before"):
        amount = answers.get(prefix + "amount", "1").strip() or "1"
        unit = answers.get(prefix + "unit", "days")
        word = _SINGULAR.get(unit, unit) if amount == "1" else unit
        return f"{'+' if which == 'after' else '-'}{amount} {word}", ""
    if which == "steps":
        return answers.get(prefix + "steps", "").strip(), ""
    return "", ""


def _formats(style: str) -> tuple[tuple[str, str], ...]:
    return {"time": _TIME_FORMATS, "datetime": _DATETIME_FORMATS}.get(style, _DATE_FORMATS)


def _format_answers(style: str, pattern: str) -> dict[str, str]:
    if any(key == pattern for key, _words in _formats(style)):
        return {"format": pattern, "own": ""}
    return {"format": "own", "own": pattern}


def _pattern_from(answers: Answers) -> str:
    chosen = answers.get("format", "")
    return answers.get("own", "").strip() if chosen == "own" else chosen


def _calc_answers(formula: str) -> dict[str, str]:
    summed = _SUM.match(formula)
    if summed:
        return {"mode": "sum", "first": summed.group(1), "formula": formula}
    binary = _BINARY.match(formula)
    if binary:
        mode = next(k for k, symbol in _CALC_SYMBOLS.items() if symbol == binary.group(2))
        return {"mode": mode, "first": binary.group(1), "second": binary.group(3)}
    return {"mode": "own", "formula": formula}


def _key_choice(value: str) -> str:
    try:
        wanted = keys.parse_key(value)
    except keys.KeySyntaxError:
        return ""
    return next((c for c in KEY_CHOICES if keys.parse_key(c) == wanted), "")


def step_kind(piece: Piece) -> str:
    """The step that changes *piece*: its own kind's, or code's when that cannot show it."""
    if piece.kind == "key" and piece.style == "key" and not _key_choice(piece.value):
        return "code"
    if piece.kind == "when" and piece.shift and piece.day:
        return "code"
    if (
        piece.kind == "question"
        and piece.style == "choices"
        and piece.join not in _JOIN_TEXT.values()
    ):
        return "code"
    if piece.kind == "special" and piece.style == "capture":
        return "code"
    return piece.kind


def _from_piece(piece: Piece) -> dict[str, str]:  # noqa: PLR0911 - one branch per kind
    kind = piece.kind
    if kind == "question":
        out = {
            "label": piece.label,
            "style": piece.style,
            "default": piece.default if piece.style != "date" else "",
            "places": "" if piece.places is None else str(piece.places),
            "options": "\n".join(piece.options),
            "join": next((k for k, text in _JOIN_TEXT.items() if text == piece.join), "comma"),
            "remember": "yes" if piece.remember else "",
        }
        if piece.style == "date":
            first = fold(piece.default).split()[:1]
            is_day = first and first[0] in (
                "today",
                "tomorrow",
                "yesterday",
                "next",
                "last",
                "this",
            )
            out.update(
                _day_answers(
                    "start_", "" if is_day else piece.default, piece.default if is_day else ""
                )
            )
            out.update(_format_answers("date", piece.pattern))
        return out
    if kind == "when":
        out = {"what": piece.style}
        out.update(_day_answers("", piece.shift, piece.day))
        out.update(_format_answers(piece.style, piece.pattern))
        return out
    if kind == "optional":
        return {"label": piece.label, "checked": "" if piece.default == "no" else "yes"}
    if kind == "if":
        return {"label": piece.label, "value": piece.value, "otherwise": "yes" * piece.otherwise}
    if kind == "calc":
        out = _calc_answers(piece.value)
        out["places"] = "" if piece.places is None else str(piece.places)
        return out
    if kind == "repeat":
        return {"label": piece.label, "rows": piece.default or "1"}
    if kind == "key":
        if piece.style == "wait":
            return {"style": "wait", "wait": piece.value, "key": "Tab"}
        return {"style": "key", "key": _key_choice(piece.value), "wait": "500"}
    if kind in ("nested", "format", "special"):
        return {"style": piece.style, "value": piece.value}
    return {"raw": opening(piece)}


def starting_answers(
    kind: str, piece: Piece | None = None, questions: tuple[Question, ...] = ()
) -> dict[str, str]:
    """What a step opens with: *piece*'s own parts, or a new piece's defaults."""
    if kind == "code" and piece is not None:
        return {"raw": opening(piece)}
    out = dict(_NEW.get(kind, {}))
    if kind in ("question",):
        out.update(_day_defaults("start_"))
    if kind == "when":
        out.update(_day_defaults(""))
    if kind == "if" and questions:
        out["label"] = questions[-1].label
    if kind == "calc":
        numbers = [q.label for q in questions if q.style == "number"]
        out.update(dict(zip(("first", "second"), numbers, strict=False)))
    if piece is not None:
        out.update(_from_piece(piece))
    return out


def piece_from_answers(kind: str, answers: Answers) -> Piece:  # noqa: PLR0911
    """A step's answers as the piece they describe."""
    get = answers.get
    label = get("label", "").strip()
    if kind == "question":
        return _question_piece(answers, label)
    if kind == "when":
        style = get("what", "date")
        if style in ("day", "month", "year"):
            return Piece("when", style)
        shift, day = _shift_from(answers, "")
        return Piece("when", style, shift=shift, day=day, pattern=_pattern_from(answers))
    if kind == "optional":
        return Piece("optional", label=label, default="" if get("checked") else "no")
    if kind == "if":
        return Piece(
            "if", label=label, value=get("value", "").strip(), otherwise=bool(get("otherwise"))
        )
    if kind == "calc":
        places = get("places", "")
        return Piece(
            "calc", value=_formula(answers), places=int(places) if places.isdigit() else None
        )
    if kind == "repeat":
        rows = get("rows", "1").strip()
        return Piece("repeat", label=label, default=rows if rows.isdigit() and rows != "0" else "1")
    if kind == "key":
        style = get("style", "key")
        return Piece("key", style, value=get("wait" if style == "wait" else "key", "").strip())
    if kind == "format":
        style = get("style", "bold")
        return Piece("format", style, value=get("value", "").strip() if style == "link" else "")
    if kind in ("nested", "special"):
        return Piece(
            kind, get("style", ""), value=get("value", "").strip() if kind == "nested" else ""
        )
    return piece_from_token(get("raw", "").strip())


def _question_piece(answers: Answers, label: str) -> Piece:
    style = answers.get("style", "text")
    remember = bool(answers.get("remember"))
    if style in ("choice", "choices"):
        options: list[str] = []
        for line in answers.get("options", "").splitlines():
            if line.strip() and line.strip() not in options:
                options.append(line.strip())
        join = _JOIN_TEXT.get(answers.get("join", "comma"), ", ") if style == "choices" else ", "
        return Piece("question", style, label, options=tuple(options), remember=remember, join=join)
    if style == "date":
        shift, day = _shift_from(answers, "start_")
        pattern = _pattern_from(answers)
        return Piece("question", style, label, shift or day, remember=remember, pattern=pattern)
    places = answers.get("places", "")
    return Piece(
        "question",
        style,
        label,
        answers.get("default", "").strip(),
        remember=remember,
        places=int(places) if style == "number" and places.isdigit() else None,
    )


def _formula(answers: Answers) -> str:
    mode = answers.get("mode", "times")
    first = answers.get("first", "").strip()
    if mode == "sum":
        return f"sum({first})"
    if mode in _CALC_SYMBOLS:
        return f"{first}{_CALC_SYMBOLS[mode]}{answers.get('second', '').strip()}"
    return answers.get("formula", "").strip()


# -- checking -----------------------------------------------------------------

_BRACES = re.compile(r"[{}]")


def _day_problem(answers: Answers, prefix: str, *, field_default: bool) -> tuple[str, str]:
    if answers.get(prefix + "which") != "steps":
        return "", ""
    steps = answers.get(prefix + "steps", "").strip()
    name = prefix + "steps"
    if not steps:
        return name, "Type the steps from today, such as +7d or +2 workdays."
    if field_default and (
        dates.parse_date_answer(steps) is not None
        or dates.relative_day(datetime.datetime(2000, 1, 3), steps) is not None
    ):
        return "", ""
    try:
        dates.apply_offsets(datetime.datetime(2000, 1, 3), steps)
    except dates.DateSyntaxError as error:
        return name, f"The steps cannot be read: {error.args[0]}."
    return "", ""


def _pattern_problem(answers: Answers) -> tuple[str, str]:
    if answers.get("format") != "own":
        return "", ""
    own = answers.get("own", "").strip()
    if not own:
        return "own", "Type the pattern, such as dd/MM/yyyy or HH:mm."
    if _BRACES.search(own) or ";" in own:
        return "own", "A pattern cannot have { } or ; in it."
    return "", ""


def _label_problem(label: str, noun: str, forbidden: str) -> tuple[str, str]:
    if not label:
        return "label", f"Give the {noun} a name."
    if any(ch in label for ch in forbidden):
        return "label", f"The {noun}'s name cannot have {' '.join(forbidden)} in it."
    return "", ""


def _question_problem(answers: Answers) -> tuple[str, str]:
    found = _label_problem(answers.get("label", "").strip(), "question", "{}=|;")
    if found[0]:
        return found
    style = answers.get("style", "text")
    default = answers.get("default", "").strip()
    if style in ("text", "area", "number") and _BRACES.search(default):
        return "default", "A starting answer cannot have { or } in it."
    if style == "number" and default:
        try:
            float(default.replace(",", ""))
        except ValueError:
            return "default", "The starting answer must be a number, such as 1 or 2.50."
    if style in ("choice", "choices"):
        lines = [line.strip() for line in answers.get("options", "").splitlines() if line.strip()]
        if not lines:
            return "options", "Type at least one choice, each on its own line."
        if any(ch in line for line in lines for ch in "|{};"):
            return "options", "A choice cannot have | { } or ; in it."
    if style == "date":
        return _day_problem(answers, "start_", field_default=True)
    return "", ""


def check_answers(kind: str, answers: Answers) -> tuple[str, str]:  # noqa: PLR0911, PLR0912
    """``(question name, sentence)`` for the first thing wrong, or ``("", "")``."""
    get = answers.get
    found: tuple[str, str] = ("", "")
    if kind == "question":
        found = _question_problem(answers)
        if not found[0] and get("style") == "date":
            found = _pattern_problem(answers)
    elif kind == "when":
        if get("what", "date") in ("date", "time", "datetime"):
            found = _day_problem(answers, "", field_default=False)
            if not found[0]:
                found = _pattern_problem(answers)
    elif kind in ("optional", "repeat"):
        noun = "check box" if kind == "optional" else "rows"
        found = _label_problem(get("label", "").strip(), noun, "{}=")
    elif kind == "if":
        found = _label_problem(get("label", "").strip(), "question", "{}=")
        if not found[0] and _BRACES.search(get("value", "")):
            found = ("value", "The answer cannot have { or } in it.")
    elif kind == "calc":
        found = _calc_problem(answers)
    elif kind == "nested" and not get("value", "").strip():
        found = ("value", "Type the trigger or name of the entry to put in.")
    elif kind == "format" and get("style") == "link" and not get("value", "").strip():
        found = ("value", "Type the address the link goes to.")
    elif kind == "code" and not _ONE_TOKEN.match(get("raw", "").strip()):
        found = ("raw", "Type one piece of code, starting with ${ and ending with }.")
    if found[0] or found[1]:
        return found
    return _round_trip_problem(kind, answers)


def _calc_problem(answers: Answers) -> tuple[str, str]:
    mode = answers.get("mode", "times")
    if mode == "own":
        if not answers.get("formula", "").strip():
            return "formula", "Type the formula, such as Quantity*Price."
    elif not answers.get("first", "").strip():
        return "first", "Choose or type the answer to work from."
    elif mode in _CALC_SYMBOLS and not answers.get("second", "").strip():
        return "second", "Choose or type the other answer, or a number."
    formula = _formula(answers)
    if _BRACES.search(formula) or ";" in formula:
        return "formula", "A calculation cannot have { } or ; in it."
    if len(formula) > calc.MAX_FORMULA_CHARS:
        return "formula", "The calculation is too long."
    return "", ""


def _round_trip_problem(kind: str, answers: Answers) -> tuple[str, str]:
    """Refuse answers that would not read back as what was asked for."""
    if kind == "code":
        return "", ""
    piece = piece_from_answers(kind, answers)
    if kind == "key" and piece.style == "key":
        try:
            keys.parse_key(piece.value)
        except keys.KeySyntaxError as error:
            return "key", str(error.args[0])
    if piece_from_token(opening(piece)) != replace(piece, otherwise=False):
        return "", "That cannot be written into a template as it is; try it without ; or = in it."
    return "", ""


__all__ = ["check_answers", "piece_from_answers", "starting_answers", "step_kind"]
