"""The template language: a real parser for fields, sections, calculations and rows.

Every product that expands text -- Quill Inkwell system-wide, QUILL's editor,
QUILL Lite and Quick Insert in each -- reads its templates here, so a piece of
syntax added once works in all of them. Syntax is words, not runs of
punctuation, because a screen reader reads every symbol aloud.

**Fields** (asked in the fill-in form, in the order they appear)::

    ${field:Name}                    a text box
    ${field:Name=Ana}                with a starting value
    ${field:Name; remember}          starts with what was typed last time
    ${area:Notes}                    a box for several lines
    ${number:Quantity=1}             a number, for calculations
    ${datefield:Due=+7d}             a date picker, a week from today
    ${datefield:Due; format=yyyy-MM-dd}
    ${choice:Tone|Formal|Friendly}   pick one; the first is the default
    ${choices:Toppings|Cheese|Ham|Olives; join=, }
                                     pick several, joined with ", "

**Sections** (each closed by ``${end}``; they nest)::

    ${optional:Include refund paragraph}...${end}      a check box
    ${optional:Include survey=no}...${end}             starts unticked
    ${if:Tone=Formal}Dear ${field:Name},${else}Hi ${field:Name},${end}
    ${if:Include survey}...${end}                      when ticked or answered
    ${repeat:Line items}${field:Item} ${number:Price}${end}
                                                       "Add another" rows

**Calculations**: ``${calc:Quantity*Price}``, ``${calc:sum(Price); places=2}``
(:mod:`quill.core.expansion.calc`).

Everything else -- ``${date}``, ``${cursor}``, ``${clipboard}``, ``${key:Tab}``,
``${bold}``...``${end}`` and the rest -- passes through
:func:`.template_fill.render` untouched for the later stages
(:func:`quill.core.abbreviations.resolve_expansion`, :mod:`.keys`,
:mod:`.formatting`). Formatting marks are parsed here all the
same, because they share ``${end}`` with sections and the two must pair up
correctly.

The parser is tolerant, because a template is typed by a person: an unclosed
section runs to the end, a stray ``${end}`` or ``${else}`` is kept as text, and
an unclosed ``${`` is literal. :func:`.template_fill.template_problems` says each of those in
words, for the manager to report when the entry is saved.

Pure and wx-free.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from quill.core.expansion import dates
from quill.core.expansion.formatting import _mark as _format_mark

#: ``${...}`` with no brace inside: an unclosed token is literal text.
_TOKEN = re.compile(r"\$\{([^{}]*)\}")

#: Keyword -> the kind of question it asks.
FIELD_KINDS: dict[str, str] = {
    "field": "text",
    "input": "text",
    "area": "area",
    "number": "number",
    "datefield": "date",
    "choice": "choice",
    "choices": "choices",
}
SECTION_KINDS: frozenset[str] = frozenset({"optional", "if", "repeat"})

#: What separates the picks of a multi-select in an answer. Never typed.
PICK_SEPARATOR = "\x1f"

#: The most rows one repeating section may have.
MAX_ROWS = 50

_FIELD_OPTIONS = frozenset({"remember", "join", "format", "places"})
_SECTION_OPTIONS = frozenset({"remember"})
_CALC_OPTIONS = frozenset({"places"})

#: Variables other stages resolve, so validation does not call them unknown.
_PASS_THROUGH = re.compile(
    r"^(?:datetime|date|time)(?:[+\-:;\s].*)?$|^(?:cursor|clipboard|selection|username|day|"
    r"month|year)$|^(?:key|wait|abbr|snippet|capture|name|folder):",
    re.IGNORECASE | re.DOTALL,
)


def fold(label: str) -> str:
    """How a label is matched: case- and space-insensitive."""
    return " ".join(label.split()).casefold()


# -- what the form asks -----------------------------------------------------


@dataclass(frozen=True, slots=True)
class Condition:
    """One requirement for a field to be asked: another answer's value."""

    key: str
    #: ``""`` means "ticked, or answered at all".
    value: str = ""
    negate: bool = False


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """One thing to ask for."""

    label: str
    default: str = ""
    #: When non-empty, the answer is one of these rather than free text.
    choices: tuple[str, ...] = ()
    #: ``text``, ``area``, ``number``, ``date``, ``choice``, ``choices``,
    #: ``optional`` (a check box) or ``repeat`` (how many rows).
    kind: str = "text"
    remember: bool = False
    #: What joins a multi-select's picks.
    join: str = ", "
    #: Decimal places for a number field, when the entry says.
    places: int | None = None
    #: A date field's pattern (``dates`` letters); empty is the long date.
    date_pattern: str = ""
    #: Alternatives of all-of conditions; empty means always asked.
    conditions: tuple[tuple[Condition, ...], ...] = ()
    #: Inside a repeating section: its label and this row (from 1).
    group: str = ""
    row: int = 0
    #: Appended to the key so each row's answers are its own.
    scope: str = ""

    @property
    def is_choice(self) -> bool:
        return self.kind == "choice" or (self.kind == "text" and bool(self.choices))

    @property
    def base_key(self) -> str:
        return fold(self.label)

    @property
    def key(self) -> str:
        """What repeated uses of this field are matched on, and answers keyed by.

        Case- and space-insensitive, so ``${field:First name}`` and
        ``${field:first name}`` are one question, not two.
        """
        return self.base_key + self.scope

    @property
    def caption(self) -> str:
        """The label the form shows: a row's fields say which row they are in."""
        if self.row:
            return f"{self.label}, {self.group} {self.row}"
        return self.label


