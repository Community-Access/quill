"""Filling a template in: the form it asks, the answers, the text, the problems.

:mod:`.template` reads the syntax into a tree; this module walks that tree to
build the fill-in form (:func:`form_specs`), work out which questions are live
(:func:`active_keys`), type the result (:func:`render`) and say what is wrong
with a template in words (:func:`template_problems`).

Pure and wx-free.
"""

from __future__ import annotations

import datetime
from collections.abc import Callable, Mapping
from dataclasses import replace

from quill.core.expansion import calc, dates
from quill.core.expansion.template import (
    _TOKEN,
    FIELD_KINDS,
    MAX_ROWS,
    PICK_SEPARATOR,
    SECTION_KINDS,
    CalcNode,
    Condition,
    FieldNode,
    FieldSpec,
    Node,
    Passthrough,
    Section,
    Template,
    Text,
    fold,
    parse_template,
)

# -- the form -------------------------------------------------------------------


def _section_spec(section: Section, scope: str, conditions: tuple[Condition, ...]) -> FieldSpec:
    if section.kind == "optional":
        default = "no" if fold(section.default) in ("no", "off", "false", "unticked") else "yes"
        return FieldSpec(
            label=section.argument,
            default=default,
            kind="optional",
            conditions=(conditions,) if conditions else (),
            scope=scope,
        )
    rows = section.default if section.default.isdigit() and int(section.default) > 0 else "1"
    return FieldSpec(
        label=section.argument,
        default=str(min(int(rows), MAX_ROWS)),
        kind="repeat",
        conditions=(conditions,) if conditions else (),
        scope=scope,
    )


def _if_condition(section: Section, scope: str) -> Condition:
    name, equals, value = section.argument.partition("=")
    return Condition(key=fold(name) + scope, value=value.strip() if equals else "")


def _rows(answers: Mapping[str, str], spec: FieldSpec) -> int:
    raw = str(answers.get(spec.key, "") or spec.default).strip()
    return max(1, min(int(raw), MAX_ROWS)) if raw.isdigit() else 1


def form_specs(
    template: Template | str, answers: Mapping[str, str] | None = None
) -> list[FieldSpec]:
    """Every question the form asks, in the order the template reads.

    *answers* supplies how many rows each repeating section has (the form's
    "Add another" changes it); missing, each starts with its default.
    Repeats of one field in one scope collapse onto the first, the first
    non-empty default wins, and a field asked in two branches is asked whenever
    either branch is live.
    """
    tree = parse_template(template) if isinstance(template, str) else template
    answers = answers or {}
    found: list[FieldSpec] = []
    index: dict[str, int] = {}

    def add(spec: FieldSpec) -> None:
        at = index.get(spec.key)
        if at is None:
            index[spec.key] = len(found)
            found.append(spec)
            return
        earlier = found[at]
        merged_conditions = (
            ()
            if not earlier.conditions or not spec.conditions
            else earlier.conditions + spec.conditions
        )
        found[at] = replace(
            earlier,
            default=earlier.default or spec.default,
            choices=earlier.choices or spec.choices,
            conditions=merged_conditions,
            remember=earlier.remember or spec.remember,
        )

    def walk(
        nodes: list[Node], scope: str, conditions: tuple[Condition, ...], group: str, row: int
    ) -> None:
        for node in nodes:
            if isinstance(node, FieldNode):
                add(
                    replace(
                        node.spec,
                        scope=scope,
                        conditions=(conditions,) if conditions else (),
                        group=group,
                        row=row,
                    )
                )
            elif isinstance(node, Section):
                if node.kind == "format":
                    walk(node.body, scope, conditions, group, row)
                elif node.kind == "optional":
                    if not node.argument:
                        walk(node.body, scope, conditions, group, row)
                        continue
                    spec = replace(_section_spec(node, scope, conditions), group=group, row=row)
                    add(spec)
                    walk(node.body, scope, (*conditions, Condition(spec.key)), group, row)
                elif node.kind == "if":
                    condition = _if_condition(node, scope)
                    walk(node.body, scope, (*conditions, condition), group, row)
                    if node.else_body is not None:
                        negated = Condition(condition.key, condition.value, negate=True)
                        walk(node.else_body, scope, (*conditions, negated), group, row)
                else:  # repeat
                    if not node.argument:
                        walk(node.body, scope, conditions, group, row)
                        continue
                    spec = replace(_section_spec(node, scope, conditions), group=group, row=row)
                    add(spec)
                    for number in range(1, _rows(answers, spec) + 1):
                        inner = f"{scope}/{spec.base_key}#{number}"
                        walk(node.body, inner, conditions, node.argument, number)

    walk(tree.nodes, "", (), "", 0)
    return found


def needs_form(text: str) -> bool:
    """Whether *text* asks anything before it is typed."""
    if "${" not in text:
        return False
    return bool(form_specs(text))


# -- answers --------------------------------------------------------------------


