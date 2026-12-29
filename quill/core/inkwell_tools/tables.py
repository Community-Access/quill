"""Table Capture: a table from a web page or Word, as plain text (IW-SEL-2).

UI Automation hands over a table as rows of cell texts, with the column
headers when the page marks them (``quill/platform/windows/selection_text.py``).
This is what is copied: one line per row, the values joined by the separator
you chose (a tab by default, so it pastes into a spreadsheet as cells). A
3 by 4 web table copies as 3 lines of 4 values. wx-free.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

__all__ = ["CAPTURE_PARTS", "CapturedTable", "capture_text"]

#: What can be copied, in the order the chooser lists them: (id, label).
CAPTURE_PARTS: tuple[tuple[str, str], ...] = (
    ("table", "The whole table"),
    ("row", "This row"),
    ("column", "This column"),
    ("cell", "This cell"),
    ("headers", "The column headers"),
)


@dataclass(frozen=True, slots=True)
class CapturedTable:
    rows: tuple[tuple[str, ...], ...]
    headers: tuple[str, ...] = ()
    #: The focused cell, 0-based; (-1, -1) when it is not known.
    row: int = -1
    column: int = -1

    @property
    def size(self) -> str:
        width = max((len(r) for r in self.rows), default=0)
        rows = len(self.rows)
        across = "column" if width == 1 else "columns"
        return f"{rows} {'row' if rows == 1 else 'rows'} by {width} {across}"


def _clean(value: str) -> str:
    return " ".join(str(value).split())


def _line(values: Sequence[str], separator: str) -> str:
    return separator.join(_clean(v) for v in values)


def capture_text(table: CapturedTable, part: str, separator: str = "\t") -> str | None:
    """The text *part* of *table* copies as, or ``None`` when there is none."""
    rows = [list(r) for r in table.rows]
    if part == "table":
        return "\n".join(_line(r, separator) for r in rows) if rows else None
    if part == "headers":
        return _line(table.headers, separator) if table.headers else None
    if not 0 <= table.row < len(rows):
        return None
    if part == "row":
        return _line(rows[table.row], separator)
    if part == "column":
        if table.column < 0:
            return None
        values = [r[table.column] for r in rows if table.column < len(r)]
        return "\n".join(_clean(v) for v in values) if values else None
    if part == "cell":
        row = rows[table.row]
        return _clean(row[table.column]) if 0 <= table.column < len(row) else None
    raise ValueError(f"unknown part {part!r}")
