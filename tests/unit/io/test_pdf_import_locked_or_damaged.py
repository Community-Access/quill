"""Import / Convert of an encrypted or damaged PDF says why, in words (#4719 #2853).

Disposable fixtures only: a password-protected PDF made with pypdf and a file
that is not a PDF at all, both in ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("pypdfium2")
pypdf = pytest.importorskip("pypdf")

from quill.core.import_convert import failed_sentence  # noqa: E402
from quill.io.docconvert import (  # noqa: E402
    DocConvertError,
    _Deps,
    convert_document,
    convert_with_local_ocr,
)
from quill.io.ocr import OcrResult  # noqa: E402
from quill.io.pdf_raster import PdfRasterError, drawn_pages, pdf_page_count  # noqa: E402


def _locked(tmp_path: Path) -> Path:
    writer = pypdf.PdfWriter()
    writer.add_blank_page(200, 200)
    writer.encrypt("disposable-password")
    path = tmp_path / "locked.pdf"
    with path.open("wb") as handle:
        writer.write(handle)
    return path


def _damaged(tmp_path: Path) -> Path:
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"%PDF-1.7\nthis is not a PDF body\n%%EOF\n")
    return path


@pytest.mark.parametrize(
    ("make", "said"),
    [(_locked, "is password-protected"), (_damaged, "looks damaged")],
)
def test_import_says_why_instead_of_raising_a_reader_error(tmp_path: Path, make, said: str) -> None:
    path = make(tmp_path)
    with pytest.raises(DocConvertError) as caught:
        convert_document(path)
    message = failed_sentence(path.name, caught.value)
    assert said in message
    assert path.name in message
    assert "PDFium" not in message


@pytest.mark.parametrize(
    ("make", "said"),
    [(_locked, "is password-protected"), (_damaged, "looks damaged")],
)
def test_local_ocr_of_a_locked_or_damaged_pdf_says_why(tmp_path: Path, make, said: str) -> None:
    path = make(tmp_path)
    recognised: list[Path] = []

    def ocr(image: Path, language: str) -> OcrResult:
        recognised.append(image)
        return OcrResult(text="", engine="test")

    deps = _Deps(tesseract_ready=lambda: True, ocr_image=ocr)
    with pytest.raises(DocConvertError, match=said):
        convert_with_local_ocr(path, deps=deps)
    assert recognised == []


@pytest.mark.parametrize(
    ("make", "said"),
    [(_locked, "is password-protected"), (_damaged, "looks damaged")],
)
def test_page_helpers_raise_the_product_error(tmp_path: Path, make, said: str) -> None:
    path = make(tmp_path)
    with pytest.raises(PdfRasterError, match=said):
        pdf_page_count(path)
    with pytest.raises(PdfRasterError, match=said):
        drawn_pages(path, tmp_path)


def test_scan_pdf_helper_accepts_an_explicit_password_without_storing_it(tmp_path: Path) -> None:
    path = _locked(tmp_path)
    assert pdf_page_count(path, "disposable-password") == 1
    pages = tmp_path / "pages"
    pages.mkdir()
    iterator, count = drawn_pages(path, pages, password="disposable-password")
    rendered = list(iterator)
    assert count == 1
    assert len(rendered) == 1 and rendered[0].is_file()
