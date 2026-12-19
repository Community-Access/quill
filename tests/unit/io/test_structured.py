import sqlite3
import zipfile
from pathlib import Path

from quill.io.pdf import PdfExtractionResult
from quill.io.structured import read_structured_document


def test_read_structured_json_keeps_the_original_text(tmp_path: Path) -> None:
    # #2762: opening a .json validates it and shows it exactly as written. It used
    # to re-serialize with sort_keys=True, so the next Save reordered every key
    # (package.json) and rewrote the file's whitespace without saying so.
    target = tmp_path / "sample.json"
    target.write_text('{"z":1,"a":2}', encoding="utf-8")
    document = read_structured_document(target)
    assert document.path == target
    assert document.text == '{"z":1,"a":2}'
    assert document.source_metadata["source_kind"] == "json"
    assert "structured_parse_error" not in document.source_metadata


def test_read_structured_malformed_json_falls_back_to_raw_text(tmp_path: Path) -> None:
    # #1228: opening a malformed .json must not raise JSONDecodeError out of the open
    # flow. Fall back to the file's raw text so the user can read/repair it, and record
    # the parse error in metadata instead of crashing.
    target = tmp_path / "broken.json"
    raw = '{\n  "a": 1\n  "b": 2\n}\n'  # missing comma between members
    target.write_text(raw, encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == raw
    assert document.source_metadata["source_kind"] == "text"
    assert document.source_metadata["quality_score"] == 0
    assert "JSONDecodeError" in str(document.source_metadata["structured_parse_error"])


def test_read_structured_malformed_xml_falls_back_to_raw_text(tmp_path: Path) -> None:
    # #1228 (same class): a malformed .xml opens as raw text rather than crashing.
    target = tmp_path / "broken.xml"
    raw = "<root><a>1</root>"  # unclosed <a>
    target.write_text(raw, encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == raw
    assert document.source_metadata["source_kind"] == "text"
    assert "structured_parse_error" in document.source_metadata


def test_read_structured_json_with_utf8_bom_parses(tmp_path: Path) -> None:
    # #1278: a UTF-8 BOM must not defeat the JSON parser (it crashed the open flow
    # before #1228 and degraded to raw text after). The BOM is stripped from the
    # editable text and remembered as utf-8-sig so a save re-adds it.
    target = tmp_path / "bom.json"
    target.write_bytes(b"\xef\xbb\xbf" + b'{"b":2,"a":1}')
    document = read_structured_document(target)
    assert document.text == '{"b":2,"a":1}'
    assert document.encoding == "utf-8-sig"
    assert document.source_metadata["source_kind"] == "json"
    assert "structured_parse_error" not in document.source_metadata


def test_read_structured_xml_with_utf8_bom_parses(tmp_path: Path) -> None:
    # #1278 (same class): BOM-prefixed .xml parses instead of falling back to raw.
    target = tmp_path / "bom.xml"
    target.write_bytes(b"\xef\xbb\xbf" + b"<root><a>1</a></root>")
    document = read_structured_document(target)
    assert document.text == "<root><a>1</a></root>"
    assert document.encoding == "utf-8-sig"
    assert document.source_metadata["source_kind"] == "xml"


def test_read_structured_json_preserves_crlf_line_ending(tmp_path: Path) -> None:
    # The BOM-aware read also carries the file's original line ending through, so
    # saving a CRLF .json does not silently rewrite every line.
    target = tmp_path / "crlf.json"
    target.write_bytes(b'{\r\n  "a": 1\r\n}\r\n')
    document = read_structured_document(target)
    assert document.line_ending == "\r\n"


def test_read_structured_toml_validates_document(tmp_path: Path) -> None:
    target = tmp_path / "sample.toml"
    target.write_text('name = "quill"\n', encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == 'name = "quill"\n'


def test_read_structured_xml_keeps_the_original_text(tmp_path: Path) -> None:
    # #2762: ElementTree re-serialization dropped the declaration, comments and
    # processing instructions and renamed a default namespace to ns0, so the next
    # Save destroyed them. A well-formed .xml now opens exactly as written.
    target = tmp_path / "sample.xml"
    raw = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<?xml-stylesheet type="text/xsl" href="s.xsl"?>\n'
        '<!-- hi --><root xmlns="urn:a" xmlns:x="urn:x"><b x:k="v">1</b></root>\n'
    )
    target.write_text(raw, encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == raw
    assert document.source_metadata["source_kind"] == "xml"
    assert "structured_parse_error" not in document.source_metadata


def test_read_structured_xml_still_refuses_unsafe_xml(tmp_path: Path) -> None:
    # Showing the text verbatim must not skip the safe parse: an entity bomb is
    # still reported as a parse failure, never expanded.
    target = tmp_path / "bomb.xml"
    raw = '<!DOCTYPE r [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;">]><r>&b;</r>'
    target.write_text(raw, encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == raw
    assert document.source_metadata["source_kind"] == "text"
    assert "structured_parse_error" in document.source_metadata


def test_json_and_xml_survive_open_then_save_byte_for_byte(tmp_path: Path) -> None:
    # #2762, the end-to-end promise: open, change nothing, Save, and the bytes on
    # disk are the bytes that were there (BOM, CRLF, key order, comments, prefixes).
    from quill.io.export import write_document_as

    files = {
        "package.json": (
            b'\xef\xbb\xbf{\r\n  "name": "x",\r\n  "dependencies": {"z": "1", "a": "2"}\r\n}\r\n'
        ),
        "doc.xml": (
            b'<?xml version="1.0"?>\n<!-- keep me -->\n'
            b'<p:root xmlns:p="urn:p"><?pi data?><p:b>1</p:b></p:root>\n'
        ),
    }
    for name, payload in files.items():
        target = tmp_path / name
        target.write_bytes(payload)
        document = read_structured_document(target)
        write_document_as(document, target)
        assert target.read_bytes() == payload, name


def test_read_structured_csv_roundtrip(tmp_path: Path) -> None:
    target = tmp_path / "sample.csv"
    target.write_text("a,b\n1,2\n", encoding="utf-8")
    document = read_structured_document(target)
    assert document.text == "a,b\n1,2\n"


def test_read_structured_notebook_renders_cells(tmp_path: Path) -> None:
    target = tmp_path / "sample.ipynb"
    notebook = (
        '{"cells":['
        '{"cell_type":"markdown","source":["# Title\\n"]},'
        '{"cell_type":"code","source":"print(1)"}'
        "]} "
    ).strip()
    target.write_text(
        notebook,
        encoding="utf-8",
    )
    document = read_structured_document(target)
    assert "## Cell 1 (markdown)" in document.text
    assert "## Cell 2 (code)" in document.text


def test_read_structured_sqlite_renders_table_summary(tmp_path: Path) -> None:
    target = tmp_path / "sample.sqlite"
    with sqlite3.connect(target) as connection:
        cursor = connection.cursor()
        cursor.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT)")
        cursor.execute("INSERT INTO notes (body) VALUES ('hello')")
        connection.commit()
    document = read_structured_document(target)
    assert "# SQLite Database: sample.sqlite" in document.text
    assert "- notes: 1 row(s)" in document.text


def test_read_structured_docx_extracts_text(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "sample.docx"
    target.write_bytes(b"PK\x03\x04")
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: "# DOCX Extract\n\nHello\nWorld\n",
    )
    document = read_structured_document(target)
    assert "# DOCX Extract" in document.text
    assert "Hello" in document.text
    assert "World" in document.text


def test_read_structured_docx_pandoc_engine(monkeypatch, tmp_path: Path) -> None:
    # docx_engine="pandoc" converts through Pandoc and records that engine in
    # the metadata; MarkItDown must not be consulted.
    target = tmp_path / "sample.docx"
    target.write_bytes(b"PK\x03\x04")

    class _Result:
        text = "# Pandoc Extract\n\nRicher structure\n"

    monkeypatch.setattr(
        "quill.io.pandoc.convert_document_with_pandoc",
        lambda _path, _kind, **_kw: _Result(),
    )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(AssertionError("markitdown must not run")),
    )
    document = read_structured_document(target, docx_engine="pandoc")
    assert document.source_metadata["engine"] == "pandoc"
    assert "Richer structure" in document.text


def test_read_structured_docx_pandoc_engine_falls_back(monkeypatch, tmp_path: Path) -> None:
    # When Pandoc is missing or fails, the pandoc preference degrades to the
    # default MarkItDown chain instead of failing the open.
    target = tmp_path / "sample.docx"
    target.write_bytes(b"PK\x03\x04")
    monkeypatch.setattr(
        "quill.io.pandoc.convert_document_with_pandoc",
        lambda _path, _kind, **_kw: (_ for _ in ()).throw(RuntimeError("no pandoc")),
    )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: "# DOCX Extract\n\nHello\n",
    )
    document = read_structured_document(target, docx_engine="pandoc")
    assert document.source_metadata["engine"] == "markitdown"


def test_read_structured_docx_fallback_uses_python_docx(monkeypatch, tmp_path: Path) -> None:
    # #1279: without MarkItDown the Word read goes through python-docx (a base
    # dependency), so headings, lists, and tables survive instead of being flattened
    # to one line per paragraph. No pack hint either -- this path is good.
    target = tmp_path / "styled.docx"
    target.write_bytes(b"PK\x03\x04")
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ImportError("markitdown not available")),
    )
    monkeypatch.setattr(
        "quill.io.docx_text.read_docx_text",
        lambda _path: "# Title\n\n- A bullet\n\n| H1 | H2 |\n| --- | --- |\n| A | B |\n",
    )
    monkeypatch.setattr("quill.io.structured._guard_office_zip", lambda _path: None)
    monkeypatch.setattr("quill.io.structured.extraction_pack_missing", lambda: True)

    document = read_structured_document(target)

    assert document.source_metadata["engine"] == "python-docx"
    assert "# Title" in document.text
    assert "| H1 | H2 |" in document.text
    assert "extraction_pack_missing" not in document.source_metadata


