"""What the Template Builder asks for each kind of piece, in plain words.

Each kind of piece (:mod:`.builder_pieces`) has one small step: a few
questions, each an :class:`Ask`, and nothing that kind does not need. A step is
data, so the dialog that shows it (:mod:`quill.ui.template_builder_steps`) stays
a thin loop over controls, and everything a step decides -- which questions
show, what the answers mean, what is wrong with them -- is here and tested.

* :data:`KIND_CHOICES` -- the list the builder offers when adding, each with a
  sentence and an example.
* :func:`step_form` -- the questions for one kind.
* :func:`questions_in` -- the questions a template already asks, for a step
  that refers to one (a section that depends on an answer, a calculation).

What the answers mean -- to and from a piece, and what is wrong with them -- is
:mod:`.builder_answers`.

Answers are strings: a choice's key, ``"yes"`` or ``""`` for a check box, the
digits of a number.

Pure and wx-free.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable

from quill.core.expansion import dates
from quill.core.expansion.builder_kinds import (
    KEY_CHOICES,
    KIND_CHOICES,
    TITLES,
    Answers,
    Ask,
    KindChoice,
    Options,
    Question,
    StepForm,
    _is,
    _simple_form,
    kind_example,
)
from quill.core.expansion.template import fold
from quill.core.expansion.template_fill import form_specs

_QUESTION_STYLES: Options = (
    ("text", "One line of text"),
    ("area", "Several lines of text"),
    ("number", "A number"),
    ("date", "A date"),
    ("choice", "One choice from a list"),
    ("choices", "Several choices from a list"),
)
_JOINS: Options = (("comma", "A comma"), ("line", "A new line"), ("space", "A space"))
_JOIN_TEXT = {"comma": ", ", "line": "\n", "space": " "}
_PLACES: Options = (("", "As typed"), ("0", "None"), ("1", "1"), ("2", "2"), ("3", "3"))
_WEEKDAYS: Options = tuple(
    (name.lower(), name)
    for name in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
)
_DAY_WHICH: Options = (
    ("today", "Today"),
    ("tomorrow", "Tomorrow"),
    ("yesterday", "Yesterday"),
    ("after", "Some time after today"),
    ("before", "Some time before today"),
    ("next", "Next weekday, such as next Monday"),
    ("last", "Last weekday, such as last Friday"),
    ("this", "This coming weekday, today included"),
    ("steps", "Steps I write myself"),
)
_TIME_WHICH: Options = (
    ("today", "Now"),
    ("after", "Some time after now"),
    ("before", "Some time before now"),
)
_DATE_UNITS: Options = (
    ("days", "Days"),
    ("weeks", "Weeks"),
    ("months", "Months"),
    ("years", "Years"),
    ("workdays", "Workdays, Monday to Friday"),
)
_TIME_UNITS: Options = (("minutes", "Minutes"), ("hours", "Hours"))

#: Format presets: pattern (``own`` for a pattern of one's own) and its words.
_DATE_FORMATS: tuple[tuple[str, str], ...] = (
    ("", "The usual long date"),
    ("dddd, MMMM d, yyyy", "With the day's name"),
    ("d MMMM yyyy", "Day, month, year"),
    ("MM/dd/yyyy", "Month/day/year in numbers"),
    ("dd/MM/yyyy", "Day/month/year in numbers"),
    ("iso", "Year-month-day in numbers"),
    ("short", "Your Windows short date"),
    ("long", "Your Windows long date"),
    ("dddd", "Just the day's name"),
)
_TIME_FORMATS: tuple[tuple[str, str], ...] = (
    ("", "The usual time"),
    ("h:mm tt", "12-hour time"),
    ("HH:mm", "24-hour time"),
    ("h:mm:ss tt", "12-hour time with seconds"),
    ("HH:mm:ss", "24-hour time with seconds"),
    ("short", "Your Windows short time"),
    ("long", "Your Windows long time"),
)
_DATETIME_FORMATS: tuple[tuple[str, str], ...] = (
    ("", "The usual date and time"),
    ("dddd, MMMM d, yyyy h:mm tt", "Day's name, date and 12-hour time"),
    ("iso", "Year-month-day and 24-hour time in numbers"),
    ("short", "Your Windows short date and time"),
    ("long", "Your Windows long date and time"),
)
_OWN = ("own", "A pattern I write myself")

_PATTERN_HELP = (
    "Letters stand for parts of the date: d is the day, dd the day in two digits, "
    "dddd the day's name, M the month, MMMM its name, yyyy the year; h is the hour "
    "on a 12-hour clock, H on a 24-hour clock, mm the minutes and tt AM or PM. "
    "Anything in single quotes is typed as it is."
)


def _example_now(now: datetime.datetime | None) -> datetime.datetime:
    return now or datetime.datetime.now()


def format_options(style: str, now: datetime.datetime | None = None) -> Options:
    """The format presets for a ``date``, ``time`` or ``datetime``, each with an example."""
    moment = _example_now(now)
    table = {"time": _TIME_FORMATS, "datetime": _DATETIME_FORMATS}.get(style, _DATE_FORMATS)
    out: list[tuple[str, str]] = []
    for pattern, words in table:
        rest = f":{pattern}" if pattern else ""
        example = dates.render_token(
            style if style in ("time", "datetime") else "date", rest, moment
        )
        out.append((pattern, f"{words}, as {example}"))
    out.append(_OWN)
    return tuple(out)


# -- the steps ----------------------------------------------------------------


def _day_asks(prefix: str, guard: Callable[[Answers], bool], *, time_of: str = "") -> list[Ask]:
    """Which day (or time): a named day, a step from today, or steps written out."""

    def when(*values: str) -> Callable[[Answers], bool]:
        return lambda a: guard(a) and a.get(prefix + "which", "") in values

    def is_time(answers: Answers) -> bool:
        return bool(time_of) and answers.get(time_of, "") == "time"

    return [
        Ask(
            prefix + "which",
            "&Which day:",
            "choice",
            "Today, or a day worked out from today when it is typed: some days, weeks "
            "or workdays away, or a weekday by name.",
            _DAY_WHICH,
            shown=guard,
            options_for=lambda a: _TIME_WHICH if is_time(a) else _DAY_WHICH,
        ),
        Ask(
            prefix + "amount",
            "How &many:",
            "number",
            "How many days, weeks, months, years or workdays away.",
            minimum=1,
            maximum=999,
            shown=when("after", "before"),
        ),
        Ask(
            prefix + "unit",
            "&Of:",
            "choice",
            "Days, weeks, months, years, or workdays, which skip Saturday and Sunday.",
            _DATE_UNITS,
            shown=when("after", "before"),
            options_for=lambda a: _TIME_UNITS if is_time(a) else _DATE_UNITS,
        ),
        Ask(
            prefix + "weekday",
            "W&eekday:",
            "choice",
            "The weekday, worked out from the day the entry is used.",
            _WEEKDAYS,
            shown=when("next", "last", "this"),
        ),
        Ask(
            prefix + "steps",
            "&Steps:",
            "text",
            "Steps from today, such as +7d for a week on, -1m for a month back, or "
            "+2 workdays. Several steps can follow one another.",
            shown=when("steps"),
        ),
    ]


def _question_form(now: datetime.datetime | None) -> StepForm:
    asks = [
        Ask(
            "label",
            "&Question:",
            "text",
            "What the fill-in form asks, such as Customer name. The same question "
            "used twice in one template is asked once and typed in both places.",
        ),
        Ask(
            "style",
            "&Kind of answer:",
            "choice",
            "One line, several lines, a number, a date, or a choice from a list you write.",
            _QUESTION_STYLES,
        ),
        Ask(
            "default",
            "Starting &answer:",
            "text",
            "What the box holds when the form opens, to accept or change. Leave it "
            "empty to start with nothing.",
            shown=_is("style", "text", "area", "number"),
        ),
        Ask(
            "places",
            "&Decimal places:",
            "choice",
            "How many places after the point the number is typed with.",
            _PLACES,
            shown=_is("style", "number"),
        ),
        Ask(
            "options",
            "C&hoices, one on each line:",
            "lines",
            "Each line is one thing to choose. For one choice, the first is chosen "
            "when the form opens.",
            shown=_is("style", "choice", "choices"),
        ),
        Ask(
            "join",
            "&Join the picks with:",
            "choice",
            "What goes between the picks when several are chosen.",
            _JOINS,
            shown=_is("style", "choices"),
        ),
        *_day_asks("start_", _is("style", "date")),
        Ask(
            "format",
            "Wri&te the date as:",
            "choice",
            "How the date is typed. Each choice shows today's date written that way.",
            format_options("date", now),
            shown=_is("style", "date"),
        ),
        Ask(
            "own",
            "&Pattern:",
            "text",
            _PATTERN_HELP,
            shown=lambda a: a.get("style") == "date" and a.get("format") == "own",
        ),
        Ask(
            "remember",
            "&Remember the last answer",
            "check",
            "Checked, the form starts with whatever was answered last time.",
        ),
    ]
    return StepForm(
        "question",
        TITLES["question"],
        "Name the question and choose the kind of answer. The form asks it each "
        "time the entry is used.",
        tuple(asks),
    )


def _when_form(now: datetime.datetime | None) -> StepForm:
    def dated(answers: Answers) -> bool:
        return answers.get("what", "") in ("date", "time", "datetime")

    def formats(answers: Answers) -> Options:
        return format_options(answers.get("what", "date"), now)

    asks = [
        Ask(
            "what",
            "&Put in:",
            "choice",
            "The date, the time, both, or just one part of the date.",
            (
                ("date", "The date"),
                ("time", "The time"),
                ("datetime", "The date and the time"),
                ("day", "Just the day of the month"),
                ("month", "Just the name of the month"),
                ("year", "Just the year"),
            ),
        ),
        *_day_asks("", dated, time_of="what"),
        Ask(
            "format",
            "Write it &as:",
            "choice",
            "How it is typed. Each choice shows it written that way now, including "
            "12-hour and 24-hour time.",
            format_options("date", now),
            shown=dated,
            options_for=formats,
        ),
        Ask(
            "own",
            "Patter&n:",
            "text",
            _PATTERN_HELP,
            shown=lambda a: dated(a) and a.get("format") == "own",
        ),
    ]
    return StepForm(
        "when",
        TITLES["when"],
        "Choose what to put in and which day. It is worked out each time the entry is used.",
        tuple(asks),
    )


def _labels(questions: tuple[Question, ...], *styles: str) -> Options:
    return tuple((q.label, q.label) for q in questions if not styles or q.style in styles)


def _if_form(questions: tuple[Question, ...]) -> StepForm:
    def answers_of(answers: Answers) -> Options:
        wanted = fold(answers.get("label", ""))
        for question in questions:
            if fold(question.label) == wanted:
                return tuple((c, c) for c in question.choices)
        return ()

    asks = (
        Ask(
            "label",
            "&Depends on the answer to:",
            "combo",
            "The question, or optional section, whose answer decides. Pick one already "
            "in the template, or type its name.",
            _labels(questions),
        ),
        Ask(
            "value",
            "&Used when the answer is:",
            "combo",
            "The answer that uses this section. Leave it empty to use it whenever the "
            "question is answered at all, or its box is checked.",
            options_for=answers_of,
        ),
        Ask(
            "otherwise",
            "&Add other text for when it is not",
            "check",
            "Checked, the section has a second part, typed when the answer is anything else.",
        ),
    )
    return StepForm(
        "if",
        TITLES["if"],
        "Choose the answer this section depends on. Text you type inside it is used only then.",
        asks,
    )


_CALC_MODES: Options = (
    ("times", "One answer times another"),
    ("plus", "One answer plus another"),
    ("minus", "One answer minus another"),
    ("divided", "One answer divided by another"),
    ("sum", "The total of one answer over every row"),
    ("own", "A formula I write myself"),
)
_CALC_SYMBOLS = {"times": "*", "plus": "+", "minus": "-", "divided": "/"}


def _calc_form(questions: tuple[Question, ...]) -> StepForm:
    numbers = _labels(questions, "number") or _labels(questions, "number", "text", "choice")
    binary = _is("mode", *_CALC_SYMBOLS)
    asks = (
        Ask("mode", "&Work out:", "choice", "What the calculation does.", _CALC_MODES),
        Ask(
            "first",
            "&First answer:",
            "combo",
            "A number question already in the template, or type its name.",
            numbers,
            shown=lambda a: a.get("mode") != "own",
        ),
        Ask(
            "second",
            "&Second answer:",
            "combo",
            "The other number question, or type a plain number such as 1.2.",
            numbers,
            shown=binary,
        ),
        Ask(
            "formula",
            "F&ormula:",
            "text",
            "Question names and numbers with + - * and /, brackets, and sum(Price) for "
            "the total of every row, such as Quantity*Price.",
            shown=_is("mode", "own"),
        ),
        Ask(
            "places",
            "&Decimal places:",
            "choice",
            "Automatic types a whole number when everything is whole, and two places otherwise.",
            (("", "Automatic"), *_PLACES[1:]),
        ),
    )
    return StepForm(
        "calc",
        TITLES["calc"],
        "Choose what to work out from the answers given in the form.",
        asks,
    )


def step_form(
    kind: str, questions: tuple[Question, ...] = (), now: datetime.datetime | None = None
) -> StepForm:
    """The questions one kind of piece asks; *questions* are those in the template."""
    if kind == "question":
        return _question_form(now)
    if kind == "when":
        return _when_form(now)
    if kind == "if":
        return _if_form(questions)
    if kind == "calc":
        return _calc_form(questions)
    return _simple_form(kind)


def questions_in(template: str) -> tuple[Question, ...]:
    """Every question and optional section the template asks, once each."""
    found: dict[str, Question] = {}
    for spec in form_specs(template):
        if spec.kind != "repeat" and spec.base_key not in found:
            found[spec.base_key] = Question(spec.label, spec.kind, spec.choices)
    return tuple(found.values())


__all__ = [
    "KEY_CHOICES",
    "KIND_CHOICES",
    "TITLES",
    "Answers",
    "Ask",
    "KindChoice",
    "Options",
    "Question",
    "StepForm",
    "format_options",
    "kind_example",
    "questions_in",
    "step_form",
]