def date_default(spec: FieldSpec, today: datetime.date | None = None) -> datetime.date:
    """The date a date field starts on: today, a step from it, or a named day."""
    start = datetime.datetime.combine(today or datetime.date.today(), datetime.time())
    text = spec.default.strip()
    if not text:
        return start.date()
    exact = dates.parse_date_answer(text)
    if exact is not None:
        return exact
    moved = dates.relative_day(start, text)
    if moved is not None:
        return moved.date()
    try:
        return dates.apply_offsets(start, text).date()
    except dates.DateSyntaxError:
        return start.date()


def initial_value(spec: FieldSpec, today: datetime.date | None = None) -> str:
    """What a field's control starts with, in the answer's own encoding."""
    if spec.kind == "date":
        return date_default(spec, today).isoformat()
    return spec.default


def default_values(specs: list[FieldSpec]) -> dict[str, str]:
    """The starting answers for a form built from *specs*."""
    return {spec.key: initial_value(spec) for spec in specs}


def _effective(spec: FieldSpec, answers: Mapping[str, str], today: datetime.date) -> str:
    value = answers.get(spec.key)
    if spec.kind == "choice" or spec.is_choice:
        # An answer that is not one of the options falls back to the first: a
        # stale saved answer must not survive an edit that removed its option.
        return value if value in spec.choices else spec.default
    if spec.kind == "choices":
        if value is None:
            return ""
        picked = set(value.split(PICK_SEPARATOR))
        return PICK_SEPARATOR.join(option for option in spec.choices if option in picked)
    if spec.kind == "optional":
        text = fold(spec.default if value is None else value)
        return "yes" if text in ("yes", "y", "true", "1", "on", "ticked") else ""
    if spec.kind == "date":
        answer = dates.parse_date_answer(value or "")
        return (answer or date_default(spec, today)).isoformat()
    return spec.default if value is None or value == "" else value


class _Answers:
    """Answers with defaults, looked up by base label through enclosing scopes."""

    def __init__(self, specs: list[FieldSpec], answers: Mapping[str, str], today: datetime.date):
        self.by_key = {spec.key: spec for spec in specs}
        self.answers = answers
        self.today = today

    def spec(self, base: str, scope: str) -> FieldSpec | None:
        while True:
            found = self.by_key.get(base + scope)
            if found is not None or not scope:
                return found
            scope = scope.rsplit("/", 1)[0]

    def value(self, spec: FieldSpec) -> str:
        return _effective(spec, self.answers, self.today)

    def met(self, condition: Condition, scope: str = "") -> bool:
        key = condition.key
        base = key[: len(key) - len(scope)] if scope and key.endswith(scope) else key
        spec = self.spec(base, scope) or self.by_key.get(key)
        value = self.value(spec) if spec is not None else ""
        if condition.value:
            wanted = fold(condition.value)
            options = (
                value.split(PICK_SEPARATOR)
                if spec is not None and spec.kind == "choices"
                else [value]
            )
            result = any(fold(option) == wanted for option in options)
        else:
            result = bool(value)
        return result != condition.negate


def is_active(spec: FieldSpec, specs: list[FieldSpec], answers: Mapping[str, str]) -> bool:
    """Whether *spec* is live given *answers*: the form dims and skips it if not."""
    state = _Answers(specs, answers, datetime.date.today())
    if not spec.conditions:
        return True
    return any(
        all(state.met(c, spec.scope) for c in alternative) for alternative in spec.conditions
    )


def active_keys(specs: list[FieldSpec], answers: Mapping[str, str]) -> set[str]:
    """The keys of every live question."""
    return {spec.key for spec in specs if is_active(spec, specs, answers)}


# -- rendering ------------------------------------------------------------------


def _display(spec: FieldSpec, value: str) -> str:
    if spec.kind == "choices":
        return spec.join.join(value.split(PICK_SEPARATOR)) if value else ""
    if spec.kind == "date":
        moment = datetime.datetime.combine(datetime.date.fromisoformat(value), datetime.time())
        return dates.format_moment(moment, spec.date_pattern or dates.LEGACY_DATE_PATTERN)
    if spec.kind == "optional":
        return "yes" if value else "no"
    return value