def test_read_structured_docx_fallback_has_no_banner(monkeypatch, tmp_path: Path) -> None:
    # #1279: without the optional MarkItDown component the reader falls back to the
    # raw OOXML paragraph extract. That extract must contain the document's own text
    # only -- the old "# DOCX Extract" banner read as stray text at the top of every
    # Word file the user opened.
    target = tmp_path / "sample.docx"
    namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{namespace}"><w:body>'
            "<w:p><w:r><w:t>Hello Word</w:t></w:r></w:p>"
            "<w:p><w:r><w:t>Second line</w:t></w:r></w:p>"
            "</w:body></w:document>",
        )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ImportError("markitdown not available")),
    )

    document = read_structured_document(target)

    # Two paragraphs, separated as paragraphs (#1488), by QUILL's own Word reader.
    assert document.text == "Hello Word\n\nSecond line\n"
    assert document.source_metadata["source_kind"] == "docx"


def test_read_structured_docx_fallback_no_longer_nags_about_the_extraction_pack(
    monkeypatch, tmp_path: Path
) -> None:
    # 2026-10-16: QUILL's own Word reader keeps headings, lists and tables, so
    # a good read no longer points at a 150 MB download -- which in a shipped
    # build could not have helped anyway (the frozen MarkItDown shadows it).
    target = tmp_path / "sample.docx"
    namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{namespace}"><w:body>'
            "<w:p><w:r><w:t>Hello Word</w:t></w:r></w:p>"
            "</w:body></w:document>",
        )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ImportError("markitdown not available")),
    )
    monkeypatch.setattr("quill.io.structured.extraction_pack_missing", lambda: True)

    document = read_structured_document(target)

    assert "extraction_pack_missing" not in document.source_metadata
    assert document.source_metadata["engine"] in {"python-docx", "word-xml"}


