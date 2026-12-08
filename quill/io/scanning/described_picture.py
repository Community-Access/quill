"""A picture that carries its own description (qs.md Part 6, items 6 to 8).

Saved PNG or JPEG copies hold the description and read text where other apps
look for them:

- **File Explorer's Title and Comments**: EXIF XPTitle and XPComment in a JPEG,
  and the same words as PNG text chunks;
- **IPTC accessibility fields** that photo apps read: XMP
  ``Iptc4xmpCore:AltTextAccessibility`` and ``ExtDescrAccessibility``, with
  ``dc:title`` and ``dc:description`` beside them.

The rule from qs.md Part 6, item 8: **your own pictures are never changed.**
Only a new file is written, never the page's original or a picture you added,
and ``save_described`` refuses a target that is the source.

wx-free; Pillow only.
"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from PIL import Image, PngImagePlugin

from quill.core.atomic_io import atomic_output
from quill.core.error_codes import CodedError
from quill.io.scanning.working_page import working_image

#: EXIF tags Windows reads for Title, Comments and the classic description.
XP_TITLE = 0x9C9B
XP_COMMENT = 0x9C9C
IMAGE_DESCRIPTION = 0x010E
#: The longest description kept in the file's fields.
MAX_FIELD = 8_000


class OriginalProtectedError(CodedError):
    """The chosen file is the picture being described; Scan never overwrites it."""

    code = "QUILL-IO-SCAN-ORIGINAL-PROTECTED"


def described_name(number: int, summary_words: str, moment: datetime, suffix: str) -> str:
    """ "Page 3, Consumers Energy letter 2026-12-07 14.05.png"."""
    what = f", {summary_words}" if summary_words else ""
    return f"Page {number}{what} {moment:%Y-%m-%d %H.%M}{suffix}"


def _xmp(title: str, description: str, text: str) -> bytes:
    def alt(tag: str, value: str) -> str:
        return (
            f'<{tag}><rdf:Alt><rdf:li xml:lang="x-default">{html.escape(value)}</rdf:li>'
            f"</rdf:Alt></{tag}>"
        )

    extended = f"{description}\n\n{text}".strip() if text else description
    body = (
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:Iptc4xmpCore="http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/">'
        + alt("dc:title", title)
        + alt("dc:description", description)
        + alt("Iptc4xmpCore:AltTextAccessibility", description)
        + alt("Iptc4xmpCore:ExtDescrAccessibility", extended)
        + "</rdf:Description></rdf:RDF></x:xmpmeta>"
    )
    return body.encode("utf-8")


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
    *target* is *source* or any of *protected*.
    """
    resolved = target.resolve()
    if any(resolved == Path(p).resolve() for p in (source, *protected)):
        raise OriginalProtectedError(
            "That is the original picture, which Scan never changes. Choose a new file name."
        )
    description = description[:MAX_FIELD]
    text = text[:MAX_FIELD]
    comment = f"{description}\n\n{text}".strip()
    xmp = _xmp(title, description, text)
    jpeg = target.suffix.lower() in (".jpg", ".jpeg")
    with working_image(source, turns) as working, Image.open(working) as picture:
        with atomic_output(target, require_nonempty=True) as temp:
            if jpeg:
                exif = Image.Exif()
                exif[XP_TITLE] = title.encode("utf-16-le") + b"\0\0"
                exif[XP_COMMENT] = comment.encode("utf-16-le") + b"\0\0"
                exif[IMAGE_DESCRIPTION] = description
                picture.convert("RGB").save(temp, "JPEG", quality=92, exif=exif, xmp=xmp)
            else:
                info = PngImagePlugin.PngInfo()
                info.add_itxt("Title", title)
                info.add_itxt("Description", description)
                info.add_itxt("Comment", comment)
                info.add_itxt("XML:com.adobe.xmp", xmp.decode("utf-8"))
                picture.save(temp, "PNG", pnginfo=info)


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
    "OriginalProtectedError",
    "clipboard_html",
    "clipboard_text",
    "described_name",
    "save_described",
]
