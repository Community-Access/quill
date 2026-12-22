"""Conservative table detection and row/column navigation hints."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from statistics import median
from typing import Protocol


class BoxedLine(Protocol):
    text: str
    bounds: tuple[int, int, int, int] | None


@dataclass(frozen=True, slots=True)
class TableBlock:
    row: int
    column: int
    text: str
    bounds: tuple[int, int, int, int]
    row_span: int = 1
    col_span: int = 1

    def covers(self, row: int, column: int) -> bool:
        return (
            self.row <= row < self.row + self.row_span
            and self.column <= column < self.column + self.col_span
        )

    def as_json(self) -> dict:
        return {
            "row": self.row,
            "column": self.column,
            "text": self.text,
            "bounds": list(self.bounds),
            "row_span": self.row_span,
            "col_span": self.col_span,
        }

    @classmethod
    def from_json(cls, raw: object) -> TableBlock:
        if not isinstance(raw, dict):
            raise ValueError("Invalid table cell")
        bounds = raw.get("bounds")
        if (
            not isinstance(bounds, list)
            or len(bounds) != 4
            or not all(type(value) is int for value in bounds)
            or bounds[2] <= bounds[0]
            or bounds[3] <= bounds[1]
        ):
            raise ValueError("Invalid table cell bounds")
        row = raw.get("row")
        column = raw.get("column")
        row_span = raw.get("row_span", 1)
        col_span = raw.get("col_span", 1)
        text = raw.get("text", "")
        if (
            type(row) is not int
            or row < 1
            or type(column) is not int
            or column < 1
            or type(row_span) is not int
            or row_span < 1
            or type(col_span) is not int
            or col_span < 1
            or not isinstance(text, str)
            or len(text) > 20_000
        ):
            raise ValueError("Invalid table cell")
        return cls(
            row,
            column,
            text,
            (bounds[0], bounds[1], bounds[2], bounds[3]),
            row_span,
            col_span,
        )


@dataclass(frozen=True, slots=True)
class TableGrid:
    blocks: tuple[TableBlock, ...]
    rows: int
    columns: int
    header_rows: int
    reliable: bool

    def block_at(self, row: int, column: int) -> TableBlock | None:
        wanted_row, wanted_column = row + 1, column + 1
        for block in self.blocks:
            if block.covers(wanted_row, wanted_column):
                return block
        return None

    def cell(self, row: int, column: int) -> str:
        block = self.block_at(row, column)
        return block.text if block is not None else ""

    def with_cell(self, row: int, column: int, text: str) -> TableGrid:
        if not isinstance(text, str) or len(text) > 20_000:
            raise ValueError("Table cell text is too large.")
        block = self.block_at(row, column)
        if block is None:
            raise ValueError("Choose an existing table cell.")
        changed = replace(block, text=text)
        blocks = tuple(changed if item is block else item for item in self.blocks)
        return replace(self, blocks=blocks, reliable=True)

    def merge_right(self, row: int, column: int) -> TableGrid:
        block = self.block_at(row, column)
        right = self.block_at(row, column + 1)
        if (
            block is None
            or right is None
            or block is not right
            and (block.row_span != 1 or right.row_span != block.row_span)
        ):
            raise ValueError("Choose two adjacent cells in the same row.")
        if block is right:
            return self
        merged = replace(
            block,
            col_span=block.col_span + right.col_span,
            text=(block.text.rstrip() + " " + right.text.lstrip()).strip(),
        )
        blocks = tuple(
            merged if item is block else item for item in self.blocks if item is not right
        )
        return replace(self, blocks=blocks, reliable=True)

    def merge_down(self, row: int, column: int) -> TableGrid:
        block = self.block_at(row, column)
        below = self.block_at(row + 1, column)
        if block is None or below is None or block is below or block.col_span != below.col_span:
            raise ValueError("Choose two adjacent cells in the same column.")
        merged = replace(
            block,
            row_span=block.row_span + below.row_span,
            text=(block.text.rstrip() + " " + below.text.lstrip()).strip(),
        )
        blocks = tuple(
            merged if item is block else item for item in self.blocks if item is not below
        )
        return replace(self, blocks=blocks, reliable=True)

    def split_cell(self, row: int, column: int) -> TableGrid:
        block = self.block_at(row, column)
        if block is None or (block.row_span == 1 and block.col_span == 1):
            raise ValueError("The selected cell is not merged.")
        blocks = list(self.blocks)
        blocks.remove(block)
        width = block.col_span
        height = block.row_span
        first = True
        for row_offset in range(height):
            for column_offset in range(width):
                blocks.append(
                    replace(
                        block,
                        row=block.row + row_offset,
                        column=block.column + column_offset,
                        row_span=1,
                        col_span=1,
                        text=block.text if first else "",
                    )
                )
                first = False
        return replace(
            self,
            blocks=tuple(sorted(blocks, key=lambda item: (item.row, item.column))),
            reliable=True,
        )

    def toggle_header(self, enabled: bool) -> TableGrid:
        return replace(self, header_rows=1 if enabled else 0, reliable=True)

    def summary(self) -> str:
        warning = (
            "" if self.reliable else " The layout was detected automatically and may need review."
        )
        return f"Table, {self.rows} rows, {self.columns} columns.{warning}"

    def as_json(self) -> dict:
        return {
            "blocks": [block.as_json() for block in self.blocks],
            "rows": self.rows,
            "columns": self.columns,
            "header_rows": self.header_rows,
            "reliable": self.reliable,
        }

    @classmethod
    def from_json(cls, raw: object) -> TableGrid | None:
        if raw is None:
            return None
        if not isinstance(raw, dict) or not isinstance(raw.get("blocks"), list):
            raise ValueError("Invalid saved table")
        rows, columns = raw.get("rows"), raw.get("columns")
        header_rows = raw.get("header_rows", 0)
        reliable = raw.get("reliable", False)
        if (
            type(rows) is not int
            or rows < 1
            or rows > 10_000
            or type(columns) is not int
            or columns < 1
            or columns > 1000
            or type(header_rows) is not int
            or not 0 <= header_rows <= rows
            or type(reliable) is not bool
        ):
            raise ValueError("Invalid saved table dimensions")
        blocks = tuple(TableBlock.from_json(item) for item in raw["blocks"])
        if not blocks or any(
            block.row + block.row_span - 1 > rows or block.column + block.col_span - 1 > columns
            for block in blocks
        ):
            raise ValueError("Saved table cell is outside its grid")
        return cls(blocks, rows, columns, header_rows, reliable)


class TableCursor:
    def __init__(self, table: TableGrid) -> None:
        self.table = table
        self.row = 0
        self.column = 0

    def text(self, cell_only: bool = False) -> str:
        value = self.table.cell(self.row, self.column).strip() or "blank"
        if cell_only or self.row < self.table.header_rows:
            return value
        header = self.table.cell(0, self.column).strip()
        return f"{header}: {value}" if header else value

    def move(self, rows: int, columns: int) -> bool:
        row, column = self.row + rows, self.column + columns
        if not (0 <= row < self.table.rows and 0 <= column < self.table.columns):
            return False
        self.row, self.column = row, column
        return True

    def where(self) -> str:
        return (
            f"Row {self.row + 1} of {self.table.rows}, "
            f"column {self.column + 1} of {self.table.columns}"
        )


def table_blocks(lines: Iterable[BoxedLine]) -> tuple[TableBlock, ...]:
    """Detect a simple grid when 2+ aligned rows and columns are established."""
    items = list(lines)
    boxed: list[tuple[BoxedLine, tuple[int, int, int, int]]] = []
    for line in items:
        bounds = line.bounds
        if line.text.strip() and bounds is not None:
            boxed.append((line, bounds))
    if len(boxed) < 4:
        return ()
    centers = sorted(((left + right) / 2 for _line, (left, _top, right, _bottom) in boxed))
    groups: list[list[float]] = []
    for center in centers:
        if not groups or abs(center - median(groups[-1])) > 25:
            groups.append([center])
        else:
            groups[-1].append(center)
    if len(groups) < 2:
        return ()

    y_values = sorted(top for _line, (_left, top, _right, _bottom) in boxed)
    y_groups: list[list[int]] = []
    for top in y_values:
        if not y_groups or abs(top - median(y_groups[-1])) > 20:
            y_groups.append([top])
        else:
            y_groups[-1].append(top)
    if len(y_groups) < 2:
        return ()

    blocks: list[TableBlock] = []
    for line, bounds in boxed:
        left, top, right, bottom = bounds
        center = (left + right) / 2
        column = min(range(len(groups)), key=lambda index: abs(center - median(groups[index])))
        row = min(range(len(y_groups)), key=lambda index: abs(top - median(y_groups[index])))
        blocks.append(
            TableBlock(row=row + 1, column=column + 1, text=line.text.strip(), bounds=bounds)
        )
    return tuple(sorted(blocks, key=lambda block: (block.row, block.column)))


def table_grid(lines: Iterable[BoxedLine]) -> TableGrid | None:
    blocks = table_blocks(lines)
    if not blocks:
        return None
    rows = max(block.row for block in blocks)
    columns = max(block.column for block in blocks)
    occupied = {(block.row, block.column) for block in blocks}
    cells = sum(
        (row, column) in occupied for row in range(1, rows + 1) for column in range(1, columns + 1)
    )
    density = cells / max(1, rows * columns)
    header_rows = (
        1
        if rows >= 2
        and all(
            any(block.row == 1 and block.column == column for block in blocks)
            for column in range(1, columns + 1)
        )
        else 0
    )
    return TableGrid(
        blocks=blocks,
        rows=rows,
        columns=columns,
        header_rows=header_rows,
        reliable=density >= 0.6,
    )
