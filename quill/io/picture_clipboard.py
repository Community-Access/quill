"""What Copy Picture with Description puts on the clipboard (#2280), as bytes.

The idea comes from Kelly Ford's QuickDescribe (``CopyWithDescription.cs``,
MIT): a described picture should arrive in Word, an email or a web editor
*with its description as alternative text*, instead of the person pasting the
picture, pasting the words, and setting the alt text by hand. QUILL writes its
own implementation; nothing here is copied.

This module is the pure half: it decides what each clipboard format holds and
builds the bytes. The Windows clipboard calls are
:mod:`quill.platform.windows.picture_clipboard`, and the chooser is
:mod:`quill.ui.picture_copy`.

The formats, and what pastes where. Checked 2026-12-09 against Word and
Outlook for Microsoft 365 on Windows 11, by pasting through their automation
interfaces (``Selection.Paste``, and the mail editor's ``Range.Paste``) and
reading the pasted picture's ``AlternativeText`` back: HTML and All of These
arrived as one picture whose Alt Text is the description, quotes, ``&``,
``<`` and non-Latin script intact (Word prefers HTML Format over the bitmap
when both are there); a ``file:`` URI in ``src`` worked as well as ``data:``.
Bitmap, PNG and File pasted a picture with no Alt Text, as expected, and
``alt=""`` pasted with empty Alt Text (Word does not tick Decorative from
HTML). Browsers were not driven; Chromium's paste keeps ``data:`` images and
their ``alt`` in rich editors, which is assumed rather than tested here.

* **HTML Format** (CF_HTML): ``<img alt="...">`` with the picture inline as a
  ``data:`` URI. Word and Outlook paste the picture and set its Alt Text from
  ``alt``; web editors keep the attribute. The fragment is pure ASCII --
  every other character is a numeric character reference -- so the header's
  byte offsets are also character offsets, which is what QUILL's own reader
  (:func:`quill.core.html_to_markdown.extract_cf_html_fragment`) indexes.
* **PNG** (the registered ``PNG`` format): the picture with transparency kept.
* **CF_DIB**: the picture as a device-independent bitmap, for Paint and older
  programs; transparency is flattened onto white.
* **CF_UNICODETEXT**: the description as words.
* **CF_HDROP**: a picture *file*, for File Explorer or an email attachment.

A **decorative** picture's alternative text is empty on purpose
(:mod:`quill.core.ai.reviewed_picture_alt`), so it copies as ``alt=""`` --
present and empty, which is what tells a screen reader to skip it -- and with
no description text.

wx-free, strict-typed, network-free; Pillow only.
"""

from __future__ import annotations

import base64
import io
import re
import struct
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.ai.reviewed_picture_alt import is_decorative
from quill.core.error_codes import CodedError

__all__ = [
    "EVERYTHING",
    "FILE",
    "FORMATS",
    "HTML",
    "PNG",
    "TEXT",
    "BITMAP",
    "ClipboardPayload",
    "CopyFormat",
    "NothingToCopyError",
    "alt_text",
    "build_payload",
    "cf_html",
    "copied_sentence",
    "data_uri",
    "dib_bytes",
    "dropfiles",
    "escape_html",
    "format_by_key",
    "picture_fragment",
    "picture_mime",
    "picture_size",
    "png_bytes",
    "safe_file_name",
    "stage_picture",
]

HTML = "html"
BITMAP = "bitmap"
PNG = "png"
TEXT = "text"
FILE = "file"
EVERYTHING = "everything"


@dataclass(frozen=True, slots=True)
class CopyFormat:
    """One choice in the chooser: its key, its label, and what is said once copied."""

    key: str
    label: str
    spoken: str


#: In the chooser's order. HTML is first because it is the one that carries the
#: description into the destination as alternative text.
FORMATS: tuple[CopyFormat, ...] = (
    CopyFormat(
        HTML,
        "Picture with its description as alt text (Word, Outlook, web editors)",
        "the picture with its description as alt text",
    ),
    CopyFormat(BITMAP, "Picture only, as a bitmap (Paint, older programs)", "the picture"),
    CopyFormat(PNG, "Picture only, as PNG (keeps transparency)", "the picture as PNG"),
    CopyFormat(TEXT, "Description only, as text", "the description"),
    CopyFormat(
        FILE,
        "Picture as a file (File Explorer, an email attachment)",
        "the picture as a file",
    ),
    CopyFormat(
        EVERYTHING,
        "All of these at once; each program takes what it understands",
        "the picture and its description in every format",
    ),
)