def render(
    template: Template | str,
    answers: Mapping[str, str] | None = None,
    *,
    today: datetime.date | None = None,
) -> str:
    """The template with every field, section and calculation worked out.

    Variables for later stages stay exactly as written. A field nobody
    answered falls back to its default, and then to nothing: a half-answered
    form leaves a gap, never the literal ``${field:...}`` text.
    """
    tree = parse_template(template) if isinstance(template, str) else template
    answers = dict(answers or {})
    specs = form_specs(tree, answers)
    state = _Answers(specs, answers, today or datetime.date.today())
    all_rows: dict[str, list[str]] = {}
    for spec in specs:
        all_rows.setdefault(spec.base_key, []).append(state.value(spec))

    def row_values(scope: str) -> dict[str, str]:
        values: dict[str, str] = {}
        for spec in specs:
            if spec.scope == "" or (scope and scope.startswith(spec.scope)):
                values[spec.base_key] = state.value(spec)
        return values

    def emit(nodes: list[Node], scope: str) -> str:
        out: list[str] = []
        for node in nodes:
            if isinstance(node, Text):
                out.append(node.text)
            elif isinstance(node, Passthrough):
                out.append(node.raw)
            elif isinstance(node, FieldNode):
                spec = state.spec(node.spec.base_key, scope)
                out.append(_display(spec, state.value(spec)) if spec is not None else "")
            elif isinstance(node, CalcNode):
                out.append(_calculate(node, specs, scope, row_values(scope), all_rows))
            else:
                out.append(_section(node, scope))
        return "".join(out)

    def _section(node: Section, scope: str) -> str:
        if node.kind == "format":
            return node.raw + emit(node.body, scope) + ("${end}" if node.closed else "")
        if node.kind == "optional":
            spec = state.spec(fold(node.argument), scope) if node.argument else None
            if spec is not None and not state.value(spec):
                return ""
            return emit(node.body, scope)
        if node.kind == "if":
            met = state.met(_if_condition(node, scope), scope)
            if met:
                return emit(node.body, scope)
            return emit(node.else_body, scope) if node.else_body is not None else ""
        spec = state.spec(fold(node.argument), scope) if node.argument else None
        if spec is None:
            return emit(node.body, scope)
        rows = _rows(answers, spec)
        return "".join(
            emit(node.body, f"{scope}/{spec.base_key}#{number}") for number in range(1, rows + 1)
        )

    return emit(tree.nodes, "")


def _calculate(
    node: CalcNode,
    specs: list[FieldSpec],
    scope: str,
    row_values: Mapping[str, str],
    all_rows: Mapping[str, list[str]],
) -> str:
    labels = sorted({spec.label for spec in specs if spec.kind in ("number", "text", "choice")})
    try:
        formula = calc.parse_formula(node.expression, labels, places=node.places)
        return calc.evaluate(formula, row_values, all_rows)
    except calc.CalcError:
        return ""


def has_template_syntax(text: str) -> bool:
    """Whether *text* has anything :func:`render` would change."""
    if "${" not in text:
        return False
    for match in _TOKEN.finditer(text):
        keyword, colon, _body = match.group(1).partition(":")
        word = fold(keyword)
        if (
            colon and (word in FIELD_KINDS or word in SECTION_KINDS or word == "calc")
        ) or word == "else":
            return True
    return False


def fill_defaults(text: str) -> str:
    """*text* rendered with nothing answered: what an unasked template types."""
    return render(text) if has_template_syntax(text) else text


# -- validation -----------------------------------------------------------------


def template_problems(
    text: str,
    *,
    lookup: Callable[[str, str], str | None] | None = None,
) -> list[str]:
    """Everything wrong with *text*, each said in a sentence, for the manager.

    Covers unclosed sections, stray ends and elses, unknown keywords, invalid
    calculations, dates, keys and conditions, and -- given a *lookup* from
    ``(kind, name)`` to another entry's text -- nesting loops and missing
    entries.
    """
    from quill.core.expansion import keys, nesting

    tree = parse_template(text)
    problems = list(tree.problems)
    specs = form_specs(tree)
    labels = sorted({spec.label for spec in specs})
    known = {spec.base_key for spec in specs}

    def walk(nodes: list[Node]) -> None:
        for node in nodes:
            if isinstance(node, CalcNode):
                try:
                    calc.parse_formula(node.expression, labels, places=node.places)
                except calc.CalcError as error:
                    problems.append(f"{node.raw}: {error.args[0]}")
            elif isinstance(node, Section):
                if node.kind == "if":
                    name = fold(node.argument.partition("=")[0])
                    if name and name not in known:
                        problems.append(f"{node.raw} names {name}, which this entry never asks")
                walk(node.body)
                if node.else_body is not None:
                    walk(node.else_body)
            elif isinstance(node, FieldNode) and node.spec.kind == "date":
                try:
                    date_default_strict(node.spec)
                except dates.DateSyntaxError as error:
                    problems.append(f"the date field {node.spec.label}: {error.args[0]}")

    walk(tree.nodes)
    problems.extend(dates.date_problems(text))
    problems.extend(keys.key_problems(text))
    if lookup is not None:
        problems.extend(nesting.nesting_problems(text, lookup))
    return problems


def date_default_strict(spec: FieldSpec) -> None:
    """Raise :class:`dates.DateSyntaxError` when a date field's default is unreadable."""
    text = spec.default.strip()
    if not text or dates.parse_date_answer(text) is not None:
        return
    start = datetime.datetime(2000, 1, 3)
    if dates.relative_day(start, text) is not None:
        return
    dates.apply_offsets(start, text)