def test_read_structured_docx_fallback_omits_flag_when_pack_is_installed(
    monkeypatch, tmp_path: Path
) -> None:
    target = tmp_path / "sample.docx"
    namespace = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{namespace}"><w:body>'
            "<w:p><w:r><w:t>Hello Word</w:t></w:r></w:p>"
            "</w:body></w:document>",
        )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ValueError("empty output")),
    )
    monkeypatch.setattr("quill.io.structured.extraction_pack_missing", lambda: False)

    document = read_structured_document(target)

    assert "extraction_pack_missing" not in document.source_metadata


def test_read_structured_doc_without_libreoffice_says_what_to_do(
    monkeypatch, tmp_path: Path
) -> None:
    # MarkItDown has no .doc reader, so it is no longer asked; without
    # LibreOffice the file opens as one sentence naming the Save As that fixes it.
    target = tmp_path / "sample.doc"
    target.write_bytes(b"\xd0\xcf\x11\xe0")
    monkeypatch.setattr("quill.core.external_tools.libreoffice_executable", lambda: None)
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(AssertionError("MarkItDown cannot read .doc")),
    )

    document = read_structured_document(target)

    assert document.source_metadata["source_kind"] == "doc"
    assert document.source_metadata["engine"] == "unavailable"
    assert "Word Document (.docx)" in document.text
    assert "(free, from libreoffice.org)" in document.text
    assert "[QUILL-" not in document.text


