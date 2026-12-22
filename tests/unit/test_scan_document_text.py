import pytest

from quill.io.scanning.text_export import write_document_text


def test_html_export_preserves_page_regions_and_escapes_recognized_markup():
    from quill.io.scanning.text_export import render_document_html

    rendered = render_document_html(("<script>alert('x')</script> & text", ""), (2, 4))

    assert 'aria-label="Page 2"' in rendered
    assert 'aria-label="Page 4"' in rendered
    assert rendered.count('<section class="page"') == 2
    assert "&lt;script&gt;alert('x')&lt;/script&gt; &amp; text" in rendered
    assert "<script>" not in rendered
    assert "<h1" not in rendered and "<table" not in rendered
    assert "https://" not in rendered and "<script src=" not in rendered


def test_markdown_export_keeps_pages_and_treats_source_as_literal_text():
    from quill.io.scanning.text_export import render_document_markdown

    text = "## Heading | cell\n```\n<script>alert(1)</script>"
    rendered = render_document_markdown((text, ""), (3, 5))

    assert "Page 3\n\n\\#\\# Heading \\| cell  " in rendered
    assert "\\`\\`\\`  \n\\<script\\>alert\\(1\\)\\<\\/script\\>" in rendered
    assert "Page 5" in rendered
    assert "```" not in rendered


def test_markup_export_requires_overwrite_consent_and_replaces_atomically(tmp_path):
    import pytest

    from quill.io.scanning.text_export import write_document_export

    target = tmp_path / "corrected.md"
    write_document_export(target, ("First", "", "Third"), (1, 2, 3))
    original = target.read_bytes()
    assert b"Page 1" in original and b"Page 2" in original and b"Page 3" in original
    assert b"First" in original and b"Third" in original
    with pytest.raises(FileExistsError):
        write_document_export(target, ("Changed",), (1,))
    assert target.read_bytes() == original
    write_document_export(target, ("Changed",), (1,), overwrite=True)
    assert b"Changed" in target.read_bytes()
    html_target = tmp_path / "corrected.html"
    write_document_export(html_target, ("<literal>",), (7,))
    assert b"&lt;literal&gt;" in html_target.read_bytes()
    assert {path.name for path in tmp_path.iterdir()} == {"corrected.md", "corrected.html"}


def test_order_unicode_empty_and_existing_destination(tmp_path):
    target = tmp_path / "fiction.txt"
    write_document_text(target, ("Corrected café", "", "Last"))
    value = "Corrected café\n\f\n\n\f\nLast".encode()
    assert target.read_bytes() == value
    with pytest.raises(FileExistsError):
        write_document_text(target, ("Different",))
    assert target.read_bytes() == value
    assert list(tmp_path.iterdir()) == [target]


def test_a_replacement_the_person_agreed_to_is_written_whole(tmp_path):
    target = tmp_path / "fiction.txt"
    target.write_text("old", encoding="utf-8")
    write_document_text(target, ("New", "Last"), overwrite=True)
    assert target.read_bytes() == b"New\n\f\nLast"
    assert list(tmp_path.iterdir()) == [target]  # no staged file left behind


def test_searchable_pdf_replaces_only_when_agreed(tmp_path, monkeypatch):
    pytest.importorskip("pypdf")
    from threading import Event

    from quill.io.scanning import searchable_pdf
    from quill.io.scanning.recognition import Preferences

    def reached(*_args):
        raise ValueError("reached the reading")

    monkeypatch.setattr(searchable_pdf, "searchable_page", reached)
    monkeypatch.setattr(searchable_pdf, "working_image", lambda *_: _Here(tmp_path))
    target = tmp_path / "old.pdf"
    target.write_bytes(b"old")
    pages = ((tmp_path / "page.png", 0),)
    with pytest.raises(FileExistsError):
        searchable_pdf.export_pdf(pages, target, Preferences(), Event())
    with pytest.raises(ValueError, match="reached the reading"):
        searchable_pdf.export_pdf(pages, target, Preferences(), Event(), overwrite=True)
    assert target.read_bytes() == b"old"  # nothing replaced until the PDF is whole


class _Here:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        return self.path

    def __exit__(self, *_exc):
        return False


def test_brf_export_has_page_markers_and_fits_cells(tmp_path):
    from quill.io.scanning.text_export import write_brf_export

    target = tmp_path / "document.brf"
    write_brf_export(
        target,
        ("Alpha beta gamma", "Second"),
        (1, 2),
        cells=10,
        translate=lambda text: text,
    )
    data = target.read_bytes()
    assert b"Page 1" in data
    assert b"Alpha beta" in data
    assert b"\x0c" in data
    assert b"Page 2" in data


def test_epub_export_is_a_complete_local_archive(tmp_path):
    import zipfile

    from quill.io.scanning.text_export import write_epub_export

    target = tmp_path / "document.epub"
    write_epub_export(target, ("A page", "Another page"), (1, 2))
    with zipfile.ZipFile(target) as archive:
        assert "mimetype" in archive.namelist()
        assert "OEBPS/content.opf" in archive.namelist()
        assert "OEBPS/nav.xhtml" in archive.namelist()
        assert "Page 1" in archive.read("OEBPS/page-1.xhtml").decode()


def test_page_image_export_never_overwrites(tmp_path):
    from PIL import Image

    from quill.io.scanning.document import ScanPage
    from quill.io.scanning.text_export import export_page_images

    source = tmp_path / "source.png"
    Image.new("RGB", (20, 10), "white").save(source)
    output = tmp_path / "images"
    paths = export_page_images(output, [ScanPage(source)])
    assert paths == (output / "scan-page-001.png",)
    assert paths[0].is_file()
    with pytest.raises(FileExistsError):
        export_page_images(output, [ScanPage(source)])


def test_table_review_is_preserved_in_html_and_epub():
    from quill.io.scanning.table_layout import TableBlock, TableGrid
    from quill.io.scanning.text_export import render_document_html

    grid = TableGrid(
        blocks=(
            TableBlock(1, 1, "Month", (0, 0, 20, 10)),
            TableBlock(1, 2, "Amount", (30, 0, 60, 10)),
            TableBlock(2, 1, "May", (0, 20, 20, 30)),
            TableBlock(2, 2, "$12", (30, 20, 60, 30)),
        ),
        rows=2,
        columns=2,
        header_rows=1,
        reliable=True,
    )
    rendered = render_document_html(
        ("May bill",),
        (1,),
        tables=(grid.as_json(),),
    )
    assert "<table" in rendered
    assert "<th>Month</th>" in rendered
    assert "<td>$12</td>" in rendered
