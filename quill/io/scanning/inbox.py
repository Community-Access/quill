"""Local still-image ingestion and evidence for the batch review list."""

import copy
import io
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import cast
from uuid import uuid4

from PIL import Image, ImageOps

from quill.core.atomic_io import atomic_output
from quill.core.error_codes import CodedError
from quill.io.scanning.attempts import ScanRecognition
from quill.io.scanning.document import ScanPage
from quill.io.scanning.geometry import ImageGeometry
from quill.io.scanning.kurzweil import KES_SUFFIX, KesFile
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
TEXT_SUFFIXES = (".txt", ".text", ".md", ".markdown")
SESSION_SUFFIX = ".qscan"
#: A page with this much text of its own in a PDF is not read again.
PDF_TEXT_ENOUGH = 40
#: The most pixels a page's picture may have (import_image refuses more).
MAX_PIXELS = 40_000_000
MAX_IMAGE_FRAMES = 2_000
#: Letter paper, in inches: the blank picture of a Kurzweil page with no scan.
LETTER = (8.5, 11)


def _allow_heic() -> None:
    """Let Pillow open iPhone pictures, when pillow-heif is installed."""
    try:
        import pillow_heif  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        return
    pillow_heif.register_heif_opener()


def accepted(path: Path) -> bool:
    return path.suffix.lower() in (
        *PICTURE_SUFFIXES,
        PDF_SUFFIX,
        KES_SUFFIX,
        *TEXT_SUFFIXES,
        SESSION_SUFFIX,
    )


@dataclass(frozen=True)
class Incoming:
    """One page on its way in: a picture, and the text its file already had.

    *taken_from* names that file ("the PDF", "the Kurzweil 1000 document"):
    when it is set, *text* is the page's reading, even empty, and the page is
    not read again. *notes* are what Scan did that the person should know.
    """

    picture: Path
    name: str
    text: str = ""
    taken_from: str = ""
    notes: tuple[str, ...] = ()
    page: ScanPage | None = None


class PdfPasswordNeeded(CodedError, ValueError):
    code = "QUILL-IO-SCAN-PDF-PASSWORD"

    def __init__(self, path: Path):
        self.path = Path(path)
        super().__init__(f"{self.path.name} needs a password before its pages can be imported.")


def _folder_part(source: Path) -> str:
    """The start of *source*'s name, safe as the end of a Windows folder name.

    Windows drops a trailing space or dot from a folder it creates, so a name
    cut to "The Weekly Avocet - " made a folder whose path Scan could then not
    find, and the PDF "could not be opened" (2026-12-27).
    """
    return source.stem[:20].rstrip(" .") or "file"


