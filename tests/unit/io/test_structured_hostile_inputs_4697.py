"""Structured File > Open on hostile files (#4697 rows 75 and 76)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from quill.io.open_read import DocumentUnavailableError
from quill.io.structured import read_structured_document

# --- row 75: SQLite ----------------------------------------------------------


def test_a_file_that_is_not_a_database_is_a_coded_error(tmp_path: Path) -> None:
    path = tmp_path / "thumbs.db"
    path.write_bytes(b"definitely not sqlite " * 200)
    with pytest.raises(DocumentUnavailableError) as caught:
        read_structured_document(path)
    assert caught.value.code == "QUILL-IO-OPEN-UNAVAILABLE"
    assert "thumbs.db" in str(caught.value.args[0])


def test_a_missing_database_is_not_created(tmp_path: Path) -> None:
    path = tmp_path / "missing.sqlite"
    with pytest.raises((FileNotFoundError, DocumentUnavailableError)):
        read_structured_document(path)
    assert not path.exists()


def test_a_database_is_opened_read_only(tmp_path: Path) -> None:
    path = tmp_path / "data.db"
    with sqlite3.connect(path) as connection:
        connection.execute('CREATE TABLE "odd ""name""" (x)')
        connection.execute('INSERT INTO "odd ""name""" VALUES (1)')
    connection.close()
    before = path.read_bytes()
    document = read_structured_document(path)
    assert 'odd "name": 1 row(s)' in document.text
    assert path.read_bytes() == before
    # The handle is closed: on Windows an open one keeps the file locked.
    path.unlink()


def test_an_empty_database_still_reads(tmp_path: Path) -> None:
    path = tmp_path / "empty.db"
    sqlite3.connect(path).close()
    assert "(no user tables)" in read_structured_document(path).text


# --- row 76: unsupported JSON shapes ---------------------------------------------


def test_a_notebook_holding_a_list_opens_as_text_with_the_reason(tmp_path: Path) -> None:
    path = tmp_path / "list.ipynb"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    document = read_structured_document(path)
    assert document.text == "[1, 2, 3]"
    assert "not a list" in str(document.source_metadata["structured_parse_error"])


def test_json_nested_too_deep_opens_as_text_with_the_reason(tmp_path: Path) -> None:
    body = "[" * 100_000 + "]" * 100_000
    path = tmp_path / "deep.json"
    path.write_text(body, encoding="utf-8")
    document = read_structured_document(path)
    assert document.text == body
    assert "RecursionError" in str(document.source_metadata["structured_parse_error"])


def test_toml_nested_too_deep_opens_as_text(tmp_path: Path) -> None:
    body = "a = " + "[" * 100_000 + "]" * 100_000
    path = tmp_path / "deep.toml"
    path.write_text(body, encoding="utf-8")
    document = read_structured_document(path)
    assert document.text == body
    assert document.source_metadata["quality_score"] == 0
