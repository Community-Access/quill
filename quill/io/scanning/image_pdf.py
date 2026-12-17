"""An images-only PDF: each page's picture, one per page, and no text at all.

What a person asks for to send a signed form or a photo exactly as it was
scanned. Nothing is read again and nothing is recognised: the PDF holds the
working picture of each page (turned the way the page is turned in Scan) and
the document's title.

Three decisions, each made per page:

* **Page size.** A picture becomes a page at its own resolution, so a letter
  scanned at 300 dots per inch is a letter-sized page. The resolution comes from
  what Scan asked the scanner for, then from the picture file itself; a file
  with no believable resolution (a phone photo says 72) is fitted to a letter
  page instead of becoming a poster.
* **Colour.** Kept as it was: a greyscale scan stays grey, a colour photo stays
  colour, a black-and-white page stays one bit a pixel.
* **Compression.** A JPEG that needs no turning goes in byte for byte, so it is
  not compressed twice. A picture with few colours (text, line art, a form) is
  compressed losslessly; anything else (a greyscale scan, a photo) as a JPEG at
  quality 85, which is what scanners themselves write.

The pictures are only ever read. The PDF is written to a temporary file beside
the target, checked, and only then published, so a failed or cancelled export
leaves no half-written file and never touches a file it was not told to replace.
"""

from __future__ import annotations

import io
import os
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event

from PIL import Image

from quill.io.picture_clean_copy import publish_new_file
from quill.io.scanning.working_page import working_image

#: A resolution outside this range is not believed: 72 and 96 are what cameras
#: and screenshots write, not how big the paper was.
TRUSTED_DPI = (100.0, 1200.0)
#: Where a picture with no believable resolution is fitted: a US letter page.
LETTER_INCHES = (8.5, 11.0)
#: The smallest resolution a fitted picture gets, so a small picture stays small.
FLOOR_DPI = 72.0
#: PDF viewers refuse pages over 200 inches (14,400 points) on a side.
MAX_INCHES = 200.0
#: The whole PDF, as a sanity limit (the searchable PDF uses 128 MB).
MAX_BYTES = 512 * 1024 * 1024
JPEG_QUALITY = 85
#: The EXIF orientation tag: a JPEG that asks to be shown turned is re-encoded.
_ORIENTATION = 274
CANCELLED = "Saving was cancelled."


@dataclass(frozen=True, slots=True)
class ImagePage:
    """One page to export: its picture, its quarter turns and the DPI Scan asked for."""

    source: Path
    turns: int = 0
    dpi: int = 0  # 0 when Scan did not ask a scanner for it (a file, camera, reopened session)


def page_dpi(size: tuple[int, int], file_dpi: object, asked_dpi: int) -> float:
    """The resolution a picture of *size* pixels is placed at."""
    low, high = TRUSTED_DPI
    if low <= asked_dpi <= high:
        dpi = float(asked_dpi)
    else:
        dpi = _file_dpi(file_dpi)
        if not low <= dpi <= high:
            width, height = size
            box = LETTER_INCHES if width <= height else LETTER_INCHES[::-1]
            dpi = max(width / box[0], height / box[1], FLOOR_DPI)
    # Never a page larger than a viewer will show.
    return max(dpi, max(size) / MAX_INCHES)


def _file_dpi(value: object) -> float:
    try:
        x = float(value[0])  # type: ignore[index]
    except (TypeError, ValueError, IndexError, KeyError):
        return 0.0
    # A PNG keeps dots per metre, so 150 reads back as 149.9994: whole dots per inch.
    return float(round(x)) if x == x else 0.0  # NaN is no resolution


@dataclass(frozen=True, slots=True)
class EncodedPicture:
    width: int
    height: int
    colour_space: str  # /DeviceGray or /DeviceRGB
    bits: int
    filter: str  # /DCTDecode or /FlateDecode
    data: bytes


def _flat(image: Image.Image) -> Image.Image:
    """The picture in a mode a PDF holds plainly: 1, L or RGB, on white."""
    if image.mode in ("1", "L", "RGB"):
        return image
    if image.mode == "P":
        image = image.convert("RGBA")
    if image.mode in ("RGBA", "LA", "PA"):
        rgba = image.convert("RGBA")
        white = Image.new("RGB", rgba.size, "white")
        white.paste(rgba, mask=rgba.getchannel("A"))
        greys = rgba.convert("RGB")
        if greys.convert("L").convert("RGB").tobytes() == greys.tobytes():
            return white.convert("L")
        return white
    if image.mode in ("I", "I;16", "I;16B", "I;16L", "F"):
        return image.convert("L")
    return image.convert("RGB")  # CMYK, YCbCr, LAB, HSV


