"""Word export: a failed formula is retried, and a failed header is said (#2866)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

from quill.core.document import Document
from quill.core.header_footer_store import HeaderFooterSpec, HeaderFooterStore, key_for
from quill.io import docx_math, docx_writer, header_footer_export
from quill.io import text as io_text
from quill.io.pandoc import PandocUnavailableError
from quill.io.rtf_model import markdown_to_rich

_OMML = (
    '<root xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math">'
    "<m:oMath><m:r><m:t>x</m:t></m:r></m:oMath></root>"
)


@pytest.fixture(autouse=True)
def _fresh_cache():
    docx_math.clear_fragment_cache()
    yield
    docx_math.clear_fragment_cache()


def _working_pandoc(calls: list[str]):
    def convert(source, target, **_kwargs):
        calls.append(source.read_text(encoding="utf-8"))
        with ZipFile(target, "w") as archive:
            archive.writestr("word/document.xml", _OMML)

    return convert


def test_a_formula_that_failed_once_converts_once_pandoc_works(monkeypatch) -> None:
    def missing(*_args, **_kwargs):
        raise PandocUnavailableError("Pandoc is not installed")

    monkeypatch.setattr(docx_math, "convert_file_with_pandoc", missing)
    assert docx_math.omml_fragment_for_latex("x", display=False) is None

    calls: list[str] = []
    monkeypatch.setattr(docx_math, "convert_file_with_pandoc", _working_pandoc(calls))
    fragment = docx_math.omml_fragment_for_latex("x", display=False)

    assert fragment is not None and "oMath" in fragment
    assert len(calls) == 1


def test_a_formula_that_converted_is_not_converted_again(monkeypatch) -> None:
    calls: list[str] = []
    monkeypatch.setattr(docx_math, "convert_file_with_pandoc", _working_pandoc(calls))

    first = docx_math.omml_fragment_for_latex("x", display=False)
    second = docx_math.omml_fragment_for_latex("x", display=False)

    assert first == second and first is not None
    assert len(calls) == 1


def test_one_failing_formula_repeated_starts_pandoc_once_per_save(monkeypatch) -> None:
    calls: list[int] = []

    def missing(*_args, **_kwargs):
        calls.append(1)
        raise PandocUnavailableError("Pandoc is not installed")

    monkeypatch.setattr(docx_math, "convert_file_with_pandoc", missing)
    rich = markdown_to_rich(r"One \(x\) two \(x\) three \(x\)")

    data = docx_writer.rich_to_docx_bytes(rich)

    assert len(calls) == 1
    with ZipFile(BytesIO(data)) as archive:
        assert archive.read("word/document.xml").decode().count(r"\(x\)") == 3


def _store_with_header(monkeypatch, tmp_path: Path, target: Path) -> None:
    store = HeaderFooterStore(path=tmp_path / "header_footer.json")
    store.set(key_for(target), HeaderFooterSpec(header_center="Chapter {title}"))
    monkeypatch.setattr(HeaderFooterStore, "load", classmethod(lambda cls, path=None: store))


def _header_text(path: Path) -> str:
    with ZipFile(path) as archive:
        return "".join(
            archive.read(name).decode("utf-8")
            for name in archive.namelist()
            if name.startswith("word/header")
        )


def test_a_header_that_writes_is_in_the_file_and_nothing_is_said(monkeypatch, tmp_path) -> None:
    target = tmp_path / "book.docx"
    _store_with_header(monkeypatch, tmp_path, target)
    said: list[str] = []
    monkeypatch.setattr(io_text, "_save_warning_hook", said.append)

    docx_writer.write_docx(Document(text="Body text.", path=target), target)

    assert "Chapter book" in _header_text(target)
    assert said == []


def test_a_header_that_fails_part_way_is_left_out_whole_and_said(monkeypatch, tmp_path) -> None:
    target = tmp_path / "book.docx"
    _store_with_header(monkeypatch, tmp_path, target)
    said: list[str] = []
    monkeypatch.setattr(io_text, "_save_warning_hook", said.append)
    real = header_footer_export.docx_apply_header_footer

    def half_then_fail(built, spec, **kwargs):
        real(built, spec, **kwargs)  # the header is in the document now...
        raise RuntimeError("footer part refused")  # ...and the footer never arrives

    monkeypatch.setattr(header_footer_export, "docx_apply_header_footer", half_then_fail)

    docx_writer.write_docx(Document(text="Body text.", path=target), target)

    assert "Chapter book" not in _header_text(target)
    with ZipFile(target) as archive:
        assert "Body text." in archive.read("word/document.xml").decode("utf-8")
    assert len(said) == 1
    assert "book.docx was saved without its headers and footers" in said[0]
