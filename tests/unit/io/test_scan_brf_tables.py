"""BRF export keeps a reviewed table, in linear form (#5103).

Markdown, HTML, DOCX and EPUB kept the table a person reviewed with Read > Review
table; BRF dropped it. A grid of cells cannot sit side by side in a 40-cell braille
line, so BRF gives it as a linear (listed) table: each row on its own line, every
cell named by its column heading. Liblouis is replaced by an identity translator,
so the test reads the print words the braille is made from.
"""

from __future__ import annotations

import pytest

from quill.core import braille_worker_client
from quill.io.scanning.table_layout import TableBlock, TableGrid
from quill.io.scanning.text_export import linear_table_lines, write_document_export

BOX = (0, 0, 10, 10)


def bill_grid(*, header_rows=1) -> TableGrid:
    return TableGrid(
        blocks=(
            TableBlock(1, 1, "Item", BOX),
            TableBlock(1, 2, "Amount", BOX),
            TableBlock(2, 1, "Electricity", BOX),
            TableBlock(2, 2, "$84.12", BOX),
            TableBlock(3, 1, "Late fee waived this month", BOX, col_span=2),
            TableBlock(4, 1, "Gas", BOX),
            TableBlock(4, 2, "", BOX),
        ),
        rows=4,
        columns=2,
        header_rows=header_rows,
        reliable=True,
    )


@pytest.fixture
def identity_braille(monkeypatch):
    monkeypatch.setattr(braille_worker_client, "forward_translate", lambda text, _table: text)


def test_a_reviewed_table_becomes_rows_named_by_their_headings():
    assert linear_table_lines(bill_grid()) == [
        "Table, 3 rows by 2 columns.",
        "Row 1. Item: Electricity; Amount: $84.12.",
        "Row 2. Item: Late fee waived this month.",
        "Row 3. Item: Gas; Amount: blank.",
        "End of table.",
    ]


def test_without_a_confirmed_header_columns_are_numbered():
    lines = linear_table_lines(bill_grid(header_rows=0))
    assert lines[0] == "Table, 4 rows by 2 columns."
    assert lines[1] == "Row 1. Column 1: Item; Column 2: Amount."


def test_brf_export_keeps_the_reviewed_table_before_the_page_text(tmp_path, identity_braille):
    target = tmp_path / "bill.brf"
    write_document_export(
        target,
        ("Thank you for your payment.", "Second page"),
        (1, 2),
        tables=(bill_grid().as_json(), None),
        brf_cells=40,
        brf_lines=25,
    )
    lines = target.read_bytes().decode("ascii").split("\r\n")
    first = lines[: lines.index("\f")]
    assert first == [
        "Page 1",
        "Table, 3 rows by 2 columns.",
        "Row 1. Item: Electricity; Amount:",
        "  $84.12.",
        "Row 2. Item: Late fee waived this month.",
        "Row 3. Item: Gas; Amount: blank.",
        "End of table.",
        "Thank you for your payment.",
    ]
    assert all(len(line) <= 40 for line in lines)
    # The page without a reviewed table is text only, as before.
    second = lines[lines.index("\f") + 1 :]
    assert second[:2] == ["Page 2", "Second page"]
    assert "Table" not in " ".join(second)


def test_brf_export_without_tables_is_unchanged(tmp_path, identity_braille):
    target = tmp_path / "plain.brf"
    write_document_export(target, ("Hello",), (1,))
    assert target.read_bytes() == b"Page 1\r\nHello\r\n\f"