def encode_picture(path: Path, turned: bool) -> EncodedPicture:
    """Read *path* and choose how it goes into the PDF (see the module docstring)."""
    with Image.open(path) as opened:
        if opened.width * opened.height > 40_000_000:
            raise ValueError("A page picture is too large to export. Export fewer pages.")
        if (
            not turned
            and opened.format == "JPEG"
            and opened.mode in ("L", "RGB")
            and getattr(opened, "n_frames", 1) == 1
            and opened.getexif().get(_ORIENTATION, 1) == 1
        ):
            # Already a JPEG: in byte for byte, never compressed a second time.
            return EncodedPicture(
                opened.width,
                opened.height,
                "/DeviceGray" if opened.mode == "L" else "/DeviceRGB",
                8,
                "/DCTDecode",
                path.read_bytes(),
            )
        opened.load()
        image = _flat(opened)
        if image is opened:  # closing the file would free the pixels with it
            image = opened.copy()
    if image.mode == "RGB" and image.convert("L").convert("RGB").tobytes() == image.tobytes():
        image = image.convert("L")  # a grey page that was saved as colour stays grey
    width, height = image.size
    space = "/DeviceRGB" if image.mode == "RGB" else "/DeviceGray"
    if image.mode == "1" or image.getcolors(256) is not None:
        # One bit a pixel (rows padded to a byte, 1 is white, as PDF means it too),
        # or few colours: text, a form, line art. Lossless, and small anyway.
        bits = 1 if image.mode == "1" else 8
        packed = zlib.compress(image.tobytes())
        return EncodedPicture(width, height, space, bits, "/FlateDecode", packed)
    output = io.BytesIO()
    image.save(output, "JPEG", quality=JPEG_QUALITY, optimize=True)
    return EncodedPicture(width, height, space, 8, "/DCTDecode", output.getvalue())


def _resolution(path: Path) -> object:
    with Image.open(path) as image:
        return image.info.get("dpi")


def export_image_pdf(
    pages: Sequence[ImagePage],
    target: Path,
    stop: Event,
    *,
    title: str = "",
    overwrite: bool = False,
) -> int:
    """Publish an images-only PDF of *pages* at *target*; return the page count.

    *overwrite* replaces an existing file the person agreed to replace; without
    it, a file that appears at *target* meanwhile stops the save.
    """
    from pypdf import PdfReader, PdfWriter  # type: ignore[import-not-found,unused-ignore]
    from pypdf.generic import (  # type: ignore[import-not-found,unused-ignore]
        BooleanObject,
        DecodedStreamObject,
        DictionaryObject,
        NameObject,
        NumberObject,
    )

    if not pages or target.suffix.lower() != ".pdf":
        raise ValueError("Choose pages and a file name ending in .pdf.")
    if target.exists() and not overwrite:
        raise FileExistsError("Choose a new filename. The destination already exists.")
    writer = PdfWriter()
    total = 0
    for page in pages:
        if stop.is_set():
            raise ValueError(CANCELLED)
        file_dpi = _resolution(page.source)
        with working_image(page.source, page.turns) as oriented:
            picture = encode_picture(oriented, turned=bool(page.turns))
        total += len(picture.data)
        if total > MAX_BYTES:
            raise ValueError("The PDF would be too large. Export fewer pages.")
        dpi = page_dpi((picture.width, picture.height), file_dpi, page.dpi)
        width_pt = picture.width * 72.0 / dpi
        height_pt = picture.height * 72.0 / dpi
        blank = writer.add_blank_page(width=width_pt, height=height_pt)
        image = DecodedStreamObject()
        image.set_data(picture.data)
        image.update({
            NameObject("/Type"): NameObject("/XObject"),
            NameObject("/Subtype"): NameObject("/Image"),
            NameObject("/Width"): NumberObject(picture.width),
            NameObject("/Height"): NumberObject(picture.height),
            NameObject("/ColorSpace"): NameObject(picture.colour_space),
            NameObject("/BitsPerComponent"): NumberObject(picture.bits),
            NameObject("/Filter"): NameObject(picture.filter),
        })
        content = DecodedStreamObject()
        content.set_data(f"q {width_pt:.4f} 0 0 {height_pt:.4f} 0 0 cm /Page Do Q".encode("ascii"))
        blank[NameObject("/Resources")] = DictionaryObject({
            NameObject("/XObject"): DictionaryObject({
                NameObject("/Page"): writer._add_object(image)
            })
        })
        blank[NameObject("/Contents")] = writer._add_object(content)
    now = datetime.now(UTC).strftime("D:%Y%m%d%H%M%SZ")
    writer.add_metadata({
        "/Title": title or target.stem,
        "/Creator": "QUILL Scan",
        "/Producer": "QUILL Scan",
        "/CreationDate": now,
        "/ModDate": now,
    })
    # A viewer's title bar (and so a screen reader) says the title, not the file name.
    writer._root_object[NameObject("/ViewerPreferences")] = DictionaryObject({
        NameObject("/DisplayDocTitle"): BooleanObject(True)
    })
    if stop.is_set():
        raise ValueError(CANCELLED)
    with NamedTemporaryFile(dir=target.parent, suffix=".pdf", delete=False) as temporary:
        staged = Path(temporary.name)
    try:
        writer.write(staged)
        with staged.open("rb") as stream:
            check = PdfReader(stream, strict=True)
            if len(check.pages) != len(pages) or any(
                len(p.images) != 1 or p.extract_text().strip() for p in check.pages
            ):
                raise ValueError("The PDF failed its check after writing. Nothing was saved.")
        if stop.is_set():
            raise ValueError(CANCELLED)
        if overwrite:
            os.replace(staged, target)
        else:
            publish_new_file(staged, target)
    finally:
        staged.unlink(missing_ok=True)
    return len(pages)
