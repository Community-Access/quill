"""Write a picture's description into a copy of it, never into the picture itself.

QUILL Studio's Save Described Copies, QUILL Scan's described and shared pages,
Quill Converter's safe copies and the Picture Maker all write through here, so
a description travels with the photo into Windows Explorer's details, photo
libraries, publishing tools and anything that reads XMP or IPTC. The words are
built once (:func:`quill.io.picture_xmp.picture_words`) and written by
:func:`with_words`; :mod:`quill.io.picture_description_read` reads them back.
The tag choices follow Kelly Ford's Image Description Toolkit and
MyPhotoLibraryDescribed (MIT; see the third-party notices); QUILL
re-implements them.

What each kind of picture carries (W: written into a copy, R: read back):

=================================  =====  =====  =====  =====  =====  =========
Field                              JPEG   PNG    TIFF   WebP   HEIC   GIF, BMP
=================================  =====  =====  =====  =====  =====  =========
XMP ``dc:description``             W R    W R    W R    W R    R      none
IPTC ``AltTextAccessibility``      W R    W R    W R    W R    R      none
IPTC ``ExtDescrAccessibility``     W R    W R    W R    W R    R      none
QUILL provenance (``quillpd``)     W R    W R    W R    W R    R      none
``dc:title`` (when given)          W R    W R    W R    W R    R      none
EXIF ``ImageDescription`` (ASCII)  W R    --     W R    --     --     none
EXIF ``XPComment`` (Windows)       W R    --     W R    --     --     none
PNG ``iTXt Description``           --     W R    --     --     --     none
=================================  =====  =====  =====  =====  =====  =========

* **JPEG**: the segments are spliced into the file as it is, so the picture is
  never re-encoded. One XMP segment holds at most 64 KB; longer words are
  refused in words, never cut.
* **PNG**: ``iTXt`` chunks added before the image data; the pixels, and every
  frame of an animated PNG, are copied byte for byte.
* **TIFF** and **WebP**: :mod:`quill.io.picture_containers`, again without
  re-encoding; every page and every animation frame is kept.
* **HEIC**: read only. No writer here can add metadata to a HEIC file without
  re-encoding its pictures, so a HEIC picture is left out, said by name
  (:func:`cannot_carry`), and the person is told to save a JPEG copy instead.
* **GIF and BMP** have no place for these fields; they are left out by name.

An XMP packet the original already carried is **merged**, not replaced, so a
rating, keywords or a photo library's face tags stay in the copy. The source is
only ever read: a target that is the source is refused, and a target that
already exists gets a new name.

wx-free, strict-typed and network-free.
"""

from __future__ import annotations

import io
import struct
import unicodedata
import zlib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from quill.io.picture_containers import (
    is_tiff,
    is_webp,
    tiff_with_words,
    tiff_xmp,
    webp_with_words,
    webp_xmp,
)
from quill.io.picture_xmp import (
    DescribedCopyError,
    PictureWords,
    Provenance,
    merged_xmp_packet,
    picture_words,
    xmp_packet,
)

__all__ = [
    "MAX_COPY_BYTES",
    "SUPPORTED_SUFFIXES",
    "CopyOutcome",
    "DescribedCopyError",
    "cannot_carry",
    "jpeg_with_description",
    "merged_xmp_packet",
    "png_with_description",
    "provenance_of",
    "with_words",
    "write_accessible_copy",
    "write_described_copies",
    "write_described_copy",
    "xmp_packet",
]

SUPPORTED_SUFFIXES: frozenset[str] = frozenset({
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
})
#: The largest picture copied: the whole file is held in memory while its words go in.
MAX_COPY_BYTES = 512 * 1024 * 1024

_EXIF_HEADER = b"Exif\x00\x00"
_XMP_HEADER = b"http://ns.adobe.com/xap/1.0/\x00"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_XMP = b"XML:com.adobe.xmp"
_IMAGE_DESCRIPTION = 0x010E
_XP_TITLE = 0x9C9B
_XP_COMMENT = 0x9C9C
_MAX_SEGMENT = 65533
_FOLD = str.maketrans({
    "—": "-",
    "–": "-",
    "‘": "'",
    "’": "'",
    "“": '"',
    "”": '"',
    "…": "...",
})


def cannot_carry(suffix: str) -> str:
    """Why a picture with *suffix* gets no words written into it, or "" when it does."""
    kind = suffix.lower()
    if kind in SUPPORTED_SUFFIXES:
        return ""
    if kind in (".heic", ".heif"):
        return (
            "QUILL cannot write a description into a HEIC picture without changing the "
            "picture itself; save a JPEG copy of it and describe that."
        )
    if kind in (".gif", ".bmp"):
        return f"{kind[1:].upper()} pictures have no place to keep a description."
    return "QUILL writes descriptions into JPEG, PNG, TIFF and WebP pictures only."