def test_read_structured_epub_extracts_text(tmp_path: Path) -> None:
    target = tmp_path / "sample.epub"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("OEBPS/chapter1.xhtml", "<html><body><p>Hello EPUB</p></body></html>")
    document = read_structured_document(target)
    assert "# EPUB:" in document.text
    assert "Hello EPUB" in document.text


def test_read_structured_odt_extracts_text(tmp_path: Path) -> None:
    target = tmp_path / "sample.odt"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("content.xml", "<office><text:p>Hello ODT</text:p></office>")
    document = read_structured_document(target)
    # #1279: the extract carries the document's own text, with no synthetic banner.
    assert "# ODT Extract" not in document.text
    assert "Hello ODT" in document.text


def test_read_structured_rtf_extracts_text(tmp_path: Path) -> None:
    target = tmp_path / "sample.rtf"
    target.write_text(r"{\rtf1\ansi Hello RTF}", encoding="latin-1")
    document = read_structured_document(target)
    # EDS-21: RTF now round-trips through the real RTF reader rather than the
    # old lossy "# RTF Extract" placeholder, so the body text is preserved.
    assert "Hello RTF" in document.text
    assert "# RTF Extract" not in document.text
    assert document.source_metadata.get("source_kind") == "rtf"


def test_read_structured_pdf_attaches_metadata(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "sample.pdf"
    target.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_text",
        lambda _path, *, password=None: PdfExtractionResult(
            text="Extracted PDF text\n",
            quality_score=81,
            engine="pdfplumber",
            page_count=2,
            extracted_pages=2,
            page_scores=[81, 79],
        ),
    )
    document = read_structured_document(target)
    assert document.source_metadata["source_kind"] == "pdf"
    assert document.source_metadata["quality_score"] == 81
    assert document.source_metadata["page_count"] == 2


def test_read_structured_pdf_attaches_embedded_outline(monkeypatch, tmp_path: Path) -> None:
    # A PDF's embedded outline (title, page) pairs are carried in source_metadata
    # so the open flow can import them as bookmarks.
    target = tmp_path / "outline.pdf"
    target.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_text",
        lambda _path, *, password=None: PdfExtractionResult(
            text="Extracted PDF text\n",
            quality_score=81,
            engine="pdfplumber",
            page_count=3,
            extracted_pages=3,
            page_scores=[81, 79, 80],
        ),
    )
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_outline_entries",
        lambda _path, *, password=None: [("Chapter 1", 1, 1), ("Section 1.1", 2, 2)],
    )
    document = read_structured_document(target)
    # The pairs keep the shape older builds and stored sessions read; the
    # nesting rides beside them for Go To's wording only.
    assert document.source_metadata["pdf_outline"] == [("Chapter 1", 1), ("Section 1.1", 2)]
    assert document.source_metadata["pdf_outline_levels"] == [1, 2]


