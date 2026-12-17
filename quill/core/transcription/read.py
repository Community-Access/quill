"""Open timed captions or a saved transcript without touching the network."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path

from quill.core.podcasts.transcripts import parse_json_cues, parse_vtt_or_srt_cues
from quill.core.transcription.build import _ChapterLike, from_cues, with_sections_from_chapters
from quill.core.transcription.document import TranscriptDocument, TranscriptFormatError

_CAPTIONS = {"vtt", "webvtt", "text/vtt", "srt", "subrip", "application/x-subrip"}
_JSON = {"json", "application/json", "quill", "podcast", "podcasting"}


def _source(value: Path | str | bytes) -> tuple[str, str]:
    if isinstance(value, bytes):
        return value.decode("utf-8-sig"), ""
    if isinstance(value, str):
        value = value.lstrip("\ufeff")
        if (
            not value.strip()
            or value.lstrip().startswith(("{", "[", "WEBVTT"))
            or any(marker in value for marker in ("\n", "\r", "-->"))
        ):
            return value, ""
    path = Path(value)
    return path.read_text(encoding="utf-8-sig"), path.suffix.lower().lstrip(".")


def read_transcript(
    path_or_text: Path | str | bytes,
    *,
    kind: str | None = None,
    title: str = "",
    language: str = "",
    chapters: Iterable[_ChapterLike] | None = None,
) -> TranscriptDocument:
    """Open a local transcript, preserving cached metadata unless explicitly replaced."""
    try:
        text, suffix = _source(path_or_text)
    except (OSError, ValueError) as exc:
        raise TranscriptFormatError(
            "The transcript could not be read. Check the file and its encoding."
        ) from exc
    fmt = (kind or "").strip().lower().lstrip(".")
    if not fmt:
        fmt = (
            suffix
            if suffix in _CAPTIONS | _JSON
            else ("json" if text.lstrip().startswith(("{", "[")) else "vtt")
        )
    if not text.strip():
        raise TranscriptFormatError("The transcript is empty.")
    if fmt in _JSON:
        try:
            data = json.loads(text)
        except (ValueError, RecursionError) as exc:
            raise TranscriptFormatError("The transcript is not valid JSON.") from exc
        if isinstance(data, dict) and ("schema" in data or "turns" in data):
            doc = TranscriptDocument.from_dict(data)
        else:
            doc = from_cues(parse_json_cues(data))
    elif fmt in _CAPTIONS:
        doc = from_cues(parse_vtt_or_srt_cues(text))
    else:
        raise TranscriptFormatError("Choose a WebVTT, SubRip or JSON transcript.")
    if not doc.turns:
        raise TranscriptFormatError("The transcript contains no timed speech.")
    if title or language:
        doc = replace(
            doc,
            meta=replace(
                doc.meta, title=title or doc.meta.title, language=language or doc.meta.language
            ),
        )
    return with_sections_from_chapters(doc, chapters) if chapters is not None else doc