def _ascii(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.translate(_FOLD))
    return folded.encode("ascii", "ignore").decode("ascii")


def _segment(marker: int, payload: bytes) -> bytes:
    if len(payload) > _MAX_SEGMENT:
        raise DescribedCopyError("The description is too long to fit in the picture's metadata.")
    return struct.pack(">BBH", 0xFF, marker, len(payload) + 2) + payload


def _exif_payload(data: bytes, words: PictureWords) -> bytes:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as opened:
        exif: Any = opened.getexif()
    exif[_IMAGE_DESCRIPTION] = _ascii(words.description)
    exif[_XP_COMMENT] = words.description.encode("utf-16-le") + b"\x00\x00"
    if words.title:
        exif[_XP_TITLE] = words.title.encode("utf-16-le") + b"\x00\x00"
    payload = bytes(exif.tobytes())
    return payload if payload.startswith(_EXIF_HEADER) else _EXIF_HEADER + payload


def jpeg_with_description(
    data: bytes, words: PictureWords | str, *, windows_fields: bool = True
) -> bytes:
    """*data*, a JPEG, with *words* in its XMP (and EXIF, with *windows_fields*).

    The image data is untouched. Without *windows_fields* (a safe copy, which
    carries only the XMP the person approved) any EXIF already there is kept.
    """
    if not data.startswith(b"\xff\xd8"):
        raise DescribedCopyError("That file is not a JPEG picture.")
    chosen = words if isinstance(words, PictureWords) else picture_words(words)
    exif = _segment(0xE1, _exif_payload(data, chosen)) if windows_fields else b""
    existing: bytes | None = None
    head: list[bytes] = []
    position = 2
    while position + 4 <= len(data) and data[position] == 0xFF:
        marker = data[position + 1]
        if marker == 0xDA or not 0xE0 <= marker <= 0xFE:
            break  # the image data starts here; everything after is copied as it is
        (length,) = struct.unpack(">H", data[position + 2 : position + 4])
        segment = data[position : position + 2 + length]
        payload = segment[4:]
        if marker == 0xE1 and payload.startswith(_XMP_HEADER):
            if existing is None:
                existing = payload[len(_XMP_HEADER) :]
        elif not (windows_fields and marker == 0xE1 and payload.startswith(_EXIF_HEADER)):
            head.append(segment)
        position += 2 + length
    packet = xmp_packet(chosen) if existing is None else merged_xmp_packet(existing, chosen)
    xmp = _segment(0xE1, _XMP_HEADER + packet)
    app0 = [s for s in head if s[1] == 0xE0]
    others = [s for s in head if s[1] != 0xE0]
    return b"\xff\xd8" + b"".join(app0) + exif + xmp + b"".join(others) + data[position:]


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def _itxt(keyword: str, text: str) -> bytes:
    return _chunk(
        b"iTXt", keyword.encode("latin-1") + b"\x00\x00\x00\x00\x00" + text.encode("utf-8")
    )


def _png_xmp(data: bytes) -> bytes | None:
    """The XMP packet in *data*'s ``iTXt`` chunk, compressed or not, if it has one."""
    position = len(_PNG_SIGNATURE)
    while position + 8 <= len(data):
        (length,) = struct.unpack(">I", data[position : position + 4])
        kind = data[position + 4 : position + 8]
        body = data[position + 8 : position + 8 + length]
        if kind == b"iTXt" and body.startswith(_PNG_XMP + b"\x00"):
            rest = body[len(_PNG_XMP) + 1 :]
            # compression flag and method, then language tag and translated keyword
            parts = rest[2:].split(b"\x00", 2)
            if len(parts) != 3:
                return None
            if rest[:1] == b"\x00":
                return parts[2]
            try:
                return zlib.decompress(parts[2])
            except zlib.error:
                return None
        position += 12 + length
    return None


