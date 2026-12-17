"""Drawing a PDF's pages is bounded: pixels, pages, cancel and disk (#3638, #2854)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.error_codes import CodedError
from quill.io import pdf_raster

pdfium = pytest.importorskip("pypdfium2")

LETTER = (612.0, 792.0)


def _pdf(path: Path, pages: int, size: tuple[float, float] = LETTER) -> Path:
    document = pdfium.PdfDocument.new()
    for _ in range(pages):
        document.new_page(*size)
    document.save(str(path))
    document.close()
    return path


def test_an_ordinary_page_is_drawn_at_150_dpi() -> None:
    assert pdf_raster.page_scale(*LETTER) == pytest.approx(150 / 72)
    assert pdf_raster.page_scale(842, 1191) == pytest.approx(150 / 72)  # A3


def test_a_huge_page_is_drawn_smaller_and_under_the_cap() -> None:
    width = height = 14_400.0  # 900 million pixels at 150 dpi
    scale = pdf_raster.page_scale(width, height)
    assert scale < 150 / 72
    assert (width * scale + 1) * (height * scale + 1) <= pdf_raster.MAX_PAGE_PIXELS
    assert (width * scale) * (height * scale) > 0.9 * pdf_raster.MAX_PAGE_PIXELS


@pytest.mark.parametrize("size", [(0.0, 792.0), (612.0, float("nan")), (-1.0, 5.0)])
def test_a_page_with_no_real_size_is_refused(size: tuple[float, float]) -> None:
    with pytest.raises(pdf_raster.PdfRasterError):
        pdf_raster.page_scale(*size)


def test_normal_pages_render_as_before(tmp_path: Path) -> None:
    source = _pdf(tmp_path / "two.pdf", 2)
    pictures = pdf_raster.render_pdf_pages(source, tmp_path)
    assert [p.name for p in pictures] == ["page-0001.png", "page-0002.png"]
    from PIL import Image

    with Image.open(pictures[0]) as image:
        assert image.size in {(1275, 1650), (1276, 1650), (1275, 1651), (1276, 1651)}


def test_an_oversized_page_renders_within_the_pixel_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf_raster, "MAX_PAGE_PIXELS", 500_000)
    source = _pdf(tmp_path / "poster.pdf", 1, (2000.0, 2000.0))
    [picture] = pdf_raster.render_pdf_pages(source, tmp_path)
    from PIL import Image

    with Image.open(picture) as image:
        assert image.width * image.height <= 500_000


def test_too_many_pages_is_refused_before_any_is_drawn(tmp_path: Path) -> None:
    source = _pdf(tmp_path / "long.pdf", 4)
    work = tmp_path / "work"
    work.mkdir()
    with pytest.raises(pdf_raster.PdfTooManyPagesError) as caught:
        pdf_raster.render_pdf_pages(source, work, max_pages=3)
    assert isinstance(caught.value, CodedError)
    assert isinstance(caught.value, pdf_raster.PdfRasterError)
    assert "4 pages" in str(caught.value) and "at most 3" in str(caught.value)
    assert list(work.iterdir()) == []


def test_cancel_is_heard_between_pages(tmp_path: Path) -> None:
    source = _pdf(tmp_path / "three.pdf", 3)
    drawn: list[Path] = []

    def after_one() -> bool:
        return len(drawn) >= 1

    with pytest.raises(pdf_raster.PdfRenderCancelled):
        for picture in pdf_raster.iter_pdf_pages(source, tmp_path, cancel_requested=after_one):
            drawn.append(picture)
    assert len(drawn) == 1
    assert not (tmp_path / "page-0002.png").exists()


def test_pages_are_drawn_only_when_asked_for(tmp_path: Path) -> None:
    source = _pdf(tmp_path / "three.pdf", 3)
    pages = pdf_raster.iter_pdf_pages(source, tmp_path)
    first = next(pages)
    assert first.exists() and not (tmp_path / "page-0002.png").exists()
    pages.close()


# -- the OCR loop that reads them ----------------------------------------------


def _ocr_deps(tmp_path: Path, read: list[Path]):
    from quill.io import docconvert
    from quill.io.ocr import OcrResult

    def recognize(image: Path, _lang: str) -> OcrResult:
        # Only the page being read is on disk: the earlier ones are gone.
        assert sorted(p.name for p in image.parent.iterdir()) == [image.name]
        read.append(image)
        return OcrResult(text=f"text of {image.name}", engine="test")

    return docconvert._Deps(tesseract_ready=lambda: True, ocr_image=recognize)


def test_ocr_reads_one_page_on_disk_at_a_time(tmp_path: Path) -> None:
    from quill.io import docconvert

    source = _pdf(tmp_path / "scan.pdf", 3)
    read: list[Path] = []
    outcome = docconvert.convert_with_local_ocr(source, deps=_ocr_deps(tmp_path, read))
    assert outcome.page_count == 3
    assert "<!-- Page 3 -->" in outcome.text
    assert [p.name for p in read] == ["page-0001.png", "page-0002.png", "page-0003.png"]


def test_ocr_cancel_stops_before_the_next_page_is_drawn(tmp_path: Path) -> None:
    from quill.io import docconvert

    source = _pdf(tmp_path / "scan.pdf", 3)
    read: list[Path] = []
    with pytest.raises(docconvert.DocConvertCancelled):
        docconvert.convert_with_local_ocr(
            source, deps=_ocr_deps(tmp_path, read), cancel_requested=lambda: len(read) >= 1
        )
    assert len(read) == 1


def test_ocr_of_a_pdf_over_the_page_limit_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.io import docconvert

    real = pdf_raster.drawn_pages
    monkeypatch.setattr(
        docconvert,
        "drawn_pages",
        lambda path, work, cancel_requested=None: real(
            path, work, max_pages=2, cancel_requested=cancel_requested
        ),
    )
    source = _pdf(tmp_path / "scan.pdf", 3)
    with pytest.raises(docconvert.DocConvertError, match="at most 2"):
        docconvert.convert_with_local_ocr(source, deps=_ocr_deps(tmp_path, []))


# -- QUILL Scan's import ---------------------------------------------------------


def test_scan_import_refuses_a_pdf_longer_than_a_document(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.io.scanning import inbox

    monkeypatch.setattr(inbox, "MAX_PAGES", 2)
    source = _pdf(tmp_path / "long.pdf", 3)
    with pytest.raises(ValueError, match="long.pdf could not be opened as a PDF: .*at most 2"):
        inbox.expand([source], tmp_path / "work")


def test_scan_import_keeps_what_was_drawn_when_stopped(tmp_path: Path) -> None:
    from quill.io.scanning import inbox

    source = _pdf(tmp_path / "three.pdf", 3)
    work = tmp_path / "work"
    calls = {"n": 0}

    def stop_after_two_checks() -> bool:
        calls["n"] += 1
        return calls["n"] > 2  # the source check, then page 1; page 2 is refused

    pages = inbox.expand([source], work, stop_after_two_checks)
    assert [p.name for p in pages] == ["three.pdf, page 1"]
