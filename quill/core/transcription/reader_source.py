"""Open an existing transcript locally. Never fetch a URL from an imported file."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.podcasts.transcripts import TranscriptCue, parse_json_cues, parse_vtt_or_srt_cues
from quill.core.transcription import build, reader_store
from quill.core.transcription.document import (
    Paragraph,
    Section,
    TranscriptDocument,
    TranscriptFormatError,
    TranscriptMeta,
    Turn,
)
from quill.core.transcription.reader_session import ReaderSession

if TYPE_CHECKING:
    from quill.core.transcription.options import TranscriptRenderOptions
    from quill.core.windows_dictation.file_transcribe import FileJob

MAX_FILE_BYTES = 32 * 1024 * 1024


def from_text(
    text: str,
    title: str = "",
    path: Path | None = None,
    *,
    automatic: bool = False,
    options: TranscriptRenderOptions | None = None,
) -> ReaderSession:
    """An untimed text file (or the readable copy of a structured result)."""
    turns = tuple(
        Turn("", 0, 0, (Paragraph(0, 0, line),)) for line in text.splitlines() if line.strip()
    )
    if not turns:
        raise TranscriptFormatError("The transcript is empty.")
    doc = TranscriptDocument(meta=TranscriptMeta(title=title, automatic=automatic), turns=turns)
    store = reader_store.for_file(path, text) if path is not None else None
    return ReaderSession.open(doc, store=store, options=options)


def from_recording(
    cues: Sequence[TranscriptCue],
    *,
    title: str,
    show: str = "",
    key: str = "",
    automatic: bool = False,
    legacy: str = "",
    sections: Sequence[Section] = (),
    store: reader_store.TranscriptStore | None = None,
) -> ReaderSession:
    """Retain every phrase and time, even for overlapping dialogue."""
    rows = sorted((cue for cue in cues if cue.text.strip()), key=lambda cue: cue.start_ms)
    if not rows:
        raise TranscriptFormatError("The transcript contains no speech.")
    meta = TranscriptMeta(title=title, show=show, automatic=automatic)
    if not any(c.start_ms or c.end_ms for c in rows) and not any(c.speaker for c in rows):
        doc = TranscriptDocument(
            meta=meta, turns=tuple(Turn("", 0, 0, (Paragraph(0, 0, c.text),)) for c in rows)
        )
    else:
        doc = build.from_cues(
            rows,
            meta=meta,
            sections=sections,
            options=build.BuildOptions(back_channels="keep", split_at_sections=True),
        )
    if store is None:
        # The private URL may contain a signed query. Only a hash becomes a filename.
        identity = json.dumps(
            [
                [(s.start_ms, s.title) for s in sections],
                [(c.start_ms, c.end_ms, c.speaker, c.text) for c in rows],
            ],
            ensure_ascii=False,
        )
        store = reader_store.for_key(key or (show + "\n" + title), identity)
    return ReaderSession.open(doc, cues=rows, store=store, legacy=legacy)


def save_result(
    path: Path, text: str, transcript: object, title: str, job: FileJob | None = None
) -> None:
    """Keep the queue's readable .txt intact. Reuse its ID and private directory.

    Older transcribers may only have text. A sidecar adds timings for readers
    without changing notification targets, the transcript or the selected editor.
    """
    from quill.core.windows_dictation.file_transcript import FileTranscript

    if not isinstance(transcript, FileTranscript):
        return
    from quill.core.transcription.recording_result import keep_recording

    keep_recording(path, text, transcript, title, job)


def read_source_text(path: Path) -> str:
    """Bound and decode all transcript inputs, including saved recording results."""
    try:
        with path.open("rb") as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
        if len(data) > MAX_FILE_BYTES:
            raise TranscriptFormatError("Choose a transcript no larger than 32 MB.")
        text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    except FileNotFoundError as error:
        raise TranscriptFormatError("That transcript is no longer available.") from error
    except OSError as error:
        raise TranscriptFormatError(
            "Could not open this transcript. Check that you can read the file."
        ) from error
    except UnicodeError as error:
        raise TranscriptFormatError(
            "Could not read this transcript. Choose a UTF-8 file."
        ) from error
    if not text.strip() or "\x00" in text:
        raise TranscriptFormatError("Choose a transcript containing readable text.")
    return text


def from_file(path: Path) -> ReaderSession:
    """Load the user's chosen source, keeping edits separate from that source."""
    text = read_source_text(path)
    if path.suffix.lower() == ".txt":
        return from_text(text, path.stem, path)
    store = reader_store.for_file(path, text)
    if path.suffix.lower() == ".json":
        try:
            source = json.loads(text)
            if isinstance(source, dict) and ("schema" in source or "turns" in source):
                doc = TranscriptDocument.from_dict(source)
                if not doc.turns:
                    raise TranscriptFormatError("The transcript contains no speech.")
                if not doc.meta.title:
                    doc = replace(doc, meta=replace(doc.meta, title=path.stem))
                return ReaderSession.open(doc, store=store)
            rows = parse_json_cues(source)
        except (TypeError, ValueError, OverflowError, RecursionError) as exc:
            raise TranscriptFormatError("Choose a valid QUILL or podcast JSON transcript.") from exc
    elif path.suffix.lower() in (".srt", ".vtt", ".webvtt"):
        rows = parse_vtt_or_srt_cues(text)
    else:
        raise TranscriptFormatError("Choose a VTT, SRT, JSON or plain text transcript.")
    return from_recording(rows, title=path.stem, store=store)