def test_read_structured_pdf_omits_outline_key_when_empty(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "no-outline.pdf"
    target.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_text",
        lambda _path, *, password=None: PdfExtractionResult(
            text="Extracted PDF text\n",
            quality_score=81,
            engine="pdfplumber",
            page_count=1,
            extracted_pages=1,
            page_scores=[81],
        ),
    )
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_outline_entries",
        lambda _path, *, password=None: [],
    )
    document = read_structured_document(target)
    assert "pdf_outline" not in document.source_metadata
    assert "pdf_outline_levels" not in document.source_metadata


def test_read_structured_xlsx_uses_markitdown_when_available(monkeypatch, tmp_path: Path) -> None:
    target = tmp_path / "sample.xlsx"
    target.write_bytes(b"PK\x03\x04")
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: "# Sheet: Budget\n\n| Item | Amount |\n| --- | --- |\n| Snacks | 12 |\n",
    )

    document = read_structured_document(target)

    assert document.source_metadata["source_kind"] == "xlsx"
    assert document.source_metadata["engine"] == "markitdown"
    assert "| Item | Amount |" in document.text


def test_read_structured_pdf_no_longer_gives_markitdown_an_automatic_85(
    monkeypatch, tmp_path: Path
) -> None:
    # Item 28: the normal open used to run MarkItDown on any low score, replace
    # the whole text with its answer (pages and all) and call it 85/100 without
    # looking. MarkItDown is now offered pages inside the shared reader, scored
    # by the same rules; the open path itself never calls it.
    target = tmp_path / "sample.pdf"
    target.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(
        "quill.io.structured.extract_pdf_text",
        lambda _path, *, password=None: PdfExtractionResult(
            text="Page one\fPage two\n",
            quality_score=12,
            engine="pdfplumber",
            page_count=2,
            extracted_pages=2,
            page_scores=[12, 8],
            page_engines=["pdfplumber", "markitdown"],
        ),
    )

    def _never(_path: Path) -> str:
        raise AssertionError("structured must not call MarkItDown for a PDF")

    monkeypatch.setattr("quill.io.structured.convert_with_markitdown", _never)

    document = read_structured_document(target)

    assert document.text == "Page one\fPage two\n"
    assert document.source_metadata["quality_score"] == 12
    assert document.source_metadata["page_engines"] == ["pdfplumber", "markitdown"]
    assert document.source_metadata["markitdown_used"] is True


def test_read_structured_pptx_extracts_headings_lists_tables_and_notes(
    monkeypatch, tmp_path: Path
) -> None:
    target = tmp_path / "sample.pptx"
    target.write_bytes(b"PK\x03\x04")
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (
            "# Slide Title\n\n- Top item\n  - Nested item\n\n"
            "| H1 | H2 |\n| --- | --- |\n| A | B |\n\n"
            "## Notes\n\nSpeaker note line\n"
        ),
    )

    document = read_structured_document(target)

    assert "# Slide Title" in document.text
    assert "- Top item" in document.text
    assert "  - Nested item" in document.text
    assert "| H1 | H2 |" in document.text
    assert "## Notes" in document.text
    assert "Speaker note line" in document.text


def test_read_structured_pptx_fallback_has_no_banner(monkeypatch, tmp_path: Path) -> None:
    # #1279: the built-in slide extract starts at the first slide title, not at a
    # "# PPTX Extract: <file>" banner.
    target = tmp_path / "deck.pptx"
    p_ns = "http://schemas.openxmlformats.org/presentationml/2006/main"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr(
            "ppt/slides/slide1.xml",
            f'<p:sld xmlns:p="{p_ns}" xmlns:a="{a_ns}"><p:cSld><p:spTree>'
            "<p:sp><p:txBody><a:p><a:r><a:t>Opening slide</a:t></a:r></a:p></p:txBody></p:sp>"
            "</p:spTree></p:cSld></p:sld>",
        )
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ImportError("markitdown not available")),
    )

    document = read_structured_document(target)

    assert "PPTX Extract" not in document.text
    assert "Opening slide" in document.text


