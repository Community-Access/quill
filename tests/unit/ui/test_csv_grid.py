"""L-23: regression tests for CsvGridSurface cell-position encoding."""

from __future__ import annotations

from quill.ui.csv_grid import (
    _CELL_POSITION_STRIDE,
    detect_csv_delimiter,
    parse_csv_rows,
    serialize_csv_rows,
)


def test_cell_position_stride_large_enough_for_excel_max() -> None:
    assert _CELL_POSITION_STRIDE >= 16384


def test_cell_position_no_collision_at_stride_boundary() -> None:
    # With the old stride=1000: row=1,col=0 -> 1000 == row=0,col=1000 (collision).
    # With stride=16384: row=1,col=0 -> 16384; row=0,col=16383 -> 16383 (no collision).
    row_1_col_0 = 1 * _CELL_POSITION_STRIDE + 0
    row_0_col_max = 0 * _CELL_POSITION_STRIDE + (_CELL_POSITION_STRIDE - 1)
    assert row_1_col_0 != row_0_col_max


def test_cell_position_ordering_increases_with_row_then_col() -> None:
    def pos(row: int, col: int) -> int:
        return max(0, row) * _CELL_POSITION_STRIDE + max(0, col)

    assert pos(0, 0) < pos(0, 1) < pos(1, 0) < pos(1, 1)


def test_detect_csv_delimiter_comma() -> None:
    assert detect_csv_delimiter("a,b,c\n1,2,3") == ","


def test_detect_csv_delimiter_tab() -> None:
    assert detect_csv_delimiter("a\tb\tc\n1\t2\t3") == "\t"


def test_parse_csv_rows_pads_ragged() -> None:
    rows = parse_csv_rows("a,b\nc", ",")
    assert rows == [["a", "b"], ["c", ""]]


def test_serialize_roundtrip() -> None:
    rows = [["x", "y"], ["1", "2"]]
    text = serialize_csv_rows(rows, ",")
    assert parse_csv_rows(text, ",") == rows


# -- #3680: one cell edit rewrites one record, not the document ------------- #


def test_editing_one_cell_leaves_every_other_line_byte_for_byte() -> None:
    from quill.ui.csv_grid import replace_csv_cell

    text = 'name,age,city\r\n"Ann",30\r\n\r\nBob,41,"Rome, IT",extra\r\nCy,7,Oslo'
    edited = replace_csv_cell(text, ",", 1, 1, "31")
    assert edited == 'name,age,city\r\nAnn,31\r\n\r\nBob,41,"Rome, IT",extra\r\nCy,7,Oslo'


def test_editing_past_a_short_rows_end_pads_only_that_row() -> None:
    from quill.ui.csv_grid import replace_csv_cell

    text = "a,b,c\nx\n"
    assert replace_csv_cell(text, ",", 1, 2, "z") == "a,b,c\nx,,z\n"


def test_editing_a_blank_line_and_the_last_line_without_a_newline() -> None:
    from quill.ui.csv_grid import replace_csv_cell

    text = "a;b\n\nc;d"
    assert replace_csv_cell(text, ";", 1, 0, "new") == "a;b\nnew\nc;d"
    assert replace_csv_cell(text, ";", 2, 1, "e f") == "a;b\n\nc;e f"


def test_a_quoted_field_spanning_lines_is_one_record() -> None:
    from quill.ui.csv_grid import replace_csv_cell

    text = 'id,note\n1,"two\nlines"\n2,plain\n'
    assert replace_csv_cell(text, ",", 2, 1, "changed") == 'id,note\n1,"two\nlines"\n2,changed\n'
    assert replace_csv_cell(text, ",", 1, 0, "9") == 'id,note\n9,"two\nlines"\n2,plain\n'


def test_column_labels_go_on_past_z_like_a_spreadsheet() -> None:
    from quill.ui.csv_grid import column_label

    assert [column_label(i) for i in (0, 25, 26, 27, 51, 52, 701, 702)] == [
        "A",
        "Z",
        "AA",
        "AB",
        "AZ",
        "BA",
        "ZZ",
        "AAA",
    ]


def test_a_grid_edit_changes_only_its_record_in_the_text(wx_session_app) -> None:
    import wx

    from quill.core.document import Document
    from quill.ui.csv_grid import CsvGridSurface

    frame = wx.Frame(None)
    try:
        changes: list[int] = []
        text = "name,age\nAnn\n\nBob,41\n"
        surface = CsvGridSurface(wx, frame, Document(text=text), lambda: changes.append(1))
        assert surface.grid.GetNumberCols() == 2
        assert surface.grid.GetColLabelValue(1) == "B"
        surface.grid.SetCellValue(3, 1, "42")
        surface._on_grid_changed(3, 1)
        assert surface.text_ctrl.GetValue() == "name,age\nAnn\n\nBob,42\n"
        assert changes == [1]
    finally:
        frame.Destroy()


def test_typing_in_the_text_tab_does_not_rebuild_the_hidden_grid(
    wx_session_app, monkeypatch
) -> None:
    """#3681: every keystroke in the Text tab re-parsed the whole file and
    rewrote every grid cell. The grid now catches up once, when it is shown."""
    import wx

    import quill.ui.csv_grid as csv_grid
    from quill.core.document import Document

    parses: list[int] = []
    real_parse = csv_grid.parse_csv_rows

    def counting_parse(text: str, delimiter: str) -> list[list[str]]:
        parses.append(1)
        return real_parse(text, delimiter)

    monkeypatch.setattr(csv_grid, "parse_csv_rows", counting_parse)
    frame = wx.Frame(None)
    try:
        changes: list[int] = []
        rows = "".join(f"r{n},{n}\n" for n in range(200))
        surface = csv_grid.CsvGridSurface(
            wx, frame, Document(text="name,n\n" + rows), lambda: changes.append(1)
        )
        surface.grid.SetGridCursor(5, 1)
        surface.show_text_mode()
        parses.clear()
        for letter in "abcde":  # five typed characters
            surface.text_ctrl.ChangeValue(surface.text_ctrl.GetValue() + letter)
            surface._on_text_changed()
        assert parses == [], "the hidden grid was re-parsed while typing"
        assert changes == [1] * 5, "the document is still told about every edit"

        surface.show_grid_mode()
        assert parses == [1], "showing the grid catches it up exactly once"
        last = surface.grid.GetNumberRows() - 1
        assert surface.grid.GetCellValue(last, 0) == "abcde"
        assert (surface.grid.GetGridCursorRow(), surface.grid.GetGridCursorCol()) == (5, 1)
        surface.show_grid_mode()
        assert parses == [1], "an up-to-date grid is not rebuilt again"

        # The same through the notebook tab (Ctrl+Tab, a click).
        surface.show_text_mode()
        surface.text_ctrl.ChangeValue("a,b\nc,d\n")
        surface._on_text_changed()
        surface._notebook.ChangeSelection(0)
        surface._on_page_changed(None)
        assert surface.grid.GetCellValue(1, 1) == "d"
    finally:
        frame.Destroy()
