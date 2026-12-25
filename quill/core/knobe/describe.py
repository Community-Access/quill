"""Say what a KNOBE inspection found, in plain language (#4155).

One place writes every sentence either editor speaks or shows about a KNOBE,
so QUILL and QUILL Lite cannot describe the same file differently. Two kinds
of output:

* :func:`integrity_sentence` -- the short result announced once on open and
  repeated on demand.
* :func:`provenance_text` -- the full, reviewable record for the Document
  Provenance window: the integrity result first, then what the sealed record
  declares, then the unsealed frontmatter, then the technical values.

Everything from the file is rendered through ``safe_text``, so a crafted title
cannot fake a line of this report, and nothing is ever opened, fetched or run.
The record's claims -- who wrote it, its license, what it may be used for --
are shown as **declarations**: a matching seal means the file is consistent
with its seal, not that the claims are true. wx-free, strict-typed.
"""

from __future__ import annotations

from typing import Any

from quill.core.knobe.verify import KnobeReport, safe_text

__all__ = [
    "KNOBE_SUFFIX",
    "WHAT_THE_CHECKS_COVER",
    "integrity_sentence",
    "is_knobe_path",
    "provenance_text",
    "source_links",
]

KNOBE_SUFFIX = ".knobe.md"

WHAT_THE_CHECKS_COVER = (
    "There are two checks. The metadata check compares the provenance record with "
    "the seal stored inside it. The document text check compares the words you read "
    "with a second seal in that record, when the author included one. A match means "
    "the file has not changed since it was sealed. It does not prove who wrote it, "
    "that it is accurate, or that its license is right: those are the author's "
    "statements."
)

#: Fields shown in their own sections; anything else is listed under "Other fields".
_SHOWN = frozenset({
    "title",
    "subtitle",
    "summary",
    "content_type",
    "created_date",
    "language",
    "license",
    "license_url",
    "privacy_level",
    "quarantine_status",
    "identity_status",
    "attribution",
    "use_conditions",
    "fidelity_limits",
    "parents",
    "accessibility",
    "transformation_history",
    "canonical_url",
    "spec_version",
    "payload_hash",
    "body_hash",
    "id",
    "tags",
})

_MAX_LIST_ITEMS = 50
_MAX_DEPTH = 6


def is_knobe_path(path: object) -> bool:
    """True when *path* is named as a KNOBE (``.knobe.md``, any letter case)."""
    return str(path).lower().endswith(KNOBE_SUFFIX)


def _body_sentence(report: KnobeReport) -> str:
    if report.body == "match":
        return "Document text verified."
    if report.body == "mismatch":
        return "Document text differs from its seal."
    if report.body == "no_seal":
        return "No document text seal."
    return "Document text unchecked."


def integrity_sentence(report: KnobeReport) -> str:
    """The concise result: what each check found, worst news included."""
    if report.integrity == "unreadable":
        if report.unsupported_version:
            return (
                f"This file uses KNOBE version {report.unsupported_version}, which is not "
                "supported. Nothing was verified."
            )
        if report.block_count == 0:
            return "No KNOBE metadata was found in this file. Nothing was verified."
        return "Metadata could not be read. Nothing was verified."
    parts: list[str] = []
    if report.multiple_blocks:
        parts.append(
            f"Multiple metadata blocks. Checked block {report.block_used} of {report.block_count}."
        )
    if report.integrity == "failed":
        parts.append("Metadata seal does not match. Document text unchecked.")
        if report.conformance == "invalid":
            parts.append("File format is invalid.")
        return " ".join(parts)
    if report.conformance == "invalid":
        parts.append("Metadata seal matches. File format is invalid.")
        parts.append(_body_sentence(report))
        return " ".join(parts)
    if report.body == "match" and not report.multiple_blocks:
        parts.append("Metadata and document text verified.")
    else:
        parts.append("Metadata verified.")
        parts.append(_body_sentence(report))
    return " ".join(parts)


def _scalar(value: Any) -> str:
    if value is None:
        return "not stated"
    if value is True:
        return "yes"
    if value is False:
        return "no"
    return safe_text(str(value))


