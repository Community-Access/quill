"""PDF pages as pictures, for the OCR tiers that read them.

Moved out of :mod:`quill.io.docconvert` on 2026-10-15, when that module gained
its second on-device OCR engine (Windows OCR beside Tesseract) and needed the
room under GATE-11. Both engines read the same pictures: ``pypdfium2`` renders
each page at about 150 dots per inch, which is enough for either engine and
small enough that a long scan does not fill the temporary folder.

A PDF is untrusted input, so drawing it is bounded (#3638, #2854): a page is
never drawn bigger than :data:`MAX_PAGE_PIXELS` (an oversized page is drawn at
a lower resolution instead), a document longer than :data:`MAX_RENDER_PAGES`
is refused before any page is drawn, pages can be drawn one at a time with
:func:`iter_pdf_pages` so the caller decides how many PNGs exist at once, and
an optional *cancel_requested* is asked before every page. An ordinary page
(Letter or A4, even A3) is still drawn at exactly 150 dpi.

wx-free; in scope for strict ``mypy``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError

__all__ = [
    "MAX_PAGE_PIXELS",
    "MAX_RENDER_PAGES",
    "PdfRasterError",
    "PdfRenderCancelled",
    "PdfTooManyPagesError",
    "drawn_pages",
    "iter_pdf_pages",
    "page_scale",
    "pdf_page_count",
    "pdf_page_hint",
    "render_pdf_pages",
]

#: The resolution the pages are drawn at. 150 dpi reads well with both engines.
RENDER_DPI = 150

#: The most pixels one drawn page may have: 40 million, the same ceiling QUILL
#: Scan puts on an imported page. A 14400-point-square page at 150 dpi would be
#: 900 million (about 3.6 GB of bitmap); it is drawn smaller instead.
MAX_PAGE_PIXELS = 40_000_000

#: The most pages one PDF may have before it is refused rather than drawn.
MAX_RENDER_PAGES = 1000


class PdfRasterError(CodedError):
    """The pages could not be drawn (``pypdfium2`` is missing or the file is unreadable)."""

    code = "QUILL-IO-PDFRASTER-FAILED"


class PdfTooManyPagesError(PdfRasterError):
    """The PDF has more pages than may be drawn; nothing was drawn."""

    code = "QUILL-IO-PDFRASTER-TOO-MANY-PAGES"

    def __init__(self, pages: int, limit: int) -> None:
        super().__init__(
            f"This PDF has {pages} pages, and at most {limit} can be read as pictures. "
            "Split it into shorter PDFs and read each one."
        )
        self.pages = pages
        self.limit = limit


class PdfRenderCancelled(PdfRasterError):
    """Drawing stopped because the caller asked it to."""

    code = "QUILL-IO-PDFRASTER-CANCELLED"


def page_scale(width_pt: float, height_pt: float, *, max_pixels: int | None = None) -> float:
    """The scale to draw a page of this size at: 150 dpi, or less for a huge page.

    *max_pixels* defaults to :data:`MAX_PAGE_PIXELS`. Raises
    :class:`PdfRasterError` for a size that is not a real page.
    """
    if max_pixels is None:
        max_pixels = MAX_PAGE_PIXELS
    if not all(math.isfinite(v) and v > 0 for v in (width_pt, height_pt)):
        raise PdfRasterError("A page of this PDF has no usable size, so it cannot be drawn.")
    scale = RENDER_DPI / 72
    # +1 on each side: pdfium rounds each dimension up.
    if (width_pt * scale + 1) * (height_pt * scale + 1) > max_pixels:
        scale = math.sqrt(max_pixels / (width_pt * height_pt)) * 0.99
        while (width_pt * scale + 1) * (height_pt * scale + 1) > max_pixels and scale > 1e-6:
            scale *= 0.99
    return scale


#: PDFium's load error for a missing or wrong password (``FPDF_ERR_PASSWORD``).
_PDFIUM_PASSWORD_ERROR = 4


def _open_pdf(pdfium: Any, path: Path, password: str = "") -> Any:
    """Open *path* with pdfium, or raise :class:`PdfRasterError` saying why.

    A password-protected or damaged PDF used to escape as a raw ``PdfiumError``
    ("Failed to load document (PDFium: Incorrect password error)") instead of
    the sentence Import / Convert says for every other unreadable PDF (#2853).
    """
    try:
        return pdfium.PdfDocument(str(path), password=password)
    except pdfium.PdfiumError as exc:
        if getattr(exc, "err_code", None) == _PDFIUM_PASSWORD_ERROR:
            raise PdfRasterError(
                f"{path.name} is password-protected. Open it with File > Open instead, "
                "which asks for the password and never stores it."
            ) from exc
        raise PdfRasterError(
            f"{path.name} could not be read; it looks damaged. Try downloading it again "
            "or exporting it again from the program that made it."
        ) from exc


def pdf_page_count(path: Path, password: str = "") -> int:
    """How many pages *path* has, or ``0`` when ``pypdfium2`` is not installed."""
    try:
        import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found]
    except ImportError:
        return 0
    document = _open_pdf(pdfium, path, password)
    try:
        return len(document)
    finally:
        document.close()


def pdf_page_hint(path: Path, password: str = "") -> int:
    """:func:`pdf_page_count` as a hint: ``0`` for a PDF pdfium cannot open."""
    try:
        return pdf_page_count(path, password)
    except PdfRasterError:
        return 0


def iter_pdf_pages(
    path: Path,
    work_dir: Path,
    *,
    max_pages: int = MAX_RENDER_PAGES,
    cancel_requested: Callable[[], bool] | None = None,
    password: str = "",
) -> Iterator[Path]:
    """Draw the pages of *path* one at a time, yielding each PNG as it is made.

    Nothing is drawn until the caller asks for the next page, so a caller that
    reads and deletes each picture keeps one on disk at a time. Raises
    :class:`PdfTooManyPagesError` before drawing anything when the PDF is longer
    than *max_pages*, and :class:`PdfRenderCancelled` when *cancel_requested*
    answers True before a page.
    """
    try:
        import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found]
    except ImportError as exc:
        raise PdfRasterError(
            "Reading PDF pages requires the pypdfium2 package, which is not installed."
        ) from exc
    document = _open_pdf(pdfium, path, password)
    try:
        count = len(document)
        if count > max_pages:
            raise PdfTooManyPagesError(count, max_pages)
        for index in range(count):
            if cancel_requested is not None and cancel_requested():
                raise PdfRenderCancelled("Drawing the PDF's pages was stopped.")
            page = document[index]
            try:
                width, height = page.get_size()
                bitmap = page.render(scale=page_scale(width, height))
                try:
                    image = bitmap.to_pil()
                    target = work_dir / f"page-{index + 1:04d}.png"
                    image.save(target)
                finally:
                    bitmap.close()
            finally:
                page.close()
            yield target
    finally:
        document.close()


def drawn_pages(
    path: Path,
    work_dir: Path,
    *,
    max_pages: int = MAX_RENDER_PAGES,
    cancel_requested: Callable[[], bool] | None = None,
    password: str = "",
) -> tuple[Iterator[Path], int]:
    """:func:`iter_pdf_pages` and how many pages it will draw, for a progress count."""
    pages = iter_pdf_pages(
        path,
        work_dir,
        max_pages=max_pages,
        cancel_requested=cancel_requested,
        password=password,
    )
    return pages, min(pdf_page_count(path, password), max_pages)


def render_pdf_pages(
    path: Path,
    work_dir: Path,
    *,
    max_pages: int = MAX_RENDER_PAGES,
    cancel_requested: Callable[[], bool] | None = None,
    password: str = "",
) -> list[Path]:
    """Draw each page of *path* as a PNG in *work_dir*, in order.

    The same limits as :func:`iter_pdf_pages`; every page is drawn before this
    returns, so prefer the iterator when the pages are read one by one.
    """
    return list(
        iter_pdf_pages(
            path,
            work_dir,
            max_pages=max_pages,
            cancel_requested=cancel_requested,
            password=password,
        )
    )