def _parse_choices(raw: str) -> tuple[str, ...]:
    """The options of a choice field, in the order written, blanks dropped."""
    options: list[str] = []
    for part in raw.split("|"):
        option = part.strip()
        if option and option not in options:
            options.append(option)
    return tuple(options)


def _split_options(body: str, known: frozenset[str]) -> tuple[str, dict[str, str]]:
    """``"Name=Ana; remember"`` -> ``("Name=Ana", {"remember": "yes"})``.

    Only a known option name splits, so a default that happens to contain a
    semicolon ("a;b") is still the default it always was.
    """
    parts = body.split(";")
    options: dict[str, str] = {}
    while len(parts) > 1:
        name, equals, value = parts[-1].partition("=")
        folded = fold(name)
        if folded not in known:
            break
        options[folded] = value if equals else "yes"
        parts.pop()
    return ";".join(parts), options


def _join_text(raw: str | None) -> str:
    if raw is None:
        return ", "
    words = fold(raw)
    if words in ("new line", "newline", "line"):
        return "\n"
    if words == "space":
        return " "
    return raw.lstrip() if raw.strip() else raw


def _places(raw: str | None) -> int | None:
    if raw is None or not raw.strip().isdigit():
        return None
    return min(int(raw.strip()), 10)


# -- the tree -----------------------------------------------------------------


@dataclass(slots=True)
class Text:
    text: str


@dataclass(slots=True)
class Passthrough:
    """A token for a later stage (``${date}``, ``${cursor}``...), kept verbatim."""

    raw: str


@dataclass(slots=True)
class FieldNode:
    spec: FieldSpec


@dataclass(slots=True)
class CalcNode:
    raw: str
    expression: str
    places: int | None


@dataclass(slots=True)
class Section:
    #: ``optional``, ``if``, ``repeat`` or ``format``.
    kind: str
    raw: str
    argument: str = ""
    body: list[Node] = field(default_factory=list)
    else_body: list[Node] | None = None
    #: optional: ticked by default; repeat: rows to start with.
    default: str = ""
    closed: bool = False


Node = Text | Passthrough | FieldNode | CalcNode | Section


@dataclass(slots=True)
class Template:
    nodes: list[Node]
    problems: list[str]


def _field_from(keyword: str, body: str) -> FieldSpec | None:
    kind = FIELD_KINDS[keyword]
    main, options = _split_options(body, _FIELD_OPTIONS)
    remember = "remember" in options
    if kind in ("choice", "choices"):
        label, _bar, rest = main.partition("|")
        choices = _parse_choices(rest)
        if not label.strip():
            return None
        return FieldSpec(
            label=label.strip(),
            default=choices[0] if (choices and kind == "choice") else "",
            choices=choices,
            kind=kind,
            remember=remember,
            join=_join_text(options.get("join")),
        )
    label, _eq, default = main.partition("=")
    if not label.strip():
        return None
    return FieldSpec(
        label=label.strip(),
        default=default.strip(),
        kind=kind,
        remember=remember,
        places=_places(options.get("places")),
        date_pattern=(
            dates.resolve_pattern("date", options["format"].strip())
            if kind == "date" and options.get("format", "").strip()
            else ""
        ),
    )


def parse_template(text: str) -> Template:
    """Read *text* into a tree, noting every problem in words."""
    root: list[Node] = []
    stack: list[Section] = []
    problems: list[str] = []

    def target() -> list[Node]:
        if not stack:
            return root
        top = stack[-1]
        return top.else_body if top.else_body is not None else top.body

    def add_text(chunk: str) -> None:
        if not chunk:
            return
        nodes = target()
        if nodes and isinstance(nodes[-1], Text):
            nodes[-1].text += chunk
        else:
            nodes.append(Text(chunk))

    position = 0
    for match in _TOKEN.finditer(text):
        add_text(text[position : match.start()])
        position = match.end()
        raw, content = match.group(0), match.group(1)
        keyword, colon, body = content.partition(":")
        word = fold(keyword)
        if colon and word in FIELD_KINDS:
            spec = _field_from(word, body)
            if spec is None:
                problems.append(f"{raw} has no label")
                add_text(raw)
            else:
                target().append(FieldNode(spec))
            continue
        if colon and word == "calc":
            expression, options = _split_options(body, _CALC_OPTIONS)
            target().append(CalcNode(raw, expression.strip(), _places(options.get("places"))))
            continue
        if word in SECTION_KINDS and colon:
            argument, _eq, default = body.partition("=") if word != "if" else (body, "", "")
            section = Section(word, raw, argument.strip(), default=default.strip())
            if not section.argument:
                problems.append(f"{raw} needs a label after the colon")
            target().append(section)
            stack.append(section)
            continue
        if not colon and word == "else":
            if stack and stack[-1].kind == "if" and stack[-1].else_body is None:
                stack[-1].else_body = []
            else:
                problems.append("an else is not inside an if section")
                add_text(raw)
            continue
        mark = _format_mark(content)
        if mark is not None and mark[0] == "end":
            if stack:
                stack.pop().closed = True
            else:
                problems.append("an end has no section to close")
                add_text(raw)
            continue
        if mark is not None:
            section = Section("format", raw, mark[1])
            target().append(section)
            stack.append(section)
            continue
        if not _PASS_THROUGH.match(content.strip()):
            problems.append(f"{raw} is not something Inkwell knows")
        target().append(Passthrough(raw))
    add_text(text[position:])
    for open_section in stack:
        name = open_section.argument or open_section.raw
        problems.append(f"the section {name} is never closed with an end")
    return Template(root, problems)
