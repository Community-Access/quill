"""Espanso match files (``match/*.yml``).

Format, from Espanso's own documentation:

- https://espanso.org/docs/matches/basics/ -- ``matches``, ``trigger`` /
  ``triggers``, ``replace``, ``word``, ``propagate_case``, ``label``, the
  ``$|$`` cursor, ``imports``, ``global_vars``.
- https://espanso.org/docs/matches/variables/ -- ``vars`` with ``date``
  (``format``, ``offset``), ``clipboard``, ``echo``, ``choice``, ``random``,
  ``shell``, ``script``, ``form`` and ``match``.
- https://espanso.org/docs/matches/forms/ -- the ``form:`` shorthand with
  ``[[field]]`` and ``form_fields`` (``text``, ``choice``, ``list``).

Mapped: plain replacements, ``$|$``, ``{{var}}`` of type date (any format
Inkwell's date patterns can write, with its ``offset`` as a date step),
clipboard, echo, choice, nested ``match`` variables (as ``${abbr:trigger}``),
and form fields (a multi-line text field as ``${area:...}``), ``label``,
``propagate_case`` (case-insensitive with typed case carried over, which is
what Inkwell's case-insensitive entries already do), several ``triggers`` (one
entry with several triggers), and ``regex`` triggers (a pattern trigger, its
named groups as ``${capture:N}``). **Refused, with the reason:** ``shell`` and
``script`` variables (they run programs), ``image_path``, ``html`` and
``markdown`` bodies, ``random`` variables and offsets that are not whole
minutes. ``imports`` is never followed.

The YAML is read with PyYAML's safe loader (a declared dependency), which
builds only plain data -- no tags that construct objects -- and with a cap on
aliases, so a "billion laughs" file is refused instead of expanded.
"""

from __future__ import annotations

import re
from typing import Any

import yaml  # type: ignore[import-untyped]

from quill.core.expansion.importers._text import (
    as_text,
    date_from_strftime,
    decode_text,
    first_cursor,
    offset_from_seconds,
)
from quill.core.expansion.importers.model import (
    EntrySkipped,
    ImportedEntry,
    ImportRefusedError,
    ImportReport,
    SkipKind,
    literal_notes,
    unsupported,
)

FORMAT_NAME = "Espanso"

#: More aliases than any hand-written match file uses.
_MAX_ALIASES = 64

_VAR_REF = re.compile(r"\{\{\s*([A-Za-z0-9_\-]+)(?:\.([A-Za-z0-9_\-]+))?\s*\}\}")
_FORM_FIELD = re.compile(r"\[\[\s*([A-Za-z0-9_\-]+)\s*\]\]")

_CODE_VARS = {"shell": "runs a shell command", "script": "runs a script"}
_UNSUPPORTED_VARS = {
    "random": "a random choice between texts",
    "global": "a variable from another file",
}

#: A regex trigger's named group, which Espanso's replace names as {{group}}.
_NAMED_GROUP = re.compile(r"\(\?P?<([A-Za-z_][A-Za-z0-9_]*)>")


class _Loader(yaml.SafeLoader):  # type: ignore[misc]
    """The safe loader, counting aliases as it composes."""

    def __init__(self, stream: str) -> None:
        super().__init__(stream)
        self.alias_count = 0

    def compose_node(self, parent: Any, index: Any) -> Any:
        if self.check_event(yaml.AliasEvent):
            self.alias_count += 1
            if self.alias_count > _MAX_ALIASES:
                raise ImportRefusedError(
                    "This file repeats itself through YAML aliases far more than "
                    "a match file does, so it was not read."
                )
        return super().compose_node(parent, index)


def _load(text: str, source_name: str) -> object:
    loader = _Loader(text)
    try:
        return loader.get_single_data()
    except ImportRefusedError:
        raise
    except RecursionError as exc:
        raise ImportRefusedError(f"{source_name} is nested too deeply to read.") from exc
    except yaml.YAMLError as exc:
        raise ImportRefusedError(f"{source_name} is not valid YAML: {exc}") from exc
    finally:
        loader.dispose()


def looks_like(text: str) -> bool:
    """Whether *text* reads like an Espanso match file."""
    return re.search(r"^matches\s*:", text, re.MULTILINE) is not None