def expand(
    sources: list[Path],
    work_dir: Path,
    cancel_requested: Callable[[], bool] | None = None,
    pdf_passwords: dict[str, str] | None = None,
) -> list[Incoming]:
    """Pictures as they are; each PDF page drawn as a picture, with its own text;
    each Kurzweil 1000 page as its scan, with the text Kurzweil read.

    Raises ValueError for a PDF or Kurzweil document that cannot be opened,
    naming it -- including one with more pages than a Scan document holds,
    refused before any is drawn.
    When *cancel_requested* answers True the pages drawn so far are returned and
    nothing more is drawn (#3638).
    """
    from quill.io.pdf_raster import PdfRasterError, PdfRenderCancelled, iter_pdf_pages

    pages: list[Incoming] = []
    for source in sources:
        if cancel_requested is not None and cancel_requested():
            break
        suffix = source.suffix.lower()
        if suffix == KES_SUFFIX:
            folder = work_dir / f"kes-{len(pages)}-{_folder_part(source)}"
            folder.mkdir(parents=True, exist_ok=True)
            pages += _kes_pages(source, folder, cancel_requested)
            continue
        if suffix in TEXT_SUFFIXES:
            folder = work_dir / f"text-{len(pages)}-{_folder_part(source)}"
            folder.mkdir(parents=True, exist_ok=True)
            pages += _text_pages(source, folder, cancel_requested)
            continue
        if suffix == SESSION_SUFFIX:
            folder = work_dir / f"session-{len(pages)}-{uuid4().hex}"
            folder.mkdir(parents=True, exist_ok=True)
            pages += _session_pages(source, folder, cancel_requested)
            continue
        if suffix in PICTURE_SUFFIXES:
            pages += _picture_pages(source, work_dir, cancel_requested)
            continue
        if suffix != PDF_SUFFIX:
            pages.append(Incoming(source, source.name))
            continue
        folder = work_dir / f"pdf-{len(pages)}-{_folder_part(source)}"
        folder.mkdir(parents=True, exist_ok=True)
        drawn: list[Path] = []
        try:
            for picture in iter_pdf_pages(
                source,
                folder,
                max_pages=MAX_PAGES,
                cancel_requested=cancel_requested,
                password=(pdf_passwords or {}).get(str(source), ""),
            ):
                drawn.append(picture)
        except PdfRenderCancelled:
            pass  # keep what was drawn; the caller's stop says the rest
        except PdfRasterError as problem:
            if "password-protected" in str(problem).casefold():
                raise PdfPasswordNeeded(source) from problem
            raise ValueError(f"{source.name} could not be opened as a PDF: {problem}") from problem
        except (OSError, ValueError) as problem:
            raise ValueError(f"{source.name} could not be opened as a PDF: {problem}") from problem
        texts = _pdf_texts(
            source,
            len(drawn),
            (pdf_passwords or {}).get(str(source), ""),
        )
        for number, (picture, text) in enumerate(zip(drawn, texts, strict=True), 1):
            name = f"{source.name}, page {number}"
            pages.append(Incoming(picture, name, text, "the PDF" if text else ""))
    return pages


def _picture_pages(
    source: Path,
    work_dir: Path,
    cancel_requested: Callable[[], bool] | None,
) -> list[Incoming]:
    _allow_heic()
    try:
        with Image.open(source) as image:
            frames = getattr(image, "n_frames", 1)
            if image.format == PHONE_JPEG:
                return [Incoming(source, source.name)]
            if frames <= 1:
                return [Incoming(source, source.name)]
            if frames > MAX_IMAGE_FRAMES:
                raise ValueError(f"{source.name} has more than {MAX_IMAGE_FRAMES} image pages.")
            folder = work_dir / f"frames-{uuid4().hex}"
            folder.mkdir(parents=True, exist_ok=True)
            incoming = []
            for index in range(frames):
                if cancel_requested is not None and cancel_requested():
                    break
                image.seek(index)
                if image.width * image.height > MAX_PIXELS:
                    raise ValueError(
                        f"{source.name}, frame {index + 1}, exceeds 40 million pixels."
                    )
                target = folder / f"page-{index + 1:04d}.png"
                normalized = _normalized_picture(image)
                normalized.save(target, format="PNG")
                incoming.append(
                    Incoming(
                        target,
                        f"{source.name}, image {index + 1}",
                        notes=(f"Image {index + 1} of {frames} from {source.name}.",),
                    )
                )
            return incoming
    except (OSError, Image.DecompressionBombError) as error:
        raise ValueError(f"{source.name} could not be opened as a picture: {error}") from error


def _normalized_picture(image: Image.Image) -> Image.Image:
    """Convert unusual bit depths to a lossless 8-bit image for Scan storage."""
    if image.mode == "1":
        return image.copy()
    if image.mode in ("I;16", "I;16L", "I;16B", "I", "F"):
        highest = image.getextrema()[1]
        numeric = highest if isinstance(highest, (int, float)) else 255
        values = image.convert("I")
        if numeric <= 255:
            return values.convert("L")
        result = Image.new("L", image.size, 255)
        for top in range(image.height):
            row = values.crop((0, top, image.width, top + 1))
            flattened = getattr(row, "get_flattened_data", None)
            pixels = cast(
                Iterable[int | float],
                flattened() if flattened is not None else row.getdata(),
            )
            data = bytes(max(0, min(255, round(value * 255 / numeric))) for value in pixels)
            result.paste(Image.frombytes("L", (image.width, 1), data), (0, top))
        return result
    if image.mode in ("L", "RGB"):
        return image.copy()
    return image.convert("RGBA").convert("RGB") if "A" in image.getbands() else image.convert("RGB")


