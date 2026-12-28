"""Raycast snippet exports (``.json``).

Format, from Raycast's manual:

- https://manual.raycast.com/snippets/how-to-import-snippets -- a JSON array
  of snippets, each with ``name`` and ``text`` and optionally ``keyword``.
- https://manual.raycast.com/dynamic-placeholders -- ``{clipboard}``,
  ``{cursor}``, ``{date}``, ``{time}``, ``{datetime}``, ``{day}``,
  ``{argument name="..." default="..." options="a, b"}``, ``{selection}``,
  ``{uuid}``, ``{snippet name="..."}``, ``{browser-tab}``, ``{calculator}``,
  attributes such as ``format`` and ``offset``, and ``| modifier`` chains.

Mapped: ``{clipboard}``, ``{cursor}``, ``{argument}`` (a field, or a choice
when it has options), ``{date format="..."}`` with a date ``offset`` such as
``+3d`` (a date pattern with a date step), ``{date}``, ``{time}`` and
``{datetime}`` without a format (the Windows region's short formats),
``{day}`` (the weekday's name), and ``{snippet name="..."}`` (the other
snippet, as ``${abbr:...}``, by its keyword or name). A snippet without a
keyword is imported for Quick Insert only, under its name. **Skipped, with the
reason:** ``{selection}``, ``{uuid}``, ``{browser-tab}`` (it reads a web
page), ``{calculator}``, older clipboard entries (``offset``) and modifiers.
"""

from __future__ import annotations

import re

from quill.core.expansion.importers._text import (
    as_text,
    date_from_pattern,
    decode_text,
    load_json,
    normalise_newlines,
    offset_from_steps,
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

FORMAT_NAME = "Raycast"

_PLACEHOLDER = re.compile(
    r"\{(clipboard|cursor|date|time|datetime|day|argument|selection|uuid|snippet|"
    r"browser-tab|calculator)((?:\s[^{}]*)?)\}"
)
_ATTRIBUTE = re.compile(r'([A-Za-z-]+)\s*=\s*"([^"]*)"')

_UNSUPPORTED = {
    "selection": "the selected text",
    "uuid": "unique identifiers",
    "browser-tab": "reading a web page",
    "calculator": "calculations",
}

#: Raycast's date placeholders with no format, in the Windows region's formats.
_REGION = {
    "date": "${date:short}",
    "time": "${time:short}",
    "datetime": "${date:short} ${time:short}",
}


def _snippets(document: object) -> list[object] | None:
    if isinstance(document, list):
        return document
    if isinstance(document, dict) and isinstance(document.get("snippets"), list):
        return list(document["snippets"])
    return None


def looks_like(document: object) -> bool:
    rows = _snippets(document)
    if not rows:
        return False
    first = rows[0]
    return isinstance(first, dict) and "text" in first and "name" in first


class _Translator:
    def __init__(self, triggers: dict[str, str] | None = None) -> None:
        self.unnamed_arguments = 0
        #: Snippet name (folded) -> the trigger it is imported under.
        self.triggers = triggers or {}

    def placeholder(self, match: re.Match[str]) -> str:
        kind, tail = match.group(1), match.group(2) or ""
        attributes_text, _, modifiers = tail.partition("|")
        if modifiers.strip():
            raise EntrySkipped(
                SkipKind.UNSUPPORTED, unsupported(f"the modifier | {modifiers.strip()}")
            )
        attributes = dict(_ATTRIBUTE.findall(attributes_text))
        if kind in _UNSUPPORTED:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(_UNSUPPORTED[kind]))
        if kind == "clipboard":
            if attributes.get("offset", "0").strip() not in {"", "0"}:
                raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("older clipboard entries"))
            return "${clipboard}"
        if kind == "cursor":
            return "${cursor}"
        if kind == "argument":
            return self.argument(attributes)
        if kind == "snippet":
            return self.snippet(attributes)
        offset, problem = offset_from_steps(attributes.get("offset", ""))
        if problem:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(problem))
        pattern = "dddd" if kind == "day" else attributes.get("format", "")
        if not pattern:
            # The region's own formats, moved by the offset when there is one.
            return _REGION[kind].replace(":short", offset + ":short")
        text, problem = date_from_pattern(pattern, offset)
        if problem:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(problem))
        return text

    def snippet(self, attributes: dict[str, str]) -> str:
        name = attributes.get("name", "").strip()
        trigger = self.triggers.get(name.casefold(), "")
        if not trigger:
            raise EntrySkipped(
                SkipKind.UNSUPPORTED,
                unsupported(f"a snippet named {name} that is not in this file"),
            )
        return "${abbr:" + trigger + "}"

    def argument(self, attributes: dict[str, str]) -> str:
        name = attributes.get("name", "").strip()
        if not name:
            self.unnamed_arguments += 1
            name = f"Argument {self.unnamed_arguments}"
        default = attributes.get("default", "").strip()
        options = [o.strip() for o in attributes.get("options", "").split(",") if o.strip()]
        if any(ch in name + default + "".join(options) for ch in "|=}"):
            raise EntrySkipped(
                SkipKind.UNSUPPORTED, unsupported("an argument containing |, = or }")
            )
        if options:
            if default in options:
                options.remove(default)
                options.insert(0, default)
            return "${choice:" + name + "|" + "|".join(options) + "}"
        return "${field:" + name + (f"={default}" if default else "") + "}"


def _translate(text: str, triggers: dict[str, str] | None = None) -> str:
    translated = _PLACEHOLDER.sub(_Translator(triggers).placeholder, text)
    before, marker, after = translated.partition("${cursor}")
    return before + marker + after.replace("${cursor}", "") if marker else translated


def parse(data: bytes, *, source_name: str) -> ImportReport:
    """Every snippet in one Raycast export."""
    text, encoding_warning = decode_text(data, source_name)
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    if encoding_warning:
        report.warn(encoding_warning)
    document = load_json(text, source_name)
    rows = _snippets(document)
    if rows is None:
        raise ImportRefusedError(f"{source_name} is not a Raycast snippet export.")
    # Every snippet's trigger by name first, so {snippet name="..."} can point
    # at one further down the file.
    triggers: dict[str, str] = {}
    for row in rows:
        if isinstance(row, dict):
            row_name = as_text(row.get("name")).strip()
            row_trigger = as_text(row.get("keyword")).strip() or row_name
            if row_name and row_trigger:
                triggers.setdefault(row_name.casefold(), row_trigger)
    for number, row in enumerate(rows, start=1):
        ref = f"snippet {number}"
        if not isinstance(row, dict):
            report.skip(ref, "", SkipKind.INVALID, "is not a snippet")
            continue
        name = as_text(row.get("name")).strip()
        keyword = as_text(row.get("keyword")).strip()
        if keyword:
            report.warn(
                "Raycast expands a keyword as soon as it is typed. Inkwell expands "
                "it when you type a space or punctuation after it."
            )
        body = normalise_newlines(as_text(row.get("text")))
        try:
            expansion = _translate(body, triggers)
        except EntrySkipped as skip:
            report.skip(ref, keyword or name, skip.kind, skip.reason)
            continue
        report.add(
            ImportedEntry(
                trigger=keyword or name,
                expansion=expansion,
                source_ref=ref,
                description=name if keyword else "",
                quick_insert_only=not keyword,
                notes=literal_notes(body),
            )
        )
    return report
