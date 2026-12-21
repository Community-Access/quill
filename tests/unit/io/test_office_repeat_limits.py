"""Exercise file readers with small normal formatting and reduced test budgets."""

from zipfile import ZipFile

import pytest

from quill.io import office_slides, office_word
from quill.io.office_text import OfficeReadError


def test_word_list_indent_budget(tmp_path, monkeypatch):
    path = tmp_path / "list.docx"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "word/document.xml",
            f"""<w:document xmlns:w="{office_word._W}">
        <w:body><w:p><w:pPr><w:numPr><w:ilvl w:val="2"/><w:numId w:val="1"/>
        </w:numPr></w:pPr><w:r><w:t>Example</w:t></w:r></w:p></w:body></w:document>""",
        )
    assert "Example" in office_word.read_docx_xml(path)
    monkeypatch.setattr(office_word, "_MAX_LIST_LEVEL", 1, raising=False)
    with pytest.raises(OfficeReadError, match="indentation"):
        office_word.read_docx_xml(path)


def test_slide_indent_budget(tmp_path, monkeypatch):
    path = tmp_path / "talk.pptx"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "ppt/slides/slide1.xml",
            f"""<p:sld xmlns:p="{office_slides._NS["p"]}" xmlns:a="{office_slides._NS["a"]}">
        <p:spTree><p:sp><p:txBody><a:p><a:pPr lvl="2"/><a:r><a:t>Example</a:t></a:r></a:p>
        </p:txBody></p:sp></p:spTree></p:sld>""",
        )
    assert "Example" in office_slides.read_pptx_text(path).text
    monkeypatch.setattr(office_slides, "_MAX_LIST_LEVEL", 1, raising=False)
    with pytest.raises(OfficeReadError, match="indentation"):
        office_slides.read_pptx_text(path)


def test_odt_space_budget_is_shared_across_paragraphs(tmp_path, monkeypatch):
    path = tmp_path / "notes.odt"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "content.xml",
            f"""<office:document-content xmlns:office="{office_word._ODF_OFFICE}"
        xmlns:text="{office_word._ODF_TEXT}">
        <office:body><office:text><text:p>A<text:s text:c="2"/>B</text:p>
        <text:p>C<text:s text:c="2"/>D</text:p></office:text>
        </office:body></office:document-content>""",
        )
    assert "A  B" in office_word.read_odt_xml(path)
    monkeypatch.setattr(office_word, "_MAX_EXPANDED_SPACES", 3, raising=False)
    with pytest.raises(OfficeReadError, match="spaces"):
        office_word.read_odt_xml(path)
