"""Word readers keep content controls and tracked insertions (#4708 Row 27, #2855).

Each fixture is a disposable .docx made with python-docx in ``tmp_path``, with
the WordprocessingML for a block content control, an inline content control,
a tracked insertion and a tracked deletion spliced into its body.
"""

from __future__ import annotations

from pathlib import Path

import pytest

docx = pytest.importorskip("docx")

from docx.oxml import parse_xml  # noqa: E402

from quill.io.docx_reader import read_docx_rich, scan_docx_features  # noqa: E402
from quill.io.docx_text import read_docx_text  # noqa: E402
from quill.io.office_text import read_office_text  # noqa: E402

_W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'

_BLOCK_SDT = (
    f"<w:sdt {_W}><w:sdtPr><w:alias w:val='Cover'/></w:sdtPr><w:sdtContent>"
    "<w:p><w:r><w:t>INSIDE CONTROL</w:t></w:r></w:p>"
    "</w:sdtContent></w:sdt>"
)
_TRACKED = (
    f"<w:p {_W}><w:r><w:t xml:space='preserve'>before </w:t></w:r>"
    "<w:ins w:id='1' w:author='A' w:date='2026-01-01T00:00:00Z'>"
    "<w:r><w:t xml:space='preserve'>INSERTED TEXT </w:t></w:r></w:ins>"
    "<w:del w:id='2' w:author='A' w:date='2026-01-01T00:00:00Z'>"
    "<w:r><w:delText>GONE TEXT </w:delText></w:r></w:del>"
    "<w:sdt><w:sdtPr/><w:sdtContent><w:r><w:t>INLINE SDT</w:t></w:r></w:sdtContent></w:sdt>"
    "<w:r><w:t xml:space='preserve'> after</w:t></w:r></w:p>"
)


def _make(tmp_path: Path) -> Path:
    document = docx.Document()
    document.add_paragraph("plain one")
    body = document.element.body
    sentinel = body[-1]  # the section properties stay last
    sentinel.addprevious(parse_xml(_BLOCK_SDT))
    sentinel.addprevious(parse_xml(_TRACKED))
    table = document.add_table(rows=1, cols=1)
    cell_p = table.rows[0].cells[0].paragraphs[0]._p
    cell_p.append(
        parse_xml(
            f"<w:ins {_W} w:id='3' w:author='A' w:date='2026-01-01T00:00:00Z'>"
            "<w:r><w:t>CELL INSERT</w:t></w:r></w:ins>"
        )
    )
    path = tmp_path / "controls.docx"
    document.save(str(path))
    return path


def test_text_reader_keeps_block_and_inline_controls_and_insertions(tmp_path: Path) -> None:
    text = read_docx_text(_make(tmp_path)) or ""
    assert "plain one" in text
    assert "INSIDE CONTROL" in text
    assert "before INSERTED TEXT INLINE SDT after" in text
    assert "GONE TEXT" not in text
    assert "CELL INSERT" in text


def test_file_open_text_matches_the_xml_reader(tmp_path: Path) -> None:
    # File > Open / Import read through read_office_text, python-docx first.
    found = read_office_text(_make(tmp_path)).text
    for words in ("INSIDE CONTROL", "INSERTED TEXT", "INLINE SDT", "CELL INSERT"):
        assert words in found
    assert "GONE TEXT" not in found


def test_rich_reader_keeps_them_too(tmp_path: Path) -> None:
    rich = read_docx_rich(_make(tmp_path))
    texts = ["".join(span.text for span in para.spans) for para in rich.paragraphs]
    assert "INSIDE CONTROL" in texts
    assert "before INSERTED TEXT INLINE SDT after" in texts
    assert any("CELL INSERT" in line for line in texts)
    assert not any("GONE TEXT" in line for line in texts)


def test_rich_scan_names_content_controls(tmp_path: Path) -> None:
    findings = scan_docx_features(_make(tmp_path))
    assert "content controls" in findings
    assert "tracked changes" in findings


def test_plain_document_is_unchanged(tmp_path: Path) -> None:
    document = docx.Document()
    document.add_paragraph("Just words.")
    path = tmp_path / "plain.docx"
    document.save(str(path))
    assert read_docx_text(path) == "Just words.\n"
    assert "content controls" not in scan_docx_features(path)
