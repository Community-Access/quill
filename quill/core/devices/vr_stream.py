"""Card and placement rules. A marker identifies a card layout, never the player model."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.safe_filename import safe_file_stem


class StreamError(CodedError):
    code = "QUILL-DEVICE-VRSTREAM-TRANSFER"


class Model(StrEnum):
    STREAM3 = "Stream V3"
    STREAM2 = "Stream 2"
    TREK = "Trek"
    UNKNOWN = "Unknown"


class Shelf(StrEnum):
    PODCASTS = "$VRPodcasts"
    TEXT = "$VRText"
    OTHER = "$VROtherBooks"
    MUSIC = "$VRMusic"
    DTB = "$VRDTB"
    AUDIBLE = "$VRAudible"
    RADIO = "$VRInternetRadio"


# Stream 3 user guide, Bookshelves and Technical specifications.
# Conservative subset pending hardware checks, especially exFAT and chapters.
AUDIO = {
    ".mp3": "mp3",
    ".m4a": "aac",
    ".m4b": "aac",
    ".flac": "flac",
    ".ogg": "vorbis",
    ".wav": "pcm_s16le",
}
TEXT = frozenset({".txt", ".html", ".docx", ".rtf", ".brf", ".ebrf", ".pdf"})
MARKERS = {s.lower() for s in Shelf} | {"$vrnotes", "$vraudiobkm"}


@dataclass(frozen=True)
class CardInfo:
    root: Path
    label: str = ""
    serial: int = 0
    free: int = 0
    filesystem: str = ""

    def description(self) -> str:
        return f"{self.root} {self.label}, {self.filesystem}, {self.free / 2**30:.2f} GB free"


def recognise(root: Path) -> CardInfo | None:
    found = False
    label = ""
    for entry in root.iterdir():
        if entry.is_symlink() or entry.is_junction():
            continue
        key = entry.name.lower()
        if key in MARKERS and entry.is_dir():
            found = True
        if key == "$vrlabel.txt" and entry.is_file():
            found = True
            with entry.open("rb") as stream:
                raw = stream.read(256)
            try:
                label = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                label = raw.decode("cp1252", errors="replace")
            label = " ".join(label[:50].split())
    return CardInfo(root, label) if found else None


@dataclass(frozen=True)
class SendItem:
    source: Path
    title: str
    show: str = ""
    published: datetime | None = None
    shelf: Shelf = Shelf.PODCASTS
    category: str = ""


def stream_name(title: str, *, prefix: str = "", ext: str = "", ascii_only: bool = True) -> str:
    if ext and ext not in AUDIO and ext not in TEXT:
        raise StreamError("Unsupported file type.")
    raw = prefix + title
    if ascii_only:
        raw = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()
    raw = re.sub(r"[.&$#%~]+", " ", raw)
    return safe_file_stem(raw, max_chars=80 - len(ext) if ext else 60, fallback="Untitled") + ext


def fits_path_limit(relative: Path) -> bool:
    return (
        not relative.anchor
        and ".." not in relative.parts
        and len(relative.parts) <= 10
        and len(str(relative).encode("utf-16-le")) <= 2 * (512 - 16)
    )


def number_prefix(i: int, total: int) -> str:
    return str(i).zfill(max(3, len(str(total)))) + " "


def plan_destination(item: SendItem, model: Model, *, same_day: bool = False) -> Path:
    if model != Model.STREAM3:
        raise StreamError("Only Stream V3 cards in a Windows reader are available.")
    ext = item.source.suffix.lower()
    if item.shelf == Shelf.PODCASTS and ext in AUDIO:
        if item.category == "Recordings":
            folder = Path(Shelf.PODCASTS.value, item.category)
        elif item.category in ("", "Radio Recordings"):
            folder = Path(
                Shelf.PODCASTS.value,
                item.category or "podcasts",
                stream_name(item.show or "Podcasts"),
            )
        else:
            raise StreamError("Unsupported recording folder.")
    elif item.shelf == Shelf.TEXT and ext in TEXT and item.category in ("", "Scans"):
        folder = Path(Shelf.TEXT.value, item.category)
    else:
        raise StreamError("No verified destination for this file.")
    prefix = (
        item.published.strftime(
            "%Y-%m-%d %H%M "
            if same_day or item.category in ("Radio Recordings", "Recordings")
            else "%Y-%m-%d "
        )
        if item.published
        else ""
    )
    return folder / stream_name(item.title, prefix=prefix, ext=ext)
