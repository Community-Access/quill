"""Defensive RTF scanning for QUILL's native RTF surface.

RTF is a historically dangerous format: it can embed OLE objects and executables
(``\\object``/``\\objdata``), binary blobs (``\\bin``), and fields that fetch remote
resources (``INCLUDEPICTURE``, auto-updating links). ``docs/QUILL-PRD.md`` requires that
any native RTF surface parse defensively, refuse embedded executables and OLE
objects, and never fetch a remote resource without explicit consent.

This module is wx-free and runs *before* any byte of RTF reaches a native control.
:func:`scan_rtf_safety` returns a report describing what was blocked or flagged and
a sanitized copy with the dangerous groups removed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

__all__ = ["RtfSafetyReport", "scan_rtf_safety"]

# Destination control words whose entire group is removed before loading. These
# carry embedded objects / binary payloads that have no place in a text document.
_DANGEROUS_DESTINATIONS: frozenset[str] = frozenset({
    "object",
    "objdata",
    "objclass",
    "objemb",
    "objautlink",
    "objalias",
    "datastore",
})

_DESTINATION_LABELS: dict[str, str] = {
    "object": "embedded OLE object",
    "objdata": "embedded object data",
    "objclass": "embedded object class",
    "objemb": "embedded OLE object",
    "objautlink": "auto-updating linked object",
    "objalias": "object alias",
    "datastore": "embedded data store",
}

# Field instructions that fetch remote content; flagged for consent, not auto-run.
_REMOTE_FIELD_RE = re.compile(r"INCLUDEPICTURE|INCLUDETEXT|DDEAUTO", re.IGNORECASE)
# ``\\bin`` with its optional (possibly negative) parameter; the lookahead keeps
# ``\\binfoo`` from matching.
_BIN_WORD_RE = re.compile(r"\\bin(-?\d*)(?![A-Za-z])")


@dataclass(slots=True)
class RtfSafetyReport:
    """The outcome of scanning an RTF document for unsafe constructs."""

    safe: bool
    sanitized_rtf: str
    blocked: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# RTF ignores CR and LF everywhere; a space or tab at the head of a group is
# treated alike so ``{<CR/LF>\\object`` and ``{ \\object`` cannot slip past.
_GROUP_WHITESPACE = " \t\r\n"


def _skip_whitespace(rtf: str, index: int) -> int:
    length = len(rtf)
    while index < length and rtf[index] in _GROUP_WHITESPACE:
        index += 1
    return index


def _group_start_destination(rtf: str, brace_index: int) -> str | None:
    """Return the destination control word a group opens with, if dangerous.

    Handles the optional ``\\*`` ignorable-destination marker, e.g.
    ``{\\*\\objdata ...}``, and whitespace (including CR/LF) before either.
    """
    length = len(rtf)
    index = _skip_whitespace(rtf, brace_index + 1)
    if index + 1 < length and rtf[index] == "\\" and rtf[index + 1] == "*":
        index = _skip_whitespace(rtf, index + 2)
    if index >= length or rtf[index] != "\\":
        return None
    index += 1
    start = index
    while index < length and rtf[index].isalpha():
        index += 1
    word = rtf[start:index]
    return word if word in _DANGEROUS_DESTINATIONS else None


def _bin_extent(rtf: str, index: int) -> tuple[int, int] | None:
    """Return ``(end, payload_length)`` when a ``\\binN`` control word starts here.

    ``end`` is the index just past the control word, its optional space
    delimiter and its ``N`` payload characters, so a caller can drop the payload
    as a unit rather than letting it surface as document text.
    """
    match = _BIN_WORD_RE.match(rtf, index)
    if match is None:
        return None
    digits = match.group(1)
    count = max(int(digits), 0) if digits not in ("", "-") else 0
    end = match.end()
    if end < len(rtf) and rtf[end] == " ":
        end += 1
    return min(end + count, len(rtf)), count


def _strip_dangerous_groups(rtf: str) -> tuple[str, list[str], bool]:
    out: list[str] = []
    blocked: list[str] = []
    removed_binary = False
    index = 0
    length = len(rtf)
    while index < length:
        char = rtf[index]
        if char == "\\":
            if rtf.startswith(("\\{", "\\}", "\\\\"), index):
                # Escaped brace/backslash: copy both characters verbatim.
                out.append(rtf[index : index + 2])
                index += 2
                continue
            extent = _bin_extent(rtf, index)
            if extent is not None:
                # Drop the control word and its payload; an empty group keeps
                # a preceding control word delimited from the text after it.
                end, count = extent
                removed_binary = removed_binary or count > 0
                out.append("{}")
                index = end
                continue
        if char == "{":
            destination = _group_start_destination(rtf, index)
            if destination is not None:
                label = _DESTINATION_LABELS.get(destination, destination)
                if label not in blocked:
                    blocked.append(label)
                index = _skip_group(rtf, index)
                continue
        out.append(char)
        index += 1
    return "".join(out), blocked, removed_binary


def _skip_group(rtf: str, brace_index: int) -> int:
    """Return the index just past the group opened at ``brace_index``.

    A ``\\binN`` payload inside the group is skipped as a unit, so braces in
    the binary data cannot end the group early or keep it open.
    """
    depth = 0
    index = brace_index
    length = len(rtf)
    while index < length:
        char = rtf[index]
        if char == "\\":
            if index + 1 < length and rtf[index + 1] in "{}\\":
                index += 2
                continue
            extent = _bin_extent(rtf, index)
            if extent is not None:
                index = extent[0]
                continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index + 1
        index += 1
    return length


def scan_rtf_safety(rtf: str) -> RtfSafetyReport:
    """Scan and sanitize an RTF document string.

    Embedded objects and binary payloads (with their bytes) are stripped; remote-fetching fields are
    flagged as warnings (the caller decides whether to honor them, per QUILL's
    no-silent-network rule). ``safe`` is ``True`` only when nothing had to be
    blocked.
    """
    sanitized, blocked, removed_binary = _strip_dangerous_groups(rtf)
    warnings: list[str] = []
    if removed_binary:
        # Binary payloads are removed, not flagged: report them with what was blocked.
        blocked.append("binary data")
    if _REMOTE_FIELD_RE.search(sanitized):
        warnings.append("remote content references")
    return RtfSafetyReport(
        safe=not blocked,
        sanitized_rtf=sanitized,
        blocked=blocked,
        warnings=warnings,
    )