def _mapping(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _field_token(name: str, spec: object) -> str:
    """A form field as an Inkwell field or choice."""
    spec = spec if isinstance(spec, dict) else {}
    kind = as_text(spec.get("type")) or "text"
    if kind in {"choice", "list"}:
        values = spec.get("values")
        if isinstance(values, str):
            options = [line.strip() for line in values.splitlines() if line.strip()]
        elif isinstance(values, list):
            options = [as_text(v).strip() for v in values if as_text(v).strip()]
        else:
            options = []
        default = as_text(spec.get("default")).strip()
        if default in options:
            options.remove(default)
            options.insert(0, default)
        if not options:
            raise EntrySkipped(SkipKind.INVALID, f"its choice {name} has no options")
        if any("|" in option or "}" in option for option in options):
            raise EntrySkipped(
                SkipKind.UNSUPPORTED, unsupported("a choice option containing | or }")
            )
        return "${choice:" + name + "|" + "|".join(options) + "}"
    if kind != "text":
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(f"the {kind} form field"))
    default = as_text(spec.get("default"))
    if "}" in default or "{" in default:
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("a default containing a brace"))
    keyword = "area" if spec.get("multiline") or "\n" in default else "field"
    return "${" + keyword + ":" + name + (f"={default}" if default else "") + "}"


def _var_token(var: dict[str, Any], sub: str | None) -> str:
    """One ``{{name}}`` or ``{{name.field}}`` in Inkwell syntax."""
    name = as_text(var.get("name"))
    kind = as_text(var.get("type"))
    params = _mapping(var.get("params"))
    if kind in _CODE_VARS:
        raise EntrySkipped(SkipKind.RUNS_CODE, _CODE_VARS[kind])
    if kind in _UNSUPPORTED_VARS:
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(_UNSUPPORTED_VARS[kind]))
    if kind == "clipboard":
        return "${clipboard}"
    if kind == "echo":
        return as_text(params.get("echo"))
    if kind == "date":
        offset, problem = _offset(params.get("offset"))
        if not problem:
            fmt = as_text(params.get("format")) or "%B %d, %Y"
            text, problem = date_from_strftime(fmt, offset)
        if problem:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(problem))
        return text
    if kind == "match":
        trigger = as_text(params.get("trigger")).strip()
        if not trigger or any(ch in trigger for ch in "{}"):
            raise EntrySkipped(
                SkipKind.INVALID, "includes another match without naming its trigger"
            )
        return "${abbr:" + trigger + "}"
    if kind == "choice":
        return _field_token(name, {"type": "choice", "values": _choice_values(params)})
    if kind == "form":
        fields = _mapping(params.get("fields"))
        if sub is None:
            raise EntrySkipped(SkipKind.INVALID, f"uses the form {name} without naming a field")
        return _field_token(sub, fields.get(sub))
    raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(f"the {kind or 'unnamed'} variable"))


def _offset(raw: object) -> tuple[str, str]:
    """An Espanso date ``offset`` (seconds) as an Inkwell date step."""
    if raw in (None, "", 0, "0"):
        return "", ""
    try:
        seconds = int(str(raw).strip())
    except ValueError:
        return "", f"the date offset {raw}"
    return offset_from_seconds(seconds)


def _choice_values(params: dict[str, Any]) -> list[str]:
    values = params.get("values")
    out: list[str] = []
    for value in values if isinstance(values, list) else []:
        # A value may be {label, id}: the id is what Espanso types.
        out.append(as_text(value.get("id")) if isinstance(value, dict) else as_text(value))
    return out


def _translate(body: str, variables: dict[str, dict[str, Any]]) -> str:
    def _sub(match: re.Match[str]) -> str:
        name, sub = match.group(1), match.group(2)
        var = variables.get(name)
        if var is None:
            raise EntrySkipped(
                SkipKind.INVALID, f"uses a variable named {name} that the file doesn't define"
            )
        return _var_token(var, sub)

    return _VAR_REF.sub(_sub, body)


def _vars_by_name(raw: object) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for var in raw if isinstance(raw, list) else []:
        if isinstance(var, dict) and as_text(var.get("name")):
            out[as_text(var["name"])] = var
    return out