def _label(key: str) -> str:
    return safe_text(key.replace("_", " ").strip().capitalize() or "Unnamed", 80)


def _render(value: Any, indent: str, depth: int = 0) -> list[str]:
    """A nested value as indented lines; opaque fields are shown, never dropped."""
    if depth > _MAX_DEPTH:
        return [indent + "(more detail than can be shown here)"]
    if isinstance(value, dict):
        lines: list[str] = []
        for key, item in list(value.items())[:_MAX_LIST_ITEMS]:
            if isinstance(item, (dict, list)):
                lines.append(f"{indent}{_label(str(key))}:")
                lines.extend(_render(item, indent + "  ", depth + 1))
            else:
                lines.append(f"{indent}{_label(str(key))}: {_scalar(item)}")
        if len(value) > _MAX_LIST_ITEMS:
            lines.append(f"{indent}(and {len(value) - _MAX_LIST_ITEMS} more)")
        return lines
    if isinstance(value, list):
        lines = []
        for index, item in enumerate(value[:_MAX_LIST_ITEMS], 1):
            if isinstance(item, (dict, list)):
                lines.append(f"{indent}{index}.")
                lines.extend(_render(item, indent + "  ", depth + 1))
            else:
                lines.append(f"{indent}{index}. {_scalar(item)}")
        if len(value) > _MAX_LIST_ITEMS:
            lines.append(f"{indent}(and {len(value) - _MAX_LIST_ITEMS} more)")
        return lines
    return [indent + _scalar(value)]


def _section(lines: list[str], heading: str, body: list[str]) -> None:
    if body:
        lines.extend(["", heading, *body])


def _field(payload: dict[str, Any], key: str, label: str) -> list[str]:
    if key not in payload:
        return []
    value = payload[key]
    if isinstance(value, (dict, list)):
        return [f"{label}:", *_render(value, "  ")]
    return [f"{label}: {_scalar(value)}"]


def _contributors(payload: dict[str, Any]) -> list[str]:
    attribution = payload.get("attribution")
    if not isinstance(attribution, dict):
        return _field(payload, "attribution", "Attribution")
    lines: list[str] = []
    sources = attribution.get("sources")
    if isinstance(sources, list):
        for index, source in enumerate(sources[:_MAX_LIST_ITEMS], 1):
            if isinstance(source, dict):
                name = _scalar(source.get("author", source.get("role")))
                lines.append(f"{index}. {name}")
                for key, item in source.items():
                    if key != "author":
                        lines.extend(_render({key: item}, "   "))
            else:
                lines.append(f"{index}. {_scalar(source)}")
    for key, item in attribution.items():
        if key != "sources":
            lines.extend(_render({key: item}, ""))
    return lines


def source_links(report: KnobeReport) -> list[tuple[str, str]]:
    """``(label, url)`` for each web link the record names, for explicit opening.

    Only ``http`` and ``https`` links are offered. Nothing opens one until the
    reader chooses it; listing them makes no request.
    """
    found: list[tuple[str, str]] = []

    def visit(value: Any, label: str, depth: int) -> None:
        if depth > _MAX_DEPTH or len(found) >= _MAX_LIST_ITEMS:
            return
        if isinstance(value, str):
            lowered = value.lower()
            if lowered.startswith(("http://", "https://")) and not any(
                ord(ch) < 0x21 or ord(ch) == 0x7F for ch in value
            ):
                found.append((safe_text(label, 80), value))
        elif isinstance(value, dict):
            title = value.get("title") or value.get("author") or label
            for key, item in value.items():
                inner = str(title) if key.endswith("url") and isinstance(title, str) else str(key)
                visit(item, f"{_label(inner)} ({_label(str(key)).lower()})", depth + 1)
        elif isinstance(value, list):
            for item in value:
                visit(item, label, depth + 1)

    if report.payload is not None:
        for key, item in report.payload.items():
            visit(item, _label(str(key)), 0)
    return found


