"""Render reviewed share copies from visible pixels, with no inherited metadata."""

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
from quill.io.picture_metadata import accessibility_packet, attach_accessibility_packet


@dataclass(frozen=True)
class SharePicture:
    encoded: bytes
    format: str

    @property
    def version(self) -> str:
        return hashlib.sha256(self.encoded).hexdigest()

    def save(self, target: Path, approval: tuple[str, str, str] | None = None) -> None:
        if target.suffix.lower() not in ((".png",) if self.format == "PNG" else (".jpg", ".jpeg")):
            raise ValueError("Choose an extension matching the reviewed format.")
        data = self.encoded
        packet = None
        if approval is not None:
            version, short, extended = approval
            if version != self.version:
                raise ValueError("Review this version before embedding accessibility text.")
            packet = accessibility_packet(short, extended)
            data = attach_accessibility_packet(data, packet)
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