def test_read_structured_ppt_without_libreoffice_says_what_to_do(
    monkeypatch, tmp_path: Path
) -> None:
    target = tmp_path / "sample.ppt"
    target.write_bytes(b"\xd0\xcf\x11\xe0")
    monkeypatch.setattr("quill.core.external_tools.libreoffice_executable", lambda: None)

    document = read_structured_document(target)

    assert document.source_metadata["source_kind"] == "ppt"
    assert document.source_metadata["engine"] == "unavailable"
    assert "PowerPoint Presentation (.pptx)" in document.text


def test_read_structured_pages_gracefully_handles_missing_deps(tmp_path: Path, monkeypatch) -> None:
    """Test that Pages import shows a helpful message when dependencies are missing."""
    target = tmp_path / "sample.pages"
    # Create a minimal ZIP file (Pages files are ZIPs)
    with zipfile.ZipFile(target, "w") as archive:
        archive.writestr("Index/Document.iwa", b"fake iwa data")

    # Mock both Pages readers to fail (simulating missing deps)
    from unittest.mock import Mock

    from quill.io import pages

    monkeypatch.setattr(
        pages, "_read_pages_via_iwa", Mock(side_effect=ImportError("keynote-parser not available"))
    )
    monkeypatch.setattr(
        pages,
        "_read_pages_via_libreoffice",
        Mock(side_effect=ImportError("markitdown not available")),
    )

    document = read_structured_document(target)

    assert "Pages import not available" in document.text
    assert "pip install keynote-parser" in document.text
    assert "Download Optional Components" in document.text
    assert "PDF and Office text extraction" in document.text
    assert document.source_metadata["source_kind"] == "pages"
    assert document.source_metadata["quality_score"] == 0


def test_pptx_slide_table_blocks_renders_multiple_body_rows() -> None:
    # Regression for BUG-6: the table builder reused the `row` name as both an
    # XML Element and a list[str]. A multi-body-row table must render every row.
    import xml.etree.ElementTree as ET

    from quill.io.office_slides import PPTX_NAMESPACES as _PPTX_NAMESPACES
    from quill.io.office_slides import slide_table_blocks as _pptx_slide_table_blocks

    a = _PPTX_NAMESPACES["a"]

    def _cell(text: str) -> str:
        return f"<a:tc><a:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></a:txBody></a:tc>"

    def _row(*cells: str) -> str:
        return "<a:tr>" + "".join(_cell(c) for c in cells) + "</a:tr>"

    xml = (
        f'<p:root xmlns:a="{a}" '
        f'xmlns:p="{_PPTX_NAMESPACES["p"]}">'
        "<a:tbl>" + _row("H1", "H2") + _row("A", "B") + _row("C", "D") + "</a:tbl></p:root>"
    )
    root = ET.fromstring(xml)

    blocks = _pptx_slide_table_blocks(root)

    assert len(blocks) == 1
    block = blocks[0]
    assert block[0] == "| H1 | H2 |"
    assert block[1] == "| --- | --- |"
    assert "| A | B |" in block
    assert "| C | D |" in block


class _StubWorksheet:
    """Minimal openpyxl-like worksheet that records how many rows are pulled."""

    def __init__(self, title: str, total_rows: int, columns: int = 2) -> None:
        self.title = title
        self._total_rows = total_rows
        self._columns = columns
        self.rows_pulled = 0

    def iter_rows(self, values_only: bool = True):
        for row_index in range(self._total_rows):
            self.rows_pulled += 1
            yield tuple(f"r{row_index}c{col}" for col in range(self._columns))


