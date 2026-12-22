"""Lossless local page orientation and evidence for the selected page report."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

from quill.io.scanning.document import ScanPage


@contextmanager
def working_image(source: Path, turns: int) -> Iterator[Path]:
    if not turns:
        with Image.open(source) as image:
            if image.getexif().get(274, 1) not in range(2, 9):
                yield source
                return
            if image.width * image.height > 40_000_000:
                raise ValueError("Page exceeds image limit")
            with TemporaryDirectory(prefix="quill-scan-page-") as folder:
                target = Path(folder) / "working.png"
                with ImageOps.exif_transpose(image) as transposed:
                    transposed.save(target, format="PNG")
                yield target
            return
    rotations = (Image.Transpose.ROTATE_270, Image.Transpose.ROTATE_180, Image.Transpose.ROTATE_90)
    with TemporaryDirectory(prefix="quill-scan-page-") as folder:
        target = Path(folder) / "working.png"
        with Image.open(source) as image:
            if image.width * image.height > 40_000_000:
                raise ValueError("Page exceeds image limit")
            with ImageOps.exif_transpose(image) as visible:
                with visible.transpose(rotations[turns - 1]) as rotated:
                    rotated.save(target, format="PNG")
        yield target


def page_facts(page: ScanPage) -> str:
    with Image.open(page.working_source) as image:
        width, height = image.size
        if image.getexif().get(274, 1) in (5, 6, 7, 8):
            width, height = height, width
        if width * height > 40_000_000:
            raise ValueError("Page exceeds image limit")
        with image.convert("L") as gray:
            low, high = gray.getextrema()
    if page.turns % 2:
        width, height = height, width
    text = page.candidate if page.candidate is not None else page.original
    if page.text_image_stale:
        quality = "Text is from a previous working image. Read this page again."
    elif page.problem:
        quality = page.problem
    elif not page.attempted and not text:
        quality = "No recorded OCR result."
    elif not text.strip():
        quality = "OCR returned no text."
    elif len(text.split()) < 5:
        quality = f"Sparse OCR result: {len(text.split())} words. Review the page."
    else:
        quality = f"OCR result: {len(text.split())} words."
    uniform = " Image has uniform brightness and may be blank." if low == high else ""
    return (
        f"Working image: {width} by {height} pixels. Rotation from original: "
        f"{page.turns * 90} degrees clockwise. {quality}{uniform} "
        "These checks cannot establish reading orientation or completeness."
    )
