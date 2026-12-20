"""Indentation inference and announcement helpers (EDS-18).

Infer Indentation reports the document's indent unit and
can adopt it, while an opt-in mode announces indentation-level changes while
navigating by line. UI-framework agnostic so it can be unit-tested without
``wx``.
"""

from __future__ import annotations

from collections import Counter

__all__ = [
    "describe_indent_change",
    "describe_indent_unit",
    "indent_columns",
    "infer_indent_unit",
]

DEFAULT_TAB_WIDTH = 4


def infer_indent_unit(text: str) -> str | None:
    """Return the inferred indent unit (``"\\t"`` or N spaces), or ``None``.

    If any indented line uses tabs and none use spaces, the unit is a tab.
    Otherwise the unit is the most common step *into* an indent -- how far a
    line is indented past the line before it (Row 21). A tie goes to an even
    step, then the smaller one. A greatest common divisor of every width let
    one odd line, such as the `` * `` of a block comment or a continuation
    aligned under a bracket, turn a four-space file into "1 space".
    """
    tab_lines = 0
    steps: Counter[int] = Counter()
    previous = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        lead = line[: len(line) - len(line.lstrip())]
        if "\t" in lead:
            tab_lines += 1
            continue
        if lead.count(" ") != len(lead):
            continue  # other whitespace: not a space indent
        if len(lead) > previous:
            steps[len(lead) - previous] += 1
        previous = len(lead)
    if steps:
        unit = min(steps, key=lambda step: (-steps[step], step % 2, step))
        return " " * unit
    if tab_lines:
        return "\t"
    return None


def describe_indent_unit(unit: str | None) -> str:
    """Return a screen-reader-friendly phrase for an inferred indent unit."""
    if unit is None:
        return "no indentation"
    if unit == "\t":
        return "tab"
    count = len(unit)
    return f"{count} space" if count == 1 else f"{count} spaces"


def indent_columns(line: str, *, tab_width: int = DEFAULT_TAB_WIDTH) -> int:
    """Return the visual indentation width of ``line`` in columns."""
    columns = 0
    for char in line:
        if char == "\t":
            columns += tab_width - (columns % tab_width)
        elif char == " ":
            columns += 1
        else:
            break
    return columns


def describe_indent_change(previous: int, current: int) -> str | None:
    """Describe a change in indentation columns, or ``None`` if unchanged."""
    if current > previous:
        return f"Indent {current}"
    if current < previous:
        return f"Outdent {current}"
    return None