class _StubWorkbook:
    def __init__(self, worksheets: list[_StubWorksheet]) -> None:
        self.worksheets = worksheets


def test_spreadsheet_read_caps_rows_so_a_huge_sheet_cannot_exhaust_memory() -> None:
    # PERF-11: the reader must stop pulling rows at the cap rather than
    # materializing every row of a very large sheet.
    from quill.io.office_sheets import MAX_ROWS as _SPREADSHEET_MAX_ROWS
    from quill.io.office_sheets import render_workbook

    sheet = _StubWorksheet("Big", total_rows=1_000_000)
    workbook = _StubWorkbook([sheet])

    text = render_workbook(workbook)

    # Only the capped number of rows were ever pulled from the lazy iterator.
    assert sheet.rows_pulled == _SPREADSHEET_MAX_ROWS
    assert "## Sheet: Big" in text
    # #1279: the workbook's own structure only -- no "# Spreadsheet Extract" banner.
    assert text.startswith("## Sheet: Big")


def test_spreadsheet_read_caps_columns_for_very_wide_rows() -> None:
    # PERF-11: a very wide row is trimmed to the column cap.
    from quill.io.office_sheets import MAX_COLS as _SPREADSHEET_MAX_COLS
    from quill.io.office_sheets import render_workbook

    sheet = _StubWorksheet("Wide", total_rows=1, columns=500)
    workbook = _StubWorkbook([sheet])
    notes: list[str] = []

    text = render_workbook(workbook, notes)

    header = next(line for line in text.splitlines() if line.startswith("| r0c0"))
    # The header row holds at most the capped number of columns.
    assert header.count(" | ") <= _SPREADSHEET_MAX_COLS
    assert "r0c499" not in text
    # ...and the cut is said, not hidden.
    assert notes and '"Wide"' in notes[0]


def test_corrupt_xlsx_surfaces_actionable_error(monkeypatch, tmp_path: Path) -> None:
    # M-11: a BadZipFile xlsx must return a message asking the user to repair
    # the file, not the generic "import not available" message.
    bad_xlsx = tmp_path / "corrupt.xlsx"
    bad_xlsx.write_bytes(b"this is not a zip file")
    monkeypatch.setattr(
        "quill.io.structured.convert_with_markitdown",
        lambda _path: (_ for _ in ()).throw(ImportError("markitdown not available")),
    )

    document = read_structured_document(bad_xlsx)

    assert "damaged" in document.text
    assert "save it again" in document.text
    assert "import not available" not in document.text
    assert document.source_metadata["engine"] == "unavailable"


def test_a_notebook_opened_as_a_summary_cannot_be_saved_over_the_original(tmp_path: Path) -> None:
    """The cell summary is not the notebook: Save must refuse rather than replace it."""
    import pytest

    from quill.io.export import UnsupportedSaveFormatError, write_document_as

    target = tmp_path / "n.ipynb"
    original = '{"cells": [], "metadata": {"k": 1}, "nbformat": 4}'
    target.write_text(original, encoding="utf-8")
    document = read_structured_document(target)
    with pytest.raises(UnsupportedSaveFormatError):
        write_document_as(document, target)
    assert target.read_text(encoding="utf-8") == original


class _PaddedWorksheet:
    """A sheet whose declared width runs far past its content (#2858)."""

    title = "Padded"

    def iter_rows(self, values_only: bool = True):
        yield ("Name", "Score") + (None,) * 498
        yield ("Ada", 3) + ("",) * 498


def test_spreadsheet_padding_past_the_column_cap_is_not_reported_as_truncation() -> None:
    # #2858: openpyxl pads rows to the declared width; empty padding past the
    # cap is not content, so the reader must not claim it cut anything.
    from quill.io.office_sheets import render_workbook

    notes: list[str] = []
    text = render_workbook(_StubWorkbook([_PaddedWorksheet()]), notes)

    assert "| Name | Score |" in text
    assert notes == []