def provenance_text(report: KnobeReport, *, name: str = "") -> str:
    """The whole provenance record as plain, line-by-line reviewable text."""
    lines: list[str] = ["Document Provenance" + (f": {safe_text(name, 120)}" if name else "")]

    check: list[str] = [integrity_sentence(report)]
    if report.integrity == "unreadable" and report.reason:
        check.append(f"Reason: {report.reason}")
    if report.body_reason and report.body != "match":
        check.append(report.body_reason)
    if report.conformance == "valid":
        check.append("File format: valid.")
    elif report.integrity != "unreadable":
        word = "invalid" if report.conformance == "invalid" else "valid, with warnings"
        check.append(f"File format: {word}.")
    check.extend(f"  - {issue}" for issue in report.issues if report.integrity != "unreadable")
    check.append(WHAT_THE_CHECKS_COVER)
    _section(lines, "INTEGRITY", check)

    payload = report.payload
    if payload is None:
        _section(
            lines,
            "PROVENANCE",
            ["No provenance could be read from this file. View Original shows its contents."],
        )
    else:
        if report.payload_trusted:
            standing = (
                "The values below come from the sealed record. They are the author's declarations."
            )
        else:
            standing = (
                "UNVERIFIED. The seal on this record does not match or could not be "
                "checked, so the values below may have been changed. Treat them as claims."
            )
        about = [standing]
        for key, label in (
            ("title", "Title"),
            ("subtitle", "Subtitle"),
            ("summary", "Summary"),
            ("content_type", "Kind of document"),
            ("created_date", "Created"),
            ("language", "Language"),
            ("canonical_url", "Published at"),
            ("id", "Identifier"),
            ("tags", "Tags"),
        ):
            about.extend(_field(payload, key, label))
        _section(lines, "ABOUT THIS DOCUMENT", about)
        _section(lines, "CONTRIBUTORS AND SOURCES (declared)", _contributors(payload))
        terms: list[str] = []
        for key, label in (
            ("license", "License"),
            ("license_url", "License link"),
            ("privacy_level", "Privacy label"),
            ("quarantine_status", "Review status"),
            ("identity_status", "Identity"),
            ("use_conditions", "Use conditions"),
        ):
            terms.extend(_field(payload, key, label))
        if terms:
            terms.append(
                "A privacy label travels with the document as a request. It does not "
                "restrict who can open the file."
            )
        _section(lines, "LICENSE, PRIVACY AND USE (declared)", terms)
        _section(lines, "FIDELITY LIMITS", _field(payload, "fidelity_limits", "Limits"))
        lineage: list[str] = []
        for key, label in (
            ("parents", "Adapted or derived from"),
            ("accessibility", "Accessibility adaptation"),
            ("transformation_history", "What was changed, by whom, and when"),
        ):
            lineage.extend(_field(payload, key, label))
        if lineage:
            lineage.append(
                "A source named here by its seal was not fetched or checked by opening this file."
            )
        _section(lines, "ADAPTATION AND HISTORY", lineage)
        other = {k: v for k, v in payload.items() if k not in _SHOWN}
        _section(lines, "OTHER FIELDS", _render(other, "") if other else [])

    if report.frontmatter:
        unsealed = [
            "These values sit at the top of the file outside the seal, so anyone could "
            "have changed them. Where they differ from the sealed record, trust the record."
        ]
        unsealed.extend(
            f"{_label(key)}: {safe_text(value)}"
            for key, value in list(report.frontmatter.items())[:_MAX_LIST_ITEMS]
        )
        _section(lines, "UNSEALED FRONTMATTER", unsealed)

    technical: list[str] = []
    if payload is not None:
        technical.extend(_field(payload, "spec_version", "KNOBE version"))
    if report.block_count:
        technical.append(
            f"Metadata blocks in the file: {report.block_count}. "
            f"Checked: block {report.block_used}."
        )
    if report.stored_hash:
        technical.append(f"Metadata seal stored in the file: {safe_text(report.stored_hash, 80)}")
    if report.computed_hash:
        technical.append(f"Metadata seal computed now: {report.computed_hash}")
    if payload is not None and "body_hash" in payload:
        technical.append(f"Document text seal stored: {safe_text(str(payload['body_hash']), 80)}")
    if report.computed_body_hash:
        technical.append(f"Document text seal computed now: {report.computed_body_hash}")
    _section(lines, "TECHNICAL DETAILS", technical)
    return "\n".join(lines) + "\n"
