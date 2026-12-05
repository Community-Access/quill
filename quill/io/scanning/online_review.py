"""Create bounded local review copies for selected-page OCR without any transport."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path

from PIL import Image

from quill.io.pdf_raster import RENDER_DPI
from quill.io.scanning.document import ScanPage
from quill.io.scanning.working_page import working_image

MAX_PIXELS = 8_000_000
MAX_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class ReviewedRaster:
    pixels: bytes
    version: str


def _flatten(image: Image.Image) -> ReviewedRaster:
    if image.width * image.height > MAX_PIXELS:
        raise ValueError("The selected page exceeds the pixel limit.")
    with image.convert("RGBA") as rgba, Image.new("RGB", image.size, "white") as canvas:
        canvas.paste(rgba, mask=rgba.getchannel("A"))
        with BytesIO() as output:
            canvas.save(output, "PNG")
            if output.tell() > MAX_BYTES:
                raise ValueError("The selected page exceeds the byte limit.")
            pixels = output.getvalue()
    return ReviewedRaster(pixels, sha256(pixels).hexdigest())


def review_scan(page: ScanPage, *, confirmed_non_sensitive: bool) -> ReviewedRaster:
    if not confirmed_non_sensitive or page.pair_id or page.side:
        raise ValueError("Only explicitly reviewed non-sensitive pages are eligible.")
    with working_image(page.working_source, page.turns) as path, Image.open(path) as image:
        return _flatten(image)


def review_pdf(
    path: Path, numbers: tuple[int, ...], *, confirmed_non_sensitive: bool
) -> tuple[ReviewedRaster, ...]:
    import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found]

    if (
        not confirmed_non_sensitive
        or not 1 <= len(numbers) <= 4
        or len(set(numbers)) != len(numbers)
    ):
        raise ValueError("Confirm one to four distinct non-sensitive pages.")
    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("PDF exceeds the input limit.")
    result = []
    with pdfium.PdfDocument(str(path)) as document:
        if any(type(n) is not int or not 1 <= n <= len(document) for n in numbers):
            raise ValueError("Selected PDF page is unavailable.")
        for number in sorted(numbers):
            page = document[number - 1]
            try:
                width, height = page.get_size()
                scale = RENDER_DPI / 72
                if not all(isfinite(v) and 0 < v <= 4096 for v in (width, height)) or (
                    (int(width * scale) + 1) * (int(height * scale) + 1) > MAX_PIXELS
                ):
                    raise ValueError("PDF page exceeds the rendering limit.")
                bitmap = page.render(scale=scale)
                try:
                    with bitmap.to_pil() as image:
                        result.append(_flatten(image))
                finally:
                    bitmap.close()
            finally:
                page.close()
    return tuple(result)


def selected_pdf_text(path: Path, number: int) -> str:
    """Read the selected local text layer; never include it in an image request."""
    import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found]

    if path.stat().st_size > 32 * 1024 * 1024:
        raise ValueError("PDF exceeds the input limit.")
    with pdfium.PdfDocument(str(path)) as document:
        if type(number) is not int or not 1 <= number <= len(document):
            raise ValueError("Selected PDF page is unavailable.")
        page = document[number - 1]
        try:
            layer = page.get_textpage()
            try:
                if layer.count_chars() > 100_000:
                    raise ValueError("The selected text layer exceeds the review limit.")
                return str(layer.get_text_bounded()).strip()
            finally:
                layer.close()
        finally:
            page.close()


@dataclass(frozen=True)
class OcrComparison:
    page_id: str
    raster_version: str
    prior_text: str
    proposed_text: str

    def apply(self, page: ScanPage, *, explicitly_replace: bool) -> bool:
        if (
            not explicitly_replace
            or not self.proposed_text.strip()
            or page.pair_id
            or page.side
            or page.page_id != self.page_id
            or page.corrected != self.prior_text
        ):
            return False
        if review_scan(page, confirmed_non_sensitive=True).version != self.raster_version:
            return False
        page.corrected = self.proposed_text
        page.edited = True
        return True