def _body(match: dict[str, Any], variables: dict[str, dict[str, Any]]) -> str:
    """The Inkwell text for one match, or :class:`EntrySkipped`."""
    if "image_path" in match:
        raise EntrySkipped(SkipKind.FORMATTED, unsupported("pictures"))
    if "html" in match or "markdown" in match:
        raise EntrySkipped(SkipKind.FORMATTED, unsupported("formatted text"))
    if "form" in match:
        layout = as_text(match.get("form"))
        fields = _mapping(match.get("form_fields"))
        layout = layout.replace("$|$", "\x00")
        problem: list[EntrySkipped] = []

        def _field(found: re.Match[str]) -> str:
            try:
                return _field_token(found.group(1), fields.get(found.group(1)))
            except EntrySkipped as exc:
                problem.append(exc)
                return ""

        text = _FORM_FIELD.sub(_field, layout)
        if problem:
            raise problem[0]
        return first_cursor(_translate(text, variables).replace("\x00", "$|$"), "$|$")
    if "replace" not in match:
        raise EntrySkipped(SkipKind.EMPTY, "has no text to type")
    body = as_text(match.get("replace")).replace("$|$", "\x00")
    return first_cursor(_translate(body, variables).replace("\x00", "$|$"), "$|$")


def parse(data: bytes, *, source_name: str) -> ImportReport:
    """Every match in one Espanso match file."""
    text, encoding_warning = decode_text(data, source_name)
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    if encoding_warning:
        report.warn(encoding_warning)
    document = _load(text, source_name)
    if document is None:
        return report
    if not isinstance(document, dict):
        raise ImportRefusedError(f"{source_name} is not an Espanso match file.")
    imports = document.get("imports")
    if isinstance(imports, list) and imports:
        report.warn(
            f"This file names {len(imports)} other file"
            f"{'' if len(imports) == 1 else 's'} to include. They were not read; "
            "import each one on its own."
        )
    global_vars = _vars_by_name(document.get("global_vars"))
    matches = document.get("matches")
    if matches is None:
        return report
    if not isinstance(matches, list):
        raise ImportRefusedError(f"{source_name} has a 'matches' entry that is not a list.")
    for number, match in enumerate(matches, start=1):
        _one_match(report, number, match, global_vars)
    return report


def _one_match(
    report: ImportReport, number: int, match: object, global_vars: dict[str, dict[str, Any]]
) -> None:
    ref = f"match {number}"
    if not isinstance(match, dict):
        report.skip(ref, "", SkipKind.INVALID, "is not a match")
        return
    triggers = match.get("triggers")
    names = [as_text(t) for t in triggers] if isinstance(triggers, list) else []
    if as_text(match.get("trigger")):
        names.insert(0, as_text(match.get("trigger")))
    if "regex" in match:
        _regex_match(report, ref, match, global_vars)
        return
    if not names:
        report.skip(ref, "", SkipKind.INVALID, "has no trigger")
        return
    variables = dict(global_vars)
    variables.update(_vars_by_name(match.get("vars")))
    try:
        body = _body(match, variables)
    except EntrySkipped as problem:
        for name in names:
            report.skip(ref, name, problem.kind, problem.reason)
        return
    if not match.get("word"):
        report.warn(
            "Espanso expands an entry as soon as its trigger is typed, even inside "
            "a word, unless the entry says word: true. Inkwell expands a whole word "
            "when you type a space or punctuation after it."
        )
    label = as_text(match.get("label"))
    notes = list(literal_notes(as_text(match.get("replace"))))
    report.add(
        ImportedEntry(
            trigger=names[0],
            expansion=body,
            source_ref=ref,
            description=label,
            case_sensitive=not bool(match.get("propagate_case")),
            notes=tuple(notes),
            aliases=tuple(names[1:]),
        )
    )


def _regex_match(
    report: ImportReport, ref: str, match: dict[str, Any], global_vars: dict[str, dict[str, Any]]
) -> None:
    """A ``regex`` trigger as a pattern trigger; its named groups become captures."""
    # Python reads (?<name>...) as (?P<name>...); Espanso writes either.
    pattern = _NAMED_GROUP.sub(r"(?P<\1>", as_text(match.get("regex")))
    try:
        numbers = dict(re.compile(pattern).groupindex)
    except re.error:
        numbers = {}
    variables = dict(global_vars)
    variables.update(_vars_by_name(match.get("vars")))
    for group, number in numbers.items():
        variables.setdefault(
            group, {"name": group, "type": "echo", "params": {"echo": f"${{capture:{number}}}"}}
        )
    try:
        body = _body(match, variables)
    except EntrySkipped as problem:
        report.skip(ref, pattern, problem.kind, problem.reason)
        return
    report.add(
        ImportedEntry(
            trigger=pattern,
            expansion=body,
            source_ref=ref,
            description=as_text(match.get("label")),
            case_sensitive=not bool(match.get("propagate_case")),
            pattern=True,
            notes=(
                "A pattern trigger: Inkwell matches it when you type a space or "
                "punctuation after it.",
            ),
        )
    )
