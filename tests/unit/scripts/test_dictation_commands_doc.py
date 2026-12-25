"""The published dictation command reference matches the table dictation reads."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]


def _script():
    spec = importlib.util.spec_from_file_location(
        "build_dictation_commands", _REPO / "scripts" / "build_dictation_commands.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_both_published_copies_are_current() -> None:
    stale = _script().stale()
    assert stale == [], "run: python scripts/build_dictation_commands.py"


# --------------------------------------------------------------------------- #
# #4689 row 44: a vertical bar in a table cell
# --------------------------------------------------------------------------- #


def _table_rows(markdown: str) -> list[str]:
    return [line for line in markdown.splitlines() if line.startswith("|")]


def _cells(row: str) -> list[str]:
    """The cells of one pipe-table row, as a Markdown renderer splits them."""
    import re

    return [cell.strip() for cell in re.split(r"(?<!\\)\|", row.strip())[1:-1]]


def _tables(markdown: str) -> list[list[str]]:
    """Each table as its rows: consecutive lines that start with a bar."""
    tables: list[list[str]] = []
    current: list[str] = []
    for line in [*markdown.splitlines(), ""]:
        if line.startswith("|"):
            current.append(line)
        elif current:
            tables.append(current)
            current = []
    return tables


def test_every_row_has_as_many_cells_as_its_tables_heading() -> None:
    """The "vertical bar" and "pipe symbol" rows wrote a bare bar in a code
    span, which a renderer reads as a third cell -- and then shows an empty
    Writes column for the one mark the row is about."""
    from quill.core.windows_dictation.reference import commands_reference

    for language in ("en", "es"):
        for external in (False, True):
            markdown = commands_reference(markdown=True, language=language, external=external)
            tables = _tables(markdown)
            assert tables
            for table in tables:
                width = len(_cells(table[0]))
                wrong = [row for row in table if len(_cells(row)) != width]
                assert wrong == [], (language, external)


def test_the_vertical_bar_row_shows_a_bar() -> None:
    import html

    from quill.core.windows_dictation.reference import commands_reference

    markdown = commands_reference(markdown=True)
    row = next(r for r in _table_rows(markdown) if r.startswith("| vertical bar |"))
    said, writes = _cells(row)

    assert said == "vertical bar"
    assert html.unescape(writes) == "|"


def test_a_persons_own_phrase_with_a_bar_keeps_its_row() -> None:
    from quill.core.windows_dictation.reference import commands_reference, table_cell

    markdown = commands_reference(markdown=True, own_phrases=[("either | or", "a|b")])
    rows = [row for row in _table_rows(markdown) if "either" in row]

    assert rows and all(len(_cells(row)) == 2 for row in rows)
    assert table_cell("a|b\nc") == "a&#124;b c"
    assert table_cell("plain") == "plain"


def test_the_plain_text_list_still_writes_the_bar_itself() -> None:
    from quill.core.windows_dictation.reference import commands_reference

    plain = commands_reference(markdown=False)

    assert "vertical bar: |" in plain
    assert "&#124;" not in plain
