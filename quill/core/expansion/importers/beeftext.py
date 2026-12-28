"""Beeftext backups and combo lists (``.json``).

Format, from Beeftext's source and wiki:

- https://github.com/xmichelo/Beeftext/blob/master/Beeftext/Combo/ComboList.cpp
  -- the top level: ``fileFormatVersion``, ``combos``, ``groups``.
- https://github.com/xmichelo/Beeftext/blob/master/Beeftext/Combo/Combo.cpp --
  a combo: ``uuid``, ``name``, ``keyword``, ``snippet``, ``description``,
  ``matchingMode`` (0 default, 1 strict, 2 loose), ``caseSensitivity``
  (0 default, 1 case-sensitive, 2 case-insensitive), ``enabled``, ``group``
  (a group's uuid). Files before version 10 used ``comboText`` and
  ``substitutionText``; both are read.
- https://github.com/xmichelo/Beeftext/wiki/Variables -- the ``#{...}``
  variables.

Mapped: ``#{clipboard}``, ``#{cursor}``, ``#{input:question}``,
``#{dateTime:format}`` where Inkwell can type the format, ``#{envVar:username}``.
**Skipped, with the reason:** ``#{powershell:...}`` (runs a script),
``#{combo:...}`` / ``#{upper:...}`` / ``#{lower:...}`` / ``#{trim:...}`` (one
entry inside another), ``#{key:...}`` / ``#{shortcut:...}`` / ``#{delay:...}``,
other environment variables, date shifts, and the bare ``#{date}``,
``#{time}`` and ``#{dateTime}``, which follow the Windows region format and so
would type something different from Inkwell's long date.
"""

from __future__ import annotations

import re

from quill.core.expansion.importers._text import (
    as_text,
    date_from_pattern,
    decode_text,
    load_json,
    normalise_newlines,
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

FORMAT_NAME = "Beeftext"

_VARIABLE = re.compile(r"#\{(.*?)\}")
_SHIFT = re.compile(r"^[+-]\d+[yMwdhmsz]")


def looks_like(document: object) -> bool:
    return isinstance(document, dict) and isinstance(document.get("combos"), list)


def _variable(content: str) -> str:
    name, _, argument = content.partition(":")
    lowered = name.strip().lower()
    if lowered == "clipboard" and not argument:
        return "${clipboard}"
    if lowered == "cursor" and not argument:
        return "${cursor}"
    if lowered == "input":
        if "=" in argument or "|" in argument:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("a question containing = or |"))
        return "${field:" + (argument.strip() or "Text") + "}"
    if lowered == "powershell":
        raise EntrySkipped(SkipKind.RUNS_CODE, "runs a PowerShell script")
    if lowered in {"combo", "upper", "lower", "trim"}:
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("one entry inside another"))
    if lowered in {"key", "shortcut"}:
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("pressing keys"))
    if lowered == "delay":
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("pauses while typing"))
    if lowered == "envvar":
        if argument.strip().lower() == "username":
            return "${username}"
        raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("environment variables"))
    if lowered in {"date", "time", "datetime"} and not argument:
        raise EntrySkipped(
            SkipKind.UNSUPPORTED, unsupported("dates and times in your Windows region format")
        )
    if lowered == "datetime":
        fmt = argument
        if _SHIFT.match(argument):
            shift, _, fmt = argument.partition(":")
            if shift:
                raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported("dates before or after today"))
        text, problem = date_from_pattern(fmt)
        if problem:
            raise EntrySkipped(SkipKind.UNSUPPORTED, unsupported(problem))
        return text
    # Beeftext types anything else exactly as written.
    return "#{" + content + "}"


def _translate(snippet: str) -> str:
    translated = _VARIABLE.sub(lambda m: _variable(m.group(1)), snippet)
    before, marker, after = translated.partition("${cursor}")
    return before + marker + after.replace("${cursor}", "") if marker else translated


def parse(data: bytes, *, source_name: str) -> ImportReport:
    """Every combo in one Beeftext backup or combo list."""
    text, encoding_warning = decode_text(data, source_name)
    report = ImportReport(format_name=FORMAT_NAME, source_name=source_name)
    if encoding_warning:
        report.warn(encoding_warning)
    document = load_json(text, source_name)
    if not isinstance(document, dict) or not looks_like(document):
        raise ImportRefusedError(f"{source_name} is not a Beeftext combo list.")
    groups: dict[str, tuple[str, bool]] = {}
    for group in document.get("groups") or []:
        if isinstance(group, dict):
            groups[as_text(group.get("uuid"))] = (
                as_text(group.get("name")),
                group.get("enabled", True) is not False,
            )
    combos = document["combos"]
    if combos:
        report.warn(
            "Beeftext expands a combo as soon as its keyword is typed. Inkwell "
            "expands it when you type a space or punctuation after it."
        )
    for number, combo in enumerate(combos, start=1):
        _one_combo(report, number, combo, groups)
    return report


def _one_combo(
    report: ImportReport, number: int, combo: object, groups: dict[str, tuple[str, bool]]
) -> None:
    ref = f"combo {number}"
    if not isinstance(combo, dict):
        report.skip(ref, "", SkipKind.INVALID, "is not a combo")
        return
    keyword = as_text(combo.get("keyword")) or as_text(combo.get("comboText"))
    snippet = as_text(combo.get("snippet"))
    if "snippet" not in combo:
        snippet = as_text(combo.get("substitutionText"))
    try:
        expansion = _translate(normalise_newlines(snippet))
    except EntrySkipped as skip:
        report.skip(ref, keyword, skip.kind, skip.reason)
        return
    group_name, group_enabled = groups.get(as_text(combo.get("group")), ("", True))
    notes = list(literal_notes(snippet))
    if combo.get("matchingMode") == 2 or combo.get("useLooseMatch") is True:
        notes.append("Beeftext matched it inside words; Inkwell expands whole words.")
    name = as_text(combo.get("name"))
    description = as_text(combo.get("description"))
    report.add(
        ImportedEntry(
            trigger=keyword,
            expansion=expansion,
            source_ref=ref,
            description=" - ".join(part for part in (name, description) if part),
            case_sensitive=combo.get("caseSensitivity") == 1,
            enabled=combo.get("enabled", True) is not False and group_enabled,
            source_group=group_name,
            notes=tuple(notes),
        )
    )
