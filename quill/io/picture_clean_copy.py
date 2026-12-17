"""Render reviewed share copies from visible pixels, with no inherited metadata.

A safe copy carries only what the person approved for these exact pixels: the
words go in through the family's one writer (:mod:`quill.io.picture_metadata`,
:func:`approved_words`) as XMP ``dc:description``, IPTC Alt Text and Extended
Description (Accessibility), and a provenance note saying it was approved by
you, when and in which app -- never EXIF, never a source path. The saved file
is opened again and its pixels and every metadata field checked before it is
published.
"""

import hashlib
import io
import os
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageOps

from quill.core.screenshot_project import percent_box
from quill.io.picture_metadata import with_words
from quill.io.picture_xmp import (
    DescribedCopyError,
    PictureWords,
    Provenance,
    picture_words,
    read_xmp_fields,
    xmp_packet,
)


def approved_words(short: str, extended: str, *, app: str = "", when: str = "") -> PictureWords:
    """The words a person approved for a safe copy, as the one writer takes them.

    The short text is the alternative text (shortened at a sentence only when it
    is over 250 characters, its whole text then kept as the extended
    description); *extended* is the extended description. Raises ValueError,
    with a sentence, when there is nothing to embed.
    """
    from datetime import datetime

    stamp = when or datetime.now().isoformat(timespec="seconds")
    try:
        return picture_words(
            short, extended=extended, provenance=Provenance(reviewed_at=stamp, app=app)
        )
    except DescribedCopyError as error:
        raise ValueError("Enter accessibility text before approving it.") from error


@dataclass(frozen=True)
class SharePicture:
    encoded: bytes
    format: str

    @property
    def version(self) -> str:
        return hashlib.sha256(self.encoded).hexdigest()

    def save(
        self, target: Path, approval: tuple[str, str, str] | None = None, *, app: str = ""
    ) -> None:
        """Publish the reviewed copy at *target*, a new file, with the approved words.

        *app* ("QUILL Scan", "Quill Converter") is named in the provenance.
        """
        if target.suffix.lower() not in ((".png",) if self.format == "PNG" else (".jpg", ".jpeg")):
            raise ValueError("Choose an extension matching the reviewed format.")
        data = self.encoded
        packet = None
        words = None
        if approval is not None:
            version, short, extended = approval
            if version != self.version:
                raise ValueError("Review this version before embedding accessibility text.")
            words = approved_words(short, extended, app=app)
            packet = xmp_packet(words)
            try:
                data = with_words(data, words, windows_fields=False)
            except DescribedCopyError as error:
                raise ValueError(str(error.args[0]) if error.args else str(error)) from error
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            staged = Path(stream.name)
        try:
            staged.write_bytes(data)
            with Image.open(staged) as check, Image.open(io.BytesIO(self.encoded)) as reviewed:
                check.load()
                if check.size != reviewed.size or check.tobytes() != reviewed.tobytes():
                    raise ValueError("Saved pixels differ from the reviewed copy.")
                actual = check.info.get("xmp") or check.info.get("XML:com.adobe.xmp")
                if isinstance(actual, str):
                    actual = actual.encode()
                if packet is not None and not _carries(actual, words):
                    raise ValueError("The saved copy does not carry the approved text.")
                if actual != packet or set(check.info) - {
                    "xmp",
                    "XML:com.adobe.xmp",
                    "jfif",
                    "jfif_version",
                    "jfif_unit",
                    "jfif_density",
                }:
                    raise ValueError("Unexpected metadata in the share copy.")
            publish_new_file(staged, target)
        finally:
            staged.unlink(missing_ok=True)


def _carries(actual: object, words: PictureWords | None) -> bool:
    """Whether the packet read back from the saved file holds exactly *words*."""
    if words is None or not isinstance(actual, (bytes, str)):
        return False
    found = read_xmp_fields(actual)
    return found is not None and (found.alt, found.extended, found.description) == (
        words.alt,
        words.extended,
        words.description,
    )


def prepare_share_picture(
    source: Path | BinaryIO, format_name: str, regions: Sequence[Sequence[float]] = ()
) -> SharePicture:
    if format_name not in ("PNG", "JPEG"):
        raise ValueError("Choose PNG or JPEG.")
    with Image.open(source) as original:
        # A phone JPEG with a second picture inside ("MPO") is one photo: its first frame.
        frames = 1 if original.format == "MPO" else getattr(original, "n_frames", 1)
        if original.width * original.height > 40_000_000 or frames != 1:
            raise ValueError("Choose a single picture of up to 40 million pixels.")
        visible = ImageOps.exif_transpose(original).convert("RGBA")
        pixels = Image.new("RGB", visible.size, "white")
        pixels.paste(visible, mask=visible.getchannel("A"))
        for region in regions:
            pixels.paste("black", percent_box(region, pixels.size))
        encoded = io.BytesIO()
        pixels.save(encoded, format=format_name)
    return SharePicture(encoded.getvalue(), format_name)


def publish_new_file(staged: Path, target: Path) -> None:
    """Publish a complete sibling file without replacing a concurrent destination."""
    if os.name == "nt":
        os.rename(staged, target)
    else:
        os.link(staged, target)
