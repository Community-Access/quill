"""A picture that carries its own description (qs.md Part 6, items 6 to 8).

Saved PNG or JPEG copies hold the description and read text where other apps
look for them:

- **File Explorer's Title and Comments**: EXIF XPTitle and XPComment in a JPEG,
  and the same words as PNG text chunks;
- **IPTC accessibility fields** that photo apps read: XMP
  ``Iptc4xmpCore:AltTextAccessibility`` (the description, shortened at a whole
  sentence past 250 characters) and ``ExtDescrAccessibility`` (the description
  and the read text), with ``dc:title``, ``dc:description`` and a note that
  QUILL Scan saved it beside them.

The words go in through the family's one writer
(:func:`quill.io.picture_metadata.with_words`), the same one QUILL Studio's
Save Described Copies and the safe copies use. Nothing is ever cut: words too
long for a JPEG's description fields are refused with a sentence that says to
save a PNG instead.

The rule from qs.md Part 6, item 8: **your own pictures are never changed.**
Only a new file is written, never the page's original or a picture you added,
and ``save_described`` refuses a target that is the source.

wx-free; Pillow only.
"""

from __future__ import annotations

import html
import io
from datetime import datetime
from pathlib import Path

from PIL import Image

from quill.core.atomic_io import atomic_output
from quill.core.error_codes import CodedError
from quill.io.picture_metadata import with_words
from quill.io.picture_xmp import DescribedCopyError, Provenance, picture_words
from quill.io.scanning.working_page import working_image

#: EXIF tags Windows reads for Title, Comments and the classic description.
XP_TITLE = 0x9C9B
XP_COMMENT = 0x9C9C
IMAGE_DESCRIPTION = 0x010E


class OriginalProtectedError(CodedError):
    """The chosen file is the picture being described; Scan never overwrites it."""

    code = "QUILL-IO-SCAN-ORIGINAL-PROTECTED"


def described_name(number: int, summary_words: str, moment: datetime, suffix: str) -> str:
    """ "Page 3, Consumers Energy letter 2026-12-07 14.05.png"."""
    what = f", {summary_words}" if summary_words else ""
    return f"Page {number}{what} {moment:%Y-%m-%d %H.%M}{suffix}"


def save_described(
    source: Path,
    turns: int,
    target: Path,
    *,
    title: str,
    description: str,
    text: str = "",
    protected: tuple[Path, ...] = (),
) -> None:
    """Write the working picture to *target* with the description inside it.

    PNG or JPEG by *target*'s suffix. Raises OriginalProtectedError when
    *target* is *source* or any of *protected*, and DescribedCopyError (a
    sentence) when the words do not fit a JPEG.
    """
    resolved = target.resolve()
    if any(resolved == Path(p).resolve() for p in (source, *protected)):
        raise OriginalProtectedError(
            "That is the original picture, which Scan never changes. Choose a new file name."
        )
    jpeg = target.suffix.lower() in (".jpg", ".jpeg")
    with working_image(source, turns) as working, Image.open(working) as picture:
        encoded = io.BytesIO()
        if jpeg:
            picture.convert("RGB").save(encoded, "JPEG", quality=92)
        else:
            picture.save(encoded, "PNG")
    data = encoded.getvalue()
    if description.strip() or text.strip():
        extended = f"{description.strip()}\n\n{text.strip()}".strip() if text.strip() else ""
        words = picture_words(
            description or text,
            extended=extended,
            title=title,
            provenance=Provenance(app="QUILL Scan"),
        )
        try:
            data = with_words(data, words)
        except DescribedCopyError as error:
            raise DescribedCopyError(
                "The description and read text are too long for a JPEG picture. Save it as a "
                "PNG picture, which has room for them; nothing was cut."
            ) from error
    with atomic_output(target, require_nonempty=True) as temp:
        temp.write_bytes(data)


def clipboard_html(picture: Path, description: str, text: str) -> str:
    """HTML for the clipboard: the picture with its alt text, then the words.

    Word and mail apps paste the picture with its description as alt text; the
    read text follows as paragraphs.
    """
    alt = html.escape(description, quote=True)
    paragraphs = "".join(
        f"<p>{html.escape(part)}</p>" for part in text.split("\n\n") if part.strip()
    )
    return f'<img src="{picture.resolve().as_uri()}" alt="{alt}">{paragraphs}'


def clipboard_text(description: str, text: str) -> str:
    parts = [f"Picture: {description}" if description else "", text.strip()]
    return "\n\n".join(part for part in parts if part)


__all__ = [
    "DescribedCopyError",
    "OriginalProtectedError",
    "clipboard_html",
    "clipboard_text",
    "described_name",
    "save_described",
]