def png_with_description(
    data: bytes, words: PictureWords | str, *, windows_fields: bool = True
) -> bytes:
    """*data*, a PNG, with *words* in ``iTXt`` chunks before the image data.

    Without *windows_fields* only the XMP chunk is written (a safe copy).
    """
    if not data.startswith(_PNG_SIGNATURE):
        raise DescribedCopyError("That file is not a PNG picture.")
    chosen = words if isinstance(words, PictureWords) else picture_words(words)
    ours = (b"Description", b"Title", _PNG_XMP) if windows_fields else (_PNG_XMP,)
    existing = _png_xmp(data)
    packet = xmp_packet(chosen) if existing is None else merged_xmp_packet(existing, chosen)
    added_chunks = [_itxt(_PNG_XMP.decode(), packet.decode("utf-8"))]
    if windows_fields:
        added_chunks.insert(0, _itxt("Description", chosen.description))
        if chosen.title:
            added_chunks.insert(0, _itxt("Title", chosen.title))
    out = [_PNG_SIGNATURE]
    position = len(_PNG_SIGNATURE)
    added = False
    while position + 8 <= len(data):
        (length,) = struct.unpack(">I", data[position : position + 4])
        kind = data[position + 4 : position + 8]
        chunk = data[position : position + 12 + length]
        if kind in (b"IDAT", b"IEND") and not added:
            out += added_chunks
            added = True
        keyword = data[position + 8 : position + 8 + length].split(b"\x00", 1)[0]
        if not (kind in (b"iTXt", b"tEXt", b"zTXt") and keyword in ours):
            out.append(chunk)
        position += 12 + length
    if not added:
        raise DescribedCopyError("That PNG picture has no image data.")
    return b"".join(out)


def _webp_canvas(data: bytes) -> tuple[int, int, bool]:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as opened:
        return opened.width, opened.height, "A" in opened.getbands()


def with_words(data: bytes, words: PictureWords | str, *, windows_fields: bool = True) -> bytes:
    """*data*, a JPEG, PNG, TIFF or WebP picture, holding *words*; pixels untouched.

    Raises :class:`DescribedCopyError` with a sentence for any other kind.
    """
    chosen = words if isinstance(words, PictureWords) else picture_words(words)
    if data.startswith(b"\xff\xd8"):
        return jpeg_with_description(data, chosen, windows_fields=windows_fields)
    if data.startswith(_PNG_SIGNATURE):
        return png_with_description(data, chosen, windows_fields=windows_fields)
    if is_tiff(data) or data[:4] in (b"II+\x00", b"MM\x00+"):
        existing = tiff_xmp(data)
        packet = xmp_packet(chosen) if existing is None else merged_xmp_packet(existing, chosen)
        return tiff_with_words(
            data,
            packet,
            ascii_text=_ascii(chosen.description) if windows_fields else "",
            comment=chosen.description if windows_fields else "",
        )
    if is_webp(data):
        existing = webp_xmp(data)
        packet = xmp_packet(chosen) if existing is None else merged_xmp_packet(existing, chosen)
        return webp_with_words(data, packet, canvas=_webp_canvas)
    raise DescribedCopyError(cannot_carry(""))


def _free_name(path: Path) -> Path:
    if not path.exists():
        return path
    for number in range(2, 10_000):
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        if not candidate.exists():
            return candidate
    raise DescribedCopyError(f"Could not find a free file name for {path.name}.")


def _save(target: Path, data: bytes, name: str) -> None:
    from quill.core.storage import write_bytes_atomic

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_bytes_atomic(target, data)
    except OSError as error:
        raise DescribedCopyError(f"The copy of {name} could not be saved: {error}") from error


def _read(source: Path) -> bytes:
    try:
        if source.stat().st_size > MAX_COPY_BYTES:
            raise DescribedCopyError(f"{source.name} is too large to copy with its description.")
        return source.read_bytes()
    except OSError as error:
        raise DescribedCopyError(
            f"{source.name} could not be read: {error.strerror or error}"
        ) from error


def write_described_copy(source: Path, target: Path, words: PictureWords | str) -> Path:
    """Write a copy of *source* holding *words* at *target* (or a free name
    beside it); returns where it went. *source* is only read."""
    why = cannot_carry(source.suffix)
    if why:
        raise DescribedCopyError(f"{source.name} is left out: {why}")
    target = _free_name(target)
    if target.resolve() == source.resolve():
        raise DescribedCopyError("A described copy never replaces the picture itself.")
    chosen = words if isinstance(words, PictureWords) else picture_words(words.strip())
    _save(target, with_words(_read(source), chosen), source.name)
    return target


