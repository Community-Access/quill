"""QUILL's MP3 tag reader and writer: edit one frame, keep every other.

The shared :mod:`quill.core.speech.audio_tags_core` (vendored byte-identical
into podHarvest, and at its line budget) writes an MP3 by replacing *every*
COMM and USLT frame with the one it edits and deleting *every* picture. A real
file carries more than the editor shows: iTunes keeps its gapless offsets and
loudness in described comments (``iTunSMPB``, ``iTunNORM``), lyrics come in
several languages, and an album can hold a back cover beside the front. Saving
a one-letter title fix used to destroy all of them (#2877, #3305).

It also treats the year frame (TDRC) as ID3v2.4-only, so typing "1999" moved
the whole file to a version older players and car stereos cannot read
(#3281). ID3v2.3 has a home for a bare year -- TYER -- and it is written
there on a v2.3 save; the same holds for a bare original year (TORY). Only a
genuinely v2.4-only value (a full date, a sort field) moves the file now.

So :mod:`quill.core.speech.audio_tags` routes MP3 files through here, and MP4
files still go to the shared module, which has neither problem.

The rule for which frame the editor owns, in one place:

* **Comment and lyrics:** the first one with no description, in whatever
  language. Described frames are somebody else's data and are never shown,
  replaced or removed; other undescribed languages are left as they are.
* **Cover art:** the front cover (picture type 3), else the first picture.
  Every other picture comes through untouched.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.speech import audio_tags_core as _core
from quill.core.speech.audio_tags_core import TAG_FIELDS, AudioTags, CoverArt

__all__ = [
    "keep_years_v23",
    "owned_frame",
    "preferred_id3_version",
    "read_mp3_tags",
    "write_mp3_tags",
]

#: Frames the editor shows exactly one of, out of possibly several.
_SHARED_FRAMES: frozenset[str] = frozenset({"COMM", "USLT"})
#: v2.4 date frames that ID3v2.3 can still hold when the value is a bare year,
#: and the v2.3 frame that holds it. mutagen does not translate on save, so a
#: v2.3 save writes these explicitly.
_YEAR_FRAMES: dict[str, str] = {"TDRC": "TYER", "TDOR": "TORY"}


def _is_bare_year(value: str) -> bool:
    return len(value) == 4 and value.isdecimal()


def preferred_id3_version(tags: AudioTags) -> int:
    """3, or 4 once *tags* hold something ID3v2.3 genuinely cannot store.

    A sort field or a full date needs v2.4; a bare year does not (#3281).
    """
    for key, value in tags.values.items():
        frame_id = _core.field_for(key).id3
        if frame_id not in _core.V24_ONLY_FRAMES:
            continue
        if frame_id in _YEAR_FRAMES and _is_bare_year(value):
            continue
        return 4
    return 3


def owned_frame(id3: Any, frame_id: str) -> Any:
    """The one *frame_id* frame the editor shows and replaces, or ``None``."""
    frames = id3.getall(frame_id)
    if frame_id in _SHARED_FRAMES:
        return next((f for f in frames if not f.desc), None)
    if frame_id == "APIC":
        front = [f for f in frames if f.type == 3]
        frames = front or frames
    return frames[0] if frames else None


def read_mp3_tags(path: Path) -> AudioTags:
    """Every modelled tag on the MP3 at *path*, reading only the owned frames.

    The shared reader takes the *first* comment, lyrics and picture, which on
    an iTunes file is the gapless data, not the comment; this corrects those
    three from the frames :func:`owned_frame` names.
    """
    tags = _core.read_tags(Path(path))
    id3 = _core._load_id3(Path(path))
    for f in TAG_FIELDS:
        if f.id3 in _SHARED_FRAMES:
            frame = owned_frame(id3, f.id3)
            tags.set(f.key, "" if frame is None else _core._frame_text(f.id3, frame))
    pic = owned_frame(id3, "APIC")
    tags.cover = None
    if pic is not None:
        tags.cover = CoverArt(
            data=bytes(pic.data),
            mime=str(pic.mime or "image/jpeg"),
            description=str(pic.desc or ""),
            picture_type=int(pic.type),
        )
    return tags


def _years_as_v23(id3: Any) -> bool:
    """Swap a bare-year TDRC/TDOR for its v2.3 TYER/TORY; ``True`` if any moved.

    mutagen loads TYER as TDRC but writes TDRC as-is even in a v2.3 tag, where
    players that follow the standard look for TYER and find no year at all.
    """
    import mutagen.id3 as id3mod

    changed = False
    for v24, v23 in _YEAR_FRAMES.items():
        frames = id3.getall(v24)
        text = _core._frame_text(v24, frames[0]) if frames else ""
        if _is_bare_year(text):
            id3.delall(v24)
            id3.add(getattr(id3mod, v23)(encoding=3, text=[text]))
            changed = True
    return changed


def keep_years_v23(path: Path) -> None:
    """After another v2.3 save of *path* (the chapter writer), restore TYER/TORY."""
    id3 = _core._load_id3(Path(path))
    if id3.version[:2] == (2, 3) and _years_as_v23(id3):
        try:
            id3.save(str(path), v2_version=3)
        except Exception as exc:  # noqa: BLE001 - mutagen raises many shapes
            raise _core.TagWriteError(f"Could not write tags: {exc}") from exc


def _shared_frame(frame_id: str, value: str, old: Any) -> Any:
    """A new undescribed COMM or USLT, keeping the replaced frame's language."""
    import mutagen.id3 as id3mod

    lang = str(getattr(old, "lang", "") or "eng")
    if frame_id == "COMM":
        return id3mod.COMM(encoding=3, lang=lang, desc="", text=[value])
    return id3mod.USLT(encoding=3, lang=lang, desc="", text=value)


def write_mp3_tags(path: Path, tags: AudioTags) -> None:
    """Write every modelled tag onto the MP3 at *path*, in one save.

    Load-modify-save, like the shared writer, so chapters and every unmodelled
    frame survive -- and, unlike it, so do the comments, lyrics and pictures
    the editor does not own. An empty value removes only the owned frame, so
    clearing the comment clears the comment and nothing else.
    """
    import mutagen.id3 as id3mod

    target = Path(path)
    if not target.is_file():
        raise _core.TagWriteError(f"File not found: {target}")
    id3 = _core._load_id3(target)
    for f in TAG_FIELDS:
        value = tags.get(f.key)
        if f.kind == "bool":
            value = "1" if value else ""
        if f.id3 in _SHARED_FRAMES:
            old = owned_frame(id3, f.id3)
            if old is not None:
                del id3[old.HashKey]
            if value:
                id3.add(_shared_frame(f.id3, value, old))
        elif value:
            id3.setall(f.id3, [_core._id3_frame(f.id3, value)])
        else:
            id3.delall(f.id3)
    old_pic = owned_frame(id3, "APIC")
    if old_pic is not None:
        del id3[old_pic.HashKey]
    if tags.cover is not None:
        id3.add(
            id3mod.APIC(
                encoding=3,
                mime=tags.cover.mime,
                type=tags.cover.picture_type,
                desc=tags.cover.description,
                data=tags.cover.data,
            )
        )
    version = preferred_id3_version(tags)
    if version == 3:
        _years_as_v23(id3)
    try:
        id3.save(str(target), v2_version=version)
    except Exception as exc:  # noqa: BLE001 - mutagen raises many shapes
        raise _core.TagWriteError(f"Could not write tags: {exc}") from exc