def format_by_key(key: str) -> CopyFormat:
    """The format called *key*; an unknown key is HTML, the one with the alt text."""
    return next((f for f in FORMATS if f.key == key), FORMATS[0])


# -- words ---------------------------------------------------------------------------- #


def _visible(text: str) -> str:
    """*text* without control or format characters (zero-width, direction marks)."""
    return "".join(
        " " if ch in "\t\r\n\f\v" else ch
        for ch in text
        if ch in "\t\r\n\f\v" or unicodedata.category(ch) not in ("Cc", "Cf")
    )


def alt_text(description: str, purpose: object = "") -> str:
    """The ``alt`` for a picture: one line of its description, or "" when decorative.

    Line breaks become spaces, because alternative text is read as one phrase,
    and invisible characters go. The person's own words are otherwise kept.
    """
    if is_decorative(purpose):
        return ""
    return " ".join(_visible(description or "").split())


#: How much read text stands in as alt text: a phrase that names the page.
READ_TEXT_ALT_LIMIT = 125


def read_text_alt(read_text: str, purpose: object = "") -> str:
    """The alt for a picture with no description: the opening of its read text.

    Whole sentences up to :data:`READ_TEXT_ALT_LIMIT` characters, never cut
    mid-word, because the full text follows the picture anyway.
    """
    from quill.io.picture_xmp import shorten_at_sentences

    first = alt_text(read_text.strip().split("\n\n", 1)[0], purpose)
    return shorten_at_sentences(first, READ_TEXT_ALT_LIMIT) if first else ""


def _description_text(description: str, purpose: object) -> str:
    """The description as plain text: paragraphs kept, invisible characters gone."""
    if is_decorative(purpose):
        return ""
    lines = (" ".join(_visible(line).split()) for line in (description or "").splitlines())
    text = "\n".join(lines).strip()
    return re.sub(r"\n{3,}", "\n\n", text)


def escape_html(text: str) -> str:
    """*text* safe in HTML text *and* in a quoted attribute, as pure ASCII.

    ``&``, ``<``, ``>``, both quotes and every non-ASCII character become
    character references, so nothing in an alt can close the attribute or the
    tag, and the CF_HTML byte offsets equal the character offsets.
    """
    out: list[str] = []
    for ch in text:
        if ch == "&":
            out.append("&amp;")
        elif ch == "<":
            out.append("&lt;")
        elif ch == ">":
            out.append("&gt;")
        elif ch == '"':
            out.append("&quot;")
        elif ch == "'":
            out.append("&#39;")
        elif ch in "\r\n\t":
            out.append(f"&#{ord(ch)};")
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            continue
        elif ord(ch) > 0x7E:
            out.append(f"&#{ord(ch)};")
        else:
            out.append(ch)
    return "".join(out)


def picture_fragment(
    src: str,
    alt: str,
    *,
    width: int = 0,
    height: int = 0,
    paragraphs: Sequence[str] = (),
) -> str:
    """``<img src alt>``, then paragraphs.

    ``alt`` is always written, empty when there are no words: a *missing* alt
    is read as the picture's address, which for a ``data:`` URI is a page of
    base64 (the family's rule, as in :mod:`quill.core.ai.picture_tag`).
    """
    size = ""
    if width > 0 and height > 0:
        size = f' width="{int(width)}" height="{int(height)}"'
    image = f'<img src="{escape_html(src)}" alt="{escape_html(alt)}"{size}>'
    words = "".join(f"<p>{escape_html(p.strip())}</p>" for p in paragraphs if p.strip())
    return image + words


_HEADER = (
    "Version:0.9\r\n"
    "StartHTML:{0:010d}\r\n"
    "EndHTML:{1:010d}\r\n"
    "StartFragment:{2:010d}\r\n"
    "EndFragment:{3:010d}\r\n"
)
_START_MARK = "<!--StartFragment-->"
_END_MARK = "<!--EndFragment-->"


