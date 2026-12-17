"""Read back the description a picture file already carries.

The other half of :mod:`quill.io.picture_metadata`: QUILL Studio's Describe a
Folder notes what a picture already says about itself, Save Described Copies
asks before replacing words QUILL did not write, and QUILL Scan offers a
picture's own alternative text as its page's. :func:`read_description` looks,
in this order, at the XMP packet (``Iptc4xmpCore:AltTextAccessibility`` and
``ExtDescrAccessibility``, ``dc:description``, ``dc:title`` and QUILL's
provenance), then at EXIF ``XPComment`` and ``ImageDescription``, then at a
PNG's ``Description`` text -- JPEG, PNG, TIFF and WebP, and HEIC when
pillow-heif is installed. The format-by-field matrix is in
:mod:`quill.io.picture_metadata`.

Only the file's headers are read: no picture is decoded, so a very large or
animated file costs no more than a small one. A file that cannot be read gives
None, never an exception, because "nothing there" is the honest answer.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.io.picture_containers import webp_xmp
from quill.io.picture_xmp import PictureWords, Provenance, read_xmp_fields, shorten_at_sentences

__all__ = ["FoundDescription", "read_description"]

_IMAGE_DESCRIPTION = 0x010E
_XP_COMMENT = 0x9C9C
_XP_TITLE = 0x9C9B
_XMP_TAG = 700
#: The largest header read for a picture's own words.
_MAX_READ = 512 * 1024 * 1024
#: The largest PNG text chunk read; a bigger one is skipped, never loaded.
_MAX_CHUNK = 16 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class FoundDescription:
    """The words a picture file carries, where they were found, and who wrote them."""

    alt: str
    extended: str
    description: str
    title: str
    provenance: Provenance
    fields: tuple[str, ...]

    @property
    def by_quill(self) -> bool:
        """Whether a QUILL app wrote these words (its provenance says so)."""
        return bool(self.provenance.app)

    @property
    def full_text(self) -> str:
        """Everything the file says, longest field first."""
        return self.extended or self.description or self.alt


def _text(value: Any, *, utf16: bool = False) -> str:
    """A tag's text; Windows' XP tags are UTF-16, everything else UTF-8 or str."""
    if isinstance(value, tuple) and all(isinstance(v, int) for v in value):
        value = bytes(value)
    if isinstance(value, bytes):
        encoding = "utf-16-le" if utf16 else "utf-8"
        return value.decode(encoding, "replace").rstrip("\x00").strip()
    return str(value or "").rstrip("\x00").strip()


def _png_text(body: bytes, kind: bytes) -> tuple[str, bytes]:
    """A PNG text chunk's keyword and its (uncompressed) text bytes."""
    keyword, _sep, rest = body.partition(b"\x00")
    if kind == b"tEXt":
        return keyword.decode("latin-1"), rest
    if kind == b"zTXt":
        return keyword.decode("latin-1"), zlib.decompress(rest[1:])
    flag = rest[:1]
    parts = rest[2:].split(b"\x00", 2)  # language tag, translated keyword, text
    text = parts[2] if len(parts) == 3 else b""
    return keyword.decode("latin-1"), zlib.decompress(text) if flag == b"\x01" else text


def _read_png(path: Path) -> tuple[bytes | None, dict[str, str]]:
    """The XMP packet and the text chunks of a PNG, read chunk by chunk.

    The image data is skipped by its length, never read, let alone decoded.
    """
    packet: bytes | None = None
    texts: dict[str, str] = {}
    with path.open("rb") as stream:
        stream.seek(8)
        while True:
            head = stream.read(8)
            if len(head) < 8:
                break
            (length,) = struct.unpack(">I", head[:4])
            kind = head[4:]
            if kind == b"IEND":
                break
            if kind not in (b"tEXt", b"zTXt", b"iTXt") or length > _MAX_CHUNK:
                stream.seek(length + 4, 1)
                continue
            body = stream.read(length)
            stream.seek(4, 1)
            keyword, text = _png_text(body, kind)
            if keyword == "XML:com.adobe.xmp":
                packet = packet or text
            else:
                texts.setdefault(keyword, text.decode("utf-8" if kind == b"iTXt" else "latin-1"))
    return packet, texts


def _read_with_pillow(path: Path) -> tuple[Any, Any]:
    """The XMP packet and EXIF of a JPEG, TIFF or HEIC, from its headers only."""
    from PIL import Image

    if path.suffix.lower() in (".heic", ".heif"):
        _allow_heic()
    with Image.open(path) as image:
        info = getattr(image, "info", {}) or {}
        packet = info.get("xmp") or info.get("XML:com.adobe.xmp")
        tags = getattr(image, "tag_v2", None)
        if not packet and tags is not None and _XMP_TAG in tags:
            packet = tags[_XMP_TAG]
        return packet, image.getexif()


def _allow_heic() -> None:
    try:
        import pillow_heif  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        return
    pillow_heif.register_heif_opener()


def _fields(path: Path) -> tuple[Any, Any, dict[str, str]]:
    with path.open("rb") as stream:
        magic = stream.read(12)
    if magic.startswith(b"\x89PNG\r\n\x1a\n"):
        packet, texts = _read_png(path)
        return packet, None, texts
    if magic[:4] == b"RIFF" and magic[8:12] == b"WEBP":
        return webp_xmp(path.read_bytes()), None, {}
    packet, exif = _read_with_pillow(path)
    return packet, exif, {}


def read_description(path: Path) -> FoundDescription | None:
    """The description *path* already carries, or None when it carries none."""
    try:
        if path.stat().st_size > _MAX_READ:
            return None
        packet, exif, texts = _fields(path)
    except Exception:  # noqa: BLE001 - an unreadable file carries no words we can show
        return None
    found: list[str] = []
    words: PictureWords | None = None
    if packet:
        words = read_xmp_fields(packet if isinstance(packet, (bytes, str)) else bytes(packet))
    if words is not None:
        found.append("XMP")
    comment = _text(exif.get(_XP_COMMENT), utf16=True) if exif else ""
    classic = _text(exif.get(_IMAGE_DESCRIPTION)) if exif else ""
    png = texts.get("Description", "").strip()
    for name, value in (("Windows comment", comment), ("EXIF", classic), ("PNG text", png)):
        if value:
            found.append(name)
    if words is None:
        text = comment or png or classic
        if not text:
            return None
        title = _text(exif.get(_XP_TITLE), utf16=True) if exif else texts.get("Title", "").strip()
        alt = shorten_at_sentences(text)
        words = PictureWords(
            alt=alt, description=text, extended=text if alt != text else "", title=title
        )
    return FoundDescription(
        alt=words.alt,
        extended=words.extended,
        description=words.description,
        title=words.title,
        provenance=words.provenance,
        fields=tuple(found),
    )
