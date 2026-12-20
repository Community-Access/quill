"""Office, SQLite and Pandoc readers keep their safety boundaries (#4699 D123).

Every reader here used to run on a generated hostile fixture with no guard:
python-docx, openpyxl and Pandoc expanded a decompression bomb, and the
SQLite reader opened the user's database read-write (creating one where none
existed) and pasted table names into SQL unquoted.
"""

from __future__ import annotations

import io
import sqlite3
import subprocess
import zipfile
from pathlib import Path

import pytest

from quill.core.safe_archive import DecompressionBombError, check_zip_file_safety


def _bomb(path: Path, part: str) -> Path:
    """A tiny ZIP container whose one part claims ~1000:1 expansion."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr(part, b"\0" * (4 * 1024 * 1024))
    path.write_bytes(buf.getvalue())
    return path


def _never(*_a: object, **_k: object) -> object:
    raise AssertionError("the unguarded reader must not run on a bomb")


def test_check_zip_file_safety_refuses_a_bomb_and_ignores_non_zips(tmp_path: Path) -> None:
    with pytest.raises(DecompressionBombError):
        check_zip_file_safety(_bomb(tmp_path / "a.docx", "word/document.xml"))
    legacy = tmp_path / "old.doc"
    legacy.write_bytes(b"\xd0\xcf\x11\xe0 not a zip")
    check_zip_file_safety(legacy)
    check_zip_file_safety(tmp_path / "missing.docx")


def test_python_docx_entry_points_never_expand_a_bomb(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    docx = pytest.importorskip("docx")
    bomb = _bomb(tmp_path / "bomb.docx", "word/document.xml")
    monkeypatch.setattr(docx, "Document", _never)

    from quill.io.docx_properties import existing_properties
    from quill.io.docx_reader import read_docx_rich, scan_docx_features
    from quill.io.docx_text import read_docx_text, read_docx_xml_text

    assert read_docx_text(bomb) is None
    with pytest.raises(DecompressionBombError):
        read_docx_xml_text(bomb)  # the fallback every caller reaches next
    with pytest.raises(DecompressionBombError):
        read_docx_rich(bomb)
    assert scan_docx_features(bomb) == []
    assert existing_properties(bomb) is None


def test_openpyxl_never_expands_a_bomb(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    bomb = _bomb(tmp_path / "bomb.xlsx", "xl/workbook.xml")
    monkeypatch.setattr(openpyxl, "load_workbook", _never)

    from quill.io.office_sheets import read_xlsx_text

    with pytest.raises(DecompressionBombError):
        read_xlsx_text(bomb)


@pytest.mark.parametrize("convert", ["document", "file"])
def test_pandoc_is_never_handed_a_bomb(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, convert: str
) -> None:
    from quill.core.external_tools import ExternalToolStatus
    from quill.io import pandoc

    bomb = _bomb(tmp_path / "bomb.odt", "content.xml")
    status = ExternalToolStatus(
        definition=None,  # type: ignore[arg-type]
        installed=True,
        path="pandoc.exe",
        source="test",
        version="3.1",
    )
    monkeypatch.setattr(pandoc, "run_subprocess_safely", _never)
    with pytest.raises(pandoc.PandocConversionError, match="Refused to open archive"):
        if convert == "document":
            pandoc.convert_document_with_pandoc(bomb, "markdown", status, from_format="odt")
        else:
            pandoc.convert_file_with_pandoc(
                bomb,
                tmp_path / "out.md",
                from_format="odt",
                to_format="markdown",
                tool_status=status,
            )
    assert not (tmp_path / "out.md").exists()


def test_pandoc_still_reads_an_ordinary_zip_input(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.external_tools import ExternalToolStatus
    from quill.io import pandoc

    small = tmp_path / "small.docx"
    with zipfile.ZipFile(small, "w") as zf:
        zf.writestr("word/document.xml", "<w:document/>")
    status = ExternalToolStatus(
        definition=None,  # type: ignore[arg-type]
        installed=True,
        path="pandoc.exe",
        source="test",
        version="3.1",
    )

    def _ran(args, **_kw):
        return subprocess.CompletedProcess(args, 0, stdout="text", stderr="")

    monkeypatch.setattr(pandoc, "run_subprocess_safely", _ran)
    result = pandoc.convert_document_with_pandoc(small, "markdown", status, from_format="docx")
    assert result.text == "text"


# -- SQLite ------------------------------------------------------------------


def _make_db(path: Path, tables: list[str]) -> None:
    connection = sqlite3.connect(path)
    try:
        for table in tables:
            quoted = '"' + table.replace('"', '""') + '"'
            connection.execute(f"CREATE TABLE {quoted} (x)")
            connection.execute(f"INSERT INTO {quoted} VALUES (1)")
        connection.commit()
    finally:
        connection.close()


def test_sqlite_read_never_creates_a_database(tmp_path: Path) -> None:
    from quill.io.structured import _format_sqlite

    missing = tmp_path / "typo.db"
    with pytest.raises((FileNotFoundError, sqlite3.Error)):
        _format_sqlite(missing)
    assert not missing.exists()


def test_sqlite_read_leaves_the_file_and_folder_untouched(tmp_path: Path) -> None:
    from quill.io.structured import read_structured_document

    db = tmp_path / "shop.db"
    _make_db(db, ["orders"])
    before = (db.read_bytes(), db.stat().st_mtime_ns)
    names_before = sorted(p.name for p in tmp_path.iterdir())
    document = read_structured_document(db)
    assert "- orders: 1 row(s)" in document.text
    assert (db.read_bytes(), db.stat().st_mtime_ns) == before
    assert sorted(p.name for p in tmp_path.iterdir()) == names_before


def test_sqlite_hostile_table_names_are_quoted_not_executed(tmp_path: Path) -> None:
    from quill.io.structured import _format_sqlite

    db = tmp_path / "odd.db"
    hostile = 'x" UNION SELECT 999 --'
    _make_db(db, [hostile, 'say "hi"'])
    text = _format_sqlite(db)
    assert f"- {hostile}: 1 row(s)" in text
    assert '- say "hi": 1 row(s)' in text
