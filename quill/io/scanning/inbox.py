"""Local still-image ingestion and evidence for the batch review list."""

import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

from quill.core.atomic_io import atomic_output
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import MAX_IMAGE, MAX_PAGES

#: Picture formats a page can come from: a scan, a camera, a phone or a screenshot.
PICTURE_FORMATS = ("PNG", "JPEG", "HEIF", "BMP", "TIFF", "WEBP")
# A phone photo carrying a second picture (depth, a preview) is a JPEG that
# Pillow names "MPO"; its first frame is the photo. Refusing it refused nearly
# every photo a recent phone sends (found with a real iPhone, 2026-12-08).
PHONE_JPEG = "MPO"
#: What the open dialog, the drop target and the phone folder accept.
PICTURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".heic", ".heif", ".bmp", ".tif", ".tiff", ".webp")
PDF_SUFFIX = ".pdf"
#: A page with this much text of its own in a PDF is not read again.
PDF_TEXT_ENOUGH = 40


def _allow_heic() -> None:
    """Let Pillow open iPhone pictures, when pillow-heif is installed."""
    try:
        import pillow_heif  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        return
    pillow_heif.register_heif_opener()


def accepted(path: Path) -> bool:
    return path.suffix.lower() in (*PICTURE_SUFFIXES, PDF_SUFFIX)


@dataclass(frozen=True)
class Incoming:
    """One page on its way in: a picture, and the text a PDF already had."""

    picture: Path
    name: str
    text: str = ""


def expand(
    sources: list[Path], work_dir: Path, cancel_requested: Callable[[], bool] | None = None
) -> list[Incoming]:
    """Pictures as they are; each PDF page drawn as a picture, with its own text.

    Raises ValueError for a PDF that cannot be drawn, naming it -- including one
    with more pages than a Scan document holds, refused before any is drawn.
    When *cancel_requested* answers True the pages drawn so far are returned and
    nothing more is drawn (#3638).
    """
    from quill.io.pdf_raster import PdfRasterError, PdfRenderCancelled, iter_pdf_pages

    pages: list[Incoming] = []
    for source in sources:
        if cancel_requested is not None and cancel_requested():
            break
        if source.suffix.lower() != PDF_SUFFIX:
            pages.append(Incoming(source, source.name))
            continue
        folder = work_dir / f"pdf-{len(pages)}-{source.stem[:20]}"
        folder.mkdir(parents=True, exist_ok=True)
        drawn: list[Path] = []
        try:
            for picture in iter_pdf_pages(
                source, folder, max_pages=MAX_PAGES, cancel_requested=cancel_requested
            ):
                drawn.append(picture)
        except PdfRenderCancelled:
            pass  # keep what was drawn; the caller's stop says the rest
        except (PdfRasterError, OSError, ValueError) as problem:
            raise ValueError(f"{source.name} could not be opened as a PDF: {problem}") from problem
        texts = _pdf_texts(source, len(drawn))
        for number, (picture, text) in enumerate(zip(drawn, texts, strict=True), 1):
            pages.append(Incoming(picture, f"{source.name}, page {number}", text))
    return pages


def _pdf_texts(source: Path, count: int) -> list[str]:
    """Each page's own text, or "" where it has none worth using."""
    try:
        import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        return [""] * count
    texts = []
    document = pdfium.PdfDocument(str(source))
    try:
        for index in range(count):
            page = document[index]
            textpage = page.get_textpage()
            text = str(textpage.get_text_range()).replace("\r\n", "\n").strip()
            textpage.close()
            page.close()
            texts.append(text if len(text) >= PDF_TEXT_ENOUGH else "")
    finally:
        document.close()
    return texts


def _check_open_picture(image: Image.Image) -> None:
    """Raise ValueError, in words, unless this open picture can become a page."""
    if image.format == PHONE_JPEG:
        image.seek(0)
    elif image.format not in PICTURE_FORMATS or getattr(image, "n_frames", 1) != 1:
        raise ValueError("Choose a single picture: PNG, JPEG, HEIC, BMP, TIFF or WebP.")
    if image.width * image.height > 40_000_000:
        raise ValueError("Page exceeds 40 million pixels.")


def check_picture(source: Path) -> None:
    """Raise ValueError, in words, unless *source* can become a page.

    The same rules :func:`import_image` applies, without making the page, so a
    sender can be told at once (Receive from phone answers the phone with it).
    """
    if source.stat().st_size > MAX_IMAGE:
        raise ValueError("Source exceeds the per-page size limit.")
    _allow_heic()
    try:
        with Image.open(source) as image:
            _check_open_picture(image)
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError("This picture could not be read.") from error


def import_image(source: Path, target: Path, remaining: int) -> str:
    if source.stat().st_size > MAX_IMAGE:
        raise ValueError("Source exceeds the per-page size limit.")
    _allow_heic()
    with Image.open(source) as image:
        _check_open_picture(image)
        image.load()
        evidence = []
        if image.getexif().get(274, 1) in range(2, 9):
            evidence.append("Source orientation tag applied. Check reading direction.")
        with image.convert("RGB") as rgb:
            if rgb.getcolors(maxcolors=1) is not None:
                evidence.append("Uniform pixel values; page may be blank.")
        with atomic_output(target, require_nonempty=True) as temporary:
            if image.format == "PNG" and image.getexif().get(274, 1) == 1:
                shutil.copyfile(source, temporary)
            else:
                ImageOps.exif_transpose(image).convert("RGB").save(temporary, format="PNG")
            size = temporary.stat().st_size
            if size > min(remaining, MAX_IMAGE):
                raise ValueError("Page exceeds the remaining document size limit.")
    return " ".join(evidence)


def needs_ocr(page: ScanPage) -> bool:
    return bool(page.problem) or not page.attempted


def _recognition_state(page: ScanPage) -> str:
    if page.problem:
        return "Needs attention. " + page.problem
    if not page.attempted:
        return "Waiting for OCR."
    text = page.candidate if page.candidate is not None else page.original
    count = len(text.split())
    if count == 0:
        return "Needs attention. OCR returned no words."
    if count < 5:
        return f"Needs attention. Sparse OCR: {count} words. Check reading orientation."
    return f"Ready. {count} recognized words."


def review_state(page: ScanPage) -> str:
    state = _recognition_state(page)
    if page.import_evidence:
        reason = state.removeprefix("Ready. ").removeprefix("Needs attention. ")
        return f"Needs attention. {page.import_evidence} {reason}"
    return state