def _text_pages(
    source: Path,
    folder: Path,
    cancel_requested: Callable[[], bool] | None,
) -> list[Incoming]:
    try:
        if source.stat().st_size > 16 * 1024 * 1024:
            raise ValueError(f"{source.name} is larger than the 16 MiB text-file limit.")
        text = source.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError(f"{source.name} is not valid UTF-8 text.") from error
    except OSError as error:
        raise ValueError(f"{source.name} could not be read: {error}") from error
    chunks = text_pages(text)
    incoming = []
    for index, chunk in enumerate(chunks, start=1):
        if cancel_requested is not None and cancel_requested():
            break
        picture = folder / f"page-{index:04d}.png"
        _blank_picture(picture, 300)
        incoming.append(
            Incoming(
                picture,
                f"{source.name}, page {index}",
                chunk,
                "the text file",
                ("Imported as text; this page has no source image.",),
            )
        )
    return incoming


def text_pages(text: str, size: int = 4000) -> list[str]:
    """Split text near paragraph boundaries without silently dropping content."""
    if not text:
        return [""]
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    pages: list[str] = []
    remaining = normalized
    while len(remaining) > size:
        cut = remaining.rfind("\n\n", 0, size + 1)
        if cut < size // 2:
            cut = remaining.rfind(" ", 0, size + 1)
        if cut <= 0:
            cut = size
        pages.append(remaining[:cut].strip("\n"))
        remaining = remaining[cut:].lstrip()
    pages.append(remaining)
    return pages


def _session_pages(
    source: Path,
    folder: Path,
    cancel_requested: Callable[[], bool] | None,
) -> list[Incoming]:
    from quill.io.scanning.session import read_session

    try:
        pages, _current = read_session(source, folder)
    except (OSError, ValueError) as error:
        raise ValueError(f"{source.name} could not be opened as a QUILL Scan session.") from error
    pair_ids = {pair: uuid4().hex for pair in {page.pair_id for page in pages if page.pair_id}}
    incoming = []
    for index, original in enumerate(pages, start=1):
        if cancel_requested is not None and cancel_requested():
            break
        page = _reidentify_page(copy.deepcopy(original))
        if original.pair_id:
            page.pair_id = pair_ids[original.pair_id]
        page.source_file = ""
        page.connect_job = ""
        page.notes = (*page.notes, f"Imported from QUILL Scan session {source.name}.")
        incoming.append(
            Incoming(
                page.working_source,
                f"{source.name}, page {index}",
                page.corrected,
                "the QUILL Scan session",
                page.notes,
                page,
            )
        )
    return incoming


def _reidentify_page(page: ScanPage) -> ScanPage:
    """Give an imported page fresh image provenance without losing its history."""
    old = page.page_id
    new = uuid4().hex

    def geometry(value: ImageGeometry | None) -> ImageGeometry | None:
        if isinstance(value, ImageGeometry) and value.origin == old:
            return replace(value, origin=new)
        return value

    def recognition(value: ScanRecognition) -> ScanRecognition:
        return replace(value, geometry=geometry(value.geometry))

    page.page_id = new
    page.geometry = geometry(page.geometry)
    page.reading = recognition(page.reading) if page.reading is not None else None
    page.comparison = [recognition(item) for item in page.comparison]
    if page.image_undo is not None:
        undo = page.image_undo
        page.image_undo = replace(
            undo,
            reading=recognition(undo.reading) if undo.reading is not None else None,
            comparison=tuple(recognition(item) for item in undo.comparison),
            geometry=geometry(undo.geometry),
        )
    return page