def cf_html(fragment: str) -> bytes:
    """The Windows ``HTML Format`` payload for *fragment*: header, document, offsets.

    The four offsets count bytes from the start of the payload: StartHTML to the
    document, StartFragment to just after ``<!--StartFragment-->``, EndFragment
    to ``<!--EndFragment-->``, EndHTML to the end. Each is ten digits, so the
    header's length never depends on the numbers in it. UTF-8, no terminator
    (the clipboard writer adds the one NUL Windows expects).
    """
    before = f'<html><head><meta charset="utf-8"></head><body>{_START_MARK}'.encode()
    body = fragment.encode("utf-8")
    after = f"{_END_MARK}</body></html>".encode()
    header_length = len(_HEADER.format(0, 0, 0, 0).encode("ascii"))
    start_html = header_length
    start_fragment = start_html + len(before)
    end_fragment = start_fragment + len(body)
    end_html = end_fragment + len(after)
    header = _HEADER.format(start_html, end_html, start_fragment, end_fragment)
    return header.encode("ascii") + before + body + after


# -- pictures ------------------------------------------------------------------------- #

_SIGNATURES: tuple[tuple[bytes, str], ...] = (
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"GIF87a", "image/gif"),
    (b"GIF89a", "image/gif"),
    (b"BM", "image/bmp"),
)


def picture_mime(data: bytes) -> str:
    """The picture's media type from its first bytes, or "" when it is not known."""
    for signature, mime in _SIGNATURES:
        if data.startswith(signature):
            return mime
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return ""


def data_uri(data: bytes, mime: str) -> str:
    """``data:<mime>;base64,...`` -- the picture inside the HTML, needing no file."""
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def png_bytes(data: bytes) -> bytes:
    """*data* as PNG: unchanged when it already is one, converted otherwise."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return data
    from PIL import Image

    with Image.open(io.BytesIO(data)) as picture:
        picture.load()
        mode = "RGBA" if "A" in picture.getbands() or "transparency" in picture.info else "RGB"
        out = io.BytesIO()
        picture.convert(mode).save(out, "PNG")
    return out.getvalue()


def picture_size(data: bytes) -> tuple[int, int]:
    """Width and height in pixels, or (0, 0) when the picture cannot be read."""
    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as picture:
            return int(picture.width), int(picture.height)
    except (OSError, ValueError):
        return 0, 0


def dib_bytes(data: bytes) -> bytes:
    """*data* as CF_DIB: a BITMAPINFOHEADER and bottom-up 24-bit pixels.

    Transparency is flattened onto white, as Paint would show it. Pillow's BMP
    writer is a BITMAPFILEHEADER (14 bytes) followed by exactly a CF_DIB.
    """
    from PIL import Image

    with Image.open(io.BytesIO(data)) as picture:
        picture.load()
        rgba = picture.convert("RGBA")
    flat = Image.new("RGB", rgba.size, "white")
    flat.paste(rgba, mask=rgba.getchannel("A"))
    out = io.BytesIO()
    flat.save(out, "BMP")
    return out.getvalue()[14:]


def dropfiles(paths: Sequence[Path]) -> bytes:
    """CF_HDROP: a DROPFILES header, then each path in UTF-16, double-NUL ended.

    DROPFILES is ``pFiles`` (offset of the list, 20), a POINT (0, 0), ``fNC``
    (0) and ``fWide`` (1, the paths are wide characters).
    """
    header = struct.pack("<IiiII", 20, 0, 0, 0, 1)
    names = "".join(f"{Path(p)}\0" for p in paths) + "\0"
    return header + names.encode("utf-16-le")


# -- the payload ---------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ClipboardPayload:
    """Everything one copy puts on the clipboard; None (or empty) is not written."""

    text: str | None = None
    html: bytes | None = None
    png: bytes | None = None
    dib: bytes | None = None
    files: tuple[Path, ...] = ()

    @property
    def formats(self) -> tuple[str, ...]:
        """The formats this payload writes, by this module's names, for tests and logs."""
        named = (
            (HTML, self.html),
            (PNG, self.png),
            (BITMAP, self.dib),
            (TEXT, self.text),
            (FILE, self.files),
        )
        return tuple(name for name, value in named if value)


class NothingToCopyError(CodedError):
    """The chosen format has nothing in it (the description of a decorative picture).

    ``args[0]`` is the sentence to say."""

    code = "QUILL-IO-PICTURE-COPY-EMPTY"


