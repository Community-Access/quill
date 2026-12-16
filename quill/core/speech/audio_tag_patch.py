"""Field-level patch mode for the shared Studio and Converter tag model.

A whole AudioTags snapshot only models one picture and one comment. This
entry point mutates just the selected fields of a caller's working copy.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from quill.core.speech import audio_tags_core as codec
from quill.core.speech.audio_tags import AudioTags, TagReadError, TagWriteError

FORMATS = frozenset({".mp3", ".m4a", ".m4b", ".mp4", ".flac", ".ogg", ".oga", ".opus"})
_KEYS = ("title", "artist", "album", "album_artist", "track", "year", "genre", "comment")
FIELDS = tuple(codec.field_for(key) for key in _KEYS)
_VORBIS = {"track": "tracknumber", "year": "date", "album_artist": "albumartist"}


def _key(tags: Any, key: str) -> str:
    name = _VORBIS.get(key, key)
    if name not in tags:
        if name == "comment" and "description" in tags:
            return "description"
        if name == "albumartist" and "album artist" in tags:
            return "album artist"
    return name


def _vorbis(path: Path) -> Any:
    import mutagen

    audio = mutagen.File(str(path))
    if audio is None or not any(
        kind in getattr(audio, "mime", [])
        for kind in ("audio/flac", "audio/ogg", "audio/opus", "audio/vorbis")
    ):
        raise TagReadError("This file does not contain FLAC, Ogg or Opus audio.")
    if audio.tags is None:
        audio.add_tags()
    return audio


def _primary(block: Any, code: str) -> Any:
    frames = block.getall(code)
    if code == "COMM":
        # Described annotations (e.g. iTunNORM) are never the listener's comment.
        frames = [f for f in frames if not f.desc]
        if english := next((f for f in frames if f.lang == "eng"), None):
            return english
    return frames[0] if frames else None


def read_fields(path: Path) -> AudioTags:
    """Return only the editable fields. Never decode artwork for a batch edit."""
    result = AudioTags()
    if path.suffix.lower() not in FORMATS:
        raise TagReadError("This file type cannot be tagged in Player.")
    try:
        if path.suffix.lower() == ".mp3":
            block = codec._load_id3(path)
            if not block:
                from mutagen.mp3 import MP3

                MP3(str(path))  # reject a renamed non-audio file with no ID3 header
            for field in FIELDS:
                frame = _primary(block, field.id3)
                if frame is not None:
                    result.set(field.key, codec._frame_text(field.id3, frame))
        elif codec._is_mp4(path):
            tags = codec._load_mp4(path).tags
            for field in FIELDS:
                if field.mp4 in tags:
                    result.set(field.key, codec._mp4_value_to_text(field.mp4, tags[field.mp4]))
        else:
            tags = _vorbis(path).tags
            for field in FIELDS:
                items = tags.get(_key(tags, field.key))
                if items:
                    result.set(field.key, str(items[0]))
        return result
    except Exception as error:  # noqa: BLE001 - several container-specific mutagen errors
        raise TagReadError(f"Could not read tags in {path.name}.") from error


def checked_edits(edits: Mapping[str, str]) -> dict[str, str]:
    """Validate before changing any row in a batch. Empty means explicit clear."""
    changes: dict[str, str] = {}
    for key, value in edits.items():
        if key not in _KEYS or not isinstance(value, str) or "\x00" in value:
            raise TagWriteError("Select a valid tag field and enter plain text.")
        text = value.strip()
        if key == "track" and text:
            if not re.fullmatch(r"[0-9]{1,5}(/[0-9]{1,5})?", text):
                raise TagWriteError("Use a track number such as 3 or 3/12.")
            numbers = [int(n) for n in text.split("/")]
            if min(numbers) < 1 or max(numbers) > 65535 or numbers[0] > numbers[-1]:
                raise TagWriteError("Check the track number and the total.")
            text = "/".join(str(n) for n in numbers)
        if key == "year" and text and not re.fullmatch(r"[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?", text):
            raise TagWriteError("Use a four-digit year or a date like 2026-12-15.")
        changes[key] = text
    return changes


def _patch_id3(path: Path, edits: Mapping[str, str]) -> None:
    block = codec._load_id3(path)
    for key, value in edits.items():
        code = codec.field_for(key).id3
        frame = _primary(block, code)
        if not value:
            if frame is not None:
                del block[frame.HashKey]
        elif frame is None:
            block.add(codec._id3_frame(code, value))
        else:
            frame.text = [value, *frame.text[1:]]
    version = 3 if block.version[1] == 3 else 4
    if version == 3:
        block.update_to_v23()
    block.save(str(path), v2_version=version)


def patch_copy(path: Path, edits: Mapping[str, str]) -> bool:
    """Apply the explicit delta to a staging file, then verify by reading it again."""
    before = read_fields(path)
    changes = {k: v for k, v in checked_edits(edits).items() if before.get(k) != v}
    if not changes:
        return False
    try:
        if path.suffix.lower() == ".mp3":
            _patch_id3(path, changes)
        else:
            mp4 = codec._is_mp4(path)
            audio = codec._load_mp4(path) if mp4 else _vorbis(path)
            tags = audio.tags
            for key, value in changes.items():
                name = codec.field_for(key).mp4 if mp4 else _key(tags, key)
                if value:
                    encoded: Any = codec._mp4_text_to_value(name, value) if mp4 else [value]
                    tags[name] = [*encoded, *tags.get(name, [])[1:]]
                elif name in tags:
                    del tags[name]
            audio.save()
        after = read_fields(path)
        if any(after.get(key) != changes.get(key, before.get(key)) for key in _KEYS):
            raise TagWriteError("The file did not keep the selected tag values.")
    except Exception as error:  # noqa: BLE001 - never commit an unverified working copy
        raise TagWriteError(
            "Could not verify the edited tags. The original is unchanged."
        ) from error
    return True