@dataclass(slots=True)
class CopyOutcome:
    """What Save Described Copies did, for its one sentence."""

    written: list[Path] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    kept_own: list[str] = field(default_factory=list)
    edited: int = 0

    def sentence(self, where: str) -> str:
        count = len(self.written)
        parts = [f"Saved {count} described {'copy' if count == 1 else 'copies'} in {where}."]
        if self.edited:
            one = self.edited == 1
            parts.append(
                f"{self.edited} {'holds a description' if one else 'hold descriptions'} you edited."
            )
        if self.unsupported:
            parts.append(
                f"{_names(self.unsupported)} left out: QUILL writes descriptions into JPEG, "
                "PNG, TIFF and WebP pictures only."
            )
        if self.kept_own:
            parts.append(
                f"{_names(self.kept_own)} left out, keeping the description already in "
                f"{'its' if len(self.kept_own) == 1 else 'their'} file."
            )
        if self.missing:
            one = len(self.missing) == 1
            parts.append(
                f"{_names(self.missing)} {'is' if one else 'are'} no longer where "
                f"{'it was' if one else 'they were'} described."
            )
        if self.failed:
            parts.append(f"{_names(self.failed)} could not be copied.")
        return " ".join(parts)


def _names(names: list[str]) -> str:
    shown = ", ".join(names[:3]) + (" and others" if len(names) > 3 else "")
    return f"{len(names)} {'picture' if len(names) == 1 else 'pictures'} ({shown})"


def provenance_of(description: Any, app: str = "QUILL Studio") -> Provenance:
    """The provenance a Studio description carries into its copy."""
    from quill.core.ai.picture_batch import connection_label

    return Provenance(
        origin="edited" if description.edited else "ai",
        described_by=connection_label(description),
        model=description.model,
        style=description.style_title or description.style,
        described_at=description.at,
        edited_at=description.edited_at,
        app=app,
    )


def write_described_copies(
    results: Iterable[Any], destination: Path, *, keep_own: Iterable[str] = ()
) -> CopyOutcome:
    """One described copy per picture result that has a description: the chosen one.

    *results* are :class:`quill.core.ai.picture_batch.PictureResult` objects;
    each copy keeps the picture's place below the folder that was described.
    The description used is the one a person edited unless they chose a newer
    one (:func:`~quill.core.ai.picture_batch.chosen_description`); a declined
    answer is never written. Pictures whose paths are in *keep_own* keep the
    description already in their file and are left out, by name.
    """
    from quill.core.ai.picture_batch import chosen_description

    kept = {str(p) for p in keep_own}
    outcome = CopyOutcome()
    for result in results:
        chosen = chosen_description(result)
        if chosen is None:
            continue
        source = Path(result.path)
        if str(source) in kept:
            outcome.kept_own.append(source.name)
            continue
        if cannot_carry(source.suffix):
            outcome.unsupported.append(source.name)
            continue
        if not source.is_file():
            outcome.missing.append(source.name)
            continue
        words = picture_words(chosen.words, provenance=provenance_of(chosen))
        try:
            written = write_described_copy(source, destination / Path(result.relative), words)
        except DescribedCopyError:
            outcome.failed.append(source.name)
            continue
        outcome.written.append(written)
        outcome.edited += int(chosen.edited)
    return outcome


def write_accessible_copy(
    source: Path,
    target: Path,
    alt: str,
    description: str = "",
    *,
    provenance: Provenance | None = None,
) -> Path:
    """A copy of *source* at *target* carrying its words, for any photo app.

    *alt* goes in IPTC ``AltTextAccessibility`` as it is, *description* in
    ``ExtDescrAccessibility``, and both in the description fields iPhone Photos,
    Windows and photo libraries read. A ``.jpg`` target from a PNG is
    re-encoded once (JPEG is what every phone reads); the source is only read
    and a target that exists gets a new name.
    """
    from PIL import Image

    alt = " ".join(alt.split())
    if not alt:
        raise DescribedCopyError("Write the alternative text before saving it into the picture.")
    suffix = target.suffix.lower()
    if suffix not in (".jpg", ".jpeg", ".png"):
        raise DescribedCopyError("Save as a JPEG or PNG picture.")
    target = _free_name(target)
    if target.resolve() == source.resolve():
        raise DescribedCopyError("A described copy never replaces the picture itself.")
    try:
        with Image.open(source) as image:
            kind = "PNG" if suffix == ".png" else "JPEG"
            if image.format == kind:
                data = source.read_bytes()
            else:
                out = io.BytesIO()
                flat = image.convert("RGBA" if kind == "PNG" else "RGB")
                flat.save(out, kind, **({"quality": 92} if kind == "JPEG" else {}))
                data = out.getvalue()
    except OSError as error:
        raise DescribedCopyError(f"{source.name} could not be read: {error}") from error
    words = picture_words(
        "", alt=alt, extended=description.strip(), provenance=provenance or Provenance()
    )
    _save(target, with_words(data, words), source.name)
    return target