def build_payload(
    key: str,
    picture: bytes,
    description: str,
    *,
    purpose: object = "",
    file: Path | None = None,
    paragraphs: Sequence[str] = (),
) -> ClipboardPayload:
    """The clipboard contents for format *key* of *picture* described by *description*.

    *file* is the picture file for the File format (and for Everything); it must
    already exist. *paragraphs* follow the picture in the HTML (Scan's read
    text). Raises :class:`NothingToCopyError` when the choice holds nothing: the
    description of a decorative picture, or a file that was not given.
    """
    words = _description_text(description, purpose)
    text_after = "\n\n".join(p.strip() for p in paragraphs if p.strip())
    plain = "\n\n".join(part for part in (words, text_after) if part)
    if key == TEXT:
        if not plain:
            raise NothingToCopyError(
                "This picture is marked Decorative, so it has no description to copy."
                if is_decorative(purpose)
                else "This picture has no description to copy yet."
            )
        return ClipboardPayload(text=plain)
    if key == FILE:
        if file is None:
            raise NothingToCopyError("There is no picture file to copy.")
        return ClipboardPayload(files=(file,))
    png = png_bytes(picture)
    if key == PNG:
        return ClipboardPayload(png=png)
    if key == BITMAP:
        return ClipboardPayload(dib=dib_bytes(png))
    width, height = picture_size(png)
    # Not described yet: the words read from it are the best alt it has, which
    # is what a page of text is (Scan's read text, final testing 2026-12-09).
    # Only their opening, though: the whole text follows the picture as
    # paragraphs, and an alt holding all of it read the page twice over.
    alt = alt_text(description, purpose) or read_text_alt(text_after, purpose)
    fragment = picture_fragment(
        data_uri(png, "image/png"),
        alt,
        width=width,
        height=height,
        paragraphs=paragraphs,
    )
    if key == EVERYTHING:
        return ClipboardPayload(
            text=plain or None,
            html=cf_html(fragment),
            png=png,
            dib=dib_bytes(png),
            files=(file,) if file is not None else (),
        )
    return ClipboardPayload(text=plain or None, html=cf_html(fragment))


#: Copies older than this are removed the next time a picture is staged.
STAGED_KEEP_SECONDS = 24 * 60 * 60

#: Characters Windows refuses in a file name.
_UNSAFE_NAME = frozenset('<>:"/\\|?*')


def safe_file_name(name: str) -> str:
    kept = _visible(name)
    cleaned = "".join(" " if ch in _UNSAFE_NAME else ch for ch in kept).strip(" .")
    return " ".join(cleaned.split())[:80] or "picture"


def stage_picture(
    data: bytes,
    name: str,
    folder: Path,
    *,
    now: float | None = None,
    words: str = "",
    purpose: object = "",
) -> Path:
    """Write *data* as ``<name>.png`` in a new folder under *folder*, for the File format.

    The clipboard holds only a file's path, so the file must outlive the copy;
    each copy gets a folder of its own (two pictures may share a name), and
    copies older than a day are tidied away here. Never the original picture.

    *words* go inside the file -- title *name*, description *words* -- as
    Save Described Picture writes them, so File Explorer's Title and Comments
    say what the picture shows wherever it is pasted. Every way of copying a
    picture as a file used to differ here: QUILL Scan's main window put the
    words in, its Alternative text window did not (final testing, 2026-12-09).
    A decorative picture gets none.
    """
    import shutil
    import time
    import uuid

    moment = time.time() if now is None else now
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.iterdir():
        try:
            if old.is_dir() and moment - old.stat().st_mtime > STAGED_KEEP_SECONDS:
                shutil.rmtree(old, ignore_errors=True)
        except OSError:
            continue
    home = folder / uuid.uuid4().hex[:12]
    home.mkdir()
    target = home / f"{safe_file_name(name)}.png"
    encoded = png_bytes(data)
    if words.strip() and not is_decorative(purpose):
        from quill.io.picture_metadata import with_words
        from quill.io.picture_xmp import DescribedCopyError, picture_words

        try:
            encoded = with_words(encoded, picture_words(words.strip(), title=name))
        except DescribedCopyError:
            pass  # the picture still copies; its alt text travels in the HTML
    target.write_bytes(encoded)
    return target


def copied_sentence(
    key: str, description: str, purpose: object = "", *, read_text: str = ""
) -> str:
    """What is said once, after the copy: which format went on the clipboard.

    A picture with no *description* yet is said to have no alt text, so nobody
    believes it arrived described -- unless it has *read_text*, which then is
    its alt text, and the sentence says so."""
    spoken = format_by_key(key).spoken
    if key in (HTML, EVERYTHING):
        if is_decorative(purpose):
            return "Copied the picture, marked decorative, with empty alt text."
        if not alt_text(description):
            if alt_text(read_text):
                return (
                    "Copied the picture with the start of its read text as alt text, and the "
                    "text after it: it has no description yet."
                )
            return "Copied the picture with no alt text: it has no description yet."
    return f"Copied {spoken}."