def _kes_pages(
    source: Path, folder: Path, cancel_requested: Callable[[], bool] | None
) -> list[Incoming]:
    """A Kurzweil 1000 document's pages in its reading order, each written to *folder*.

    Every page comes in, so Scan's page numbers stay in step with Kurzweil's: a
    page whose scan Kurzweil did not keep (typed in Kurzweil), or whose scan or
    streams are damaged, gets a blank letter-size picture and a note saying so.
    """
    from quill.io.scanning.compound_file import CompoundFileError

    try:
        book = KesFile(source)
    except (CompoundFileError, OSError) as problem:
        raise ValueError(
            f"{source.name} is not a Kurzweil 1000 document, or it is damaged."
        ) from problem
    pages: list[Incoming] = []
    with book:
        numbers = book.page_numbers()
        if len(numbers) > MAX_PAGES:
            raise ValueError(
                f"{source.name} has {len(numbers)} pages, and a Scan document holds at most "
                f"{MAX_PAGES}."
            )
        for index, number in enumerate(numbers, 1):
            if cancel_requested is not None and cancel_requested():
                break
            target = folder / f"page-{index:04d}.png"
            pages.append(_kes_page(book, number, target, f"{source.name}, page {index}"))
    return pages


def _kes_page(book: KesFile, number: int, target: Path, name: str) -> Incoming:
    """One Kurzweil page as a picture at *target*, with Kurzweil's text."""
    from quill.io.scanning.compound_file import CompoundFileError
    from quill.io.scanning.kurzweil import read_rtf

    try:
        page = book.page(number)
    except CompoundFileError:
        _blank_picture(target, 300)
        return Incoming(target, name, notes=("Kurzweil's copy of this page could not be read.",))
    notes: list[str] = []
    text, read = "", False
    if page.rtf is not None:
        try:
            text, read = read_rtf(page.rtf).text, True
        except (ValueError, IndexError, OverflowError):
            notes.append("Kurzweil's text for this page could not be read.")
    if page.image is None:
        _blank_picture(target, page.dpi)
        notes.append("Kurzweil kept no picture of this page, so its picture is blank.")
    else:
        try:
            with Image.open(io.BytesIO(page.image)) as opened:
                if opened.width * opened.height > MAX_PIXELS:
                    raise ValueError("too many pixels")
                opened.load()
                # Group 4 black and white becomes grayscale, which every reader takes.
                with opened.convert("L") as gray:
                    gray.save(target, format="PNG", dpi=(page.dpi, page.dpi))
        except (OSError, ValueError, Image.DecompressionBombError):
            _blank_picture(target, page.dpi)
            notes.append("Kurzweil's picture of this page could not be read, so it is blank.")
    taken = "the Kurzweil 1000 document" if read else ""
    return Incoming(target, name, text, taken, tuple(notes))


def _blank_picture(target: Path, dpi: int) -> None:
    """A white letter-size page at *dpi* (300 at most), for a page with no picture."""
    dpi = min(dpi, 300)
    size = (round(LETTER[0] * dpi), round(LETTER[1] * dpi))
    with Image.new("L", size, 255) as blank:
        blank.save(target, format="PNG", dpi=(dpi, dpi))


def _pdf_texts(source: Path, count: int, password: str = "") -> list[str]:
    """Each page's own text, or "" where it has none worth using."""
    try:
        import pypdfium2 as pdfium  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        return [""] * count
    texts = []
    document = pdfium.PdfDocument(str(source), password=password)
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
    if image.width * image.height > MAX_PIXELS:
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
        with _normalized_picture(image) as normalized:
            if normalized.convert("L").getcolors(maxcolors=1) is not None:
                evidence.append("Uniform pixel values; page may be blank.")
            with atomic_output(target, require_nonempty=True) as temporary:
                if (
                    image.format == "PNG"
                    and image.getexif().get(274, 1) == 1
                    and image.mode in ("1", "L", "RGB")
                ):
                    shutil.copyfile(source, temporary)
                else:
                    normalized_oriented = _normalized_picture(ImageOps.exif_transpose(image))
                    normalized_oriented.save(temporary, format="PNG")
                size = temporary.stat().st_size
                if size > min(remaining, MAX_IMAGE):
                    raise ValueError("Page exceeds the remaining document size limit.")
    return " ".join(evidence)


def needs_ocr(page: ScanPage) -> bool:
    return bool(page.problem) or not page.attempted


def _recognition_state(page: ScanPage) -> str:
    if page.text_image_stale:
        return "Needs attention. Text is from a previous image; read this page again."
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
