from types import SimpleNamespace

from quill.io.scanning.table_layout import TableCursor, TableGrid, table_blocks, table_grid


def test_conservative_table_blocks_return_row_and_column_context():
    lines = []
    for row in range(3):
        for column in range(3):
            lines.append(
                SimpleNamespace(
                    text=f"R{row + 1}C{column + 1}",
                    bounds=(column * 100, row * 40, column * 100 + 50, row * 40 + 20),
                )
            )

    blocks = table_blocks(lines)
    assert len(blocks) == 9
    assert blocks[0].row == 1 and blocks[0].column == 1
    assert blocks[-1].row == 3 and blocks[-1].column == 3


def test_table_grid_cursor_uses_headers_and_boundaries():
    lines = [
        SimpleNamespace(
            text=f"C{row}{column}",
            bounds=(column * 100, row * 40, column * 100 + 50, row * 40 + 20),
        )
        for row in range(3)
        for column in range(3)
    ]
    grid = table_grid(lines)
    assert grid is not None
    cursor = TableCursor(grid)
    assert cursor.where() == "Row 1 of 3, column 1 of 3"
    assert cursor.move(1, 1)
    assert "C11" in cursor.text()
    assert not cursor.move(100, 100)


def test_table_review_can_edit_merge_and_split_cells():
    lines = [
        SimpleNamespace(
            text=f"{row}-{column}",
            bounds=(column * 100, row * 40, column * 100 + 50, row * 40 + 20),
        )
        for row in range(2)
        for column in range(2)
    ]
    grid = table_grid(lines)
    assert grid is not None
    edited = grid.with_cell(0, 0, "Changed")
    assert edited.cell(0, 0) == "Changed"
    merged = edited.merge_right(0, 0)
    assert merged.cell(0, 1) == "Changed 0-1"
    down = edited.merge_down(0, 0)
    assert down.cell(1, 0) == "Changed 1-0"
    split = merged.split_cell(0, 1)
    assert split.cell(0, 1) == ""
    assert TableGrid.from_json(split.as_json()) == split
