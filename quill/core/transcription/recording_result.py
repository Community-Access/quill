"""Shape a completed recording once for every host, on the queue worker."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from quill.core.podcasts import transcripts
from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.transcription import build, reader_store
from quill.core.transcription.document import Section, TranscriptDocument, TranscriptMeta

if TYPE_CHECKING:
    from pathlib import Path

    from quill.core.transcription.recording_output import Episode, RecordingOutput
    from quill.core.windows_dictation.file_transcribe import FileJob
    from quill.core.windows_dictation.file_transcript import FileTranscript


def _sections(
    path: Path, output: RecordingOutput, cues: tuple[TranscriptCue, ...], total: int
) -> tuple[Section, ...]:
    if output.sections == "none":
        return ()
    episode = output.episode
    if output.sections == "find":
        from quill.core.podcasts.chapter_segment import TimedCue, segment_transcript

        # The segmenter works in recording time. Convert back to absolute
        # episode positions only when returning a single chapter to Cast.
        offset = (episode.start_ms or 0) if episode else 0
        timed = (TimedCue(c.start_ms - offset, c.text, c.end_ms - offset) for c in cues)
        found = segment_transcript(timed, total_ms=total)
        return tuple(Section(c.title, c.start_ms + offset, "detected") for c in found)
    if episode:
        if episode.start_ms is not None:
            return (Section(episode.title, episode.start_ms),)
        if episode.chapters:
            return tuple(
                Section(name or f"Chapter {i}", start)
                for i, (start, name) in enumerate(episode.chapters, 1)
            )
    from quill.core.podcasts.chapter_sources import read_file_chapters

    return tuple(
        Section(c.title or f"Chapter {i}", c.start_ms)
        for i, c in enumerate(read_file_chapters(path), 1)
    )


def _cast_store(show_id: str, guid: str, vtt: str) -> reader_store.TranscriptStore:
    return reader_store.for_key(f"cast-recording:{show_id}:{guid}", vtt)


def cast_recording(
    show_id: str, guid: str, vtt: str
) -> tuple[TranscriptDocument | None, tuple[TranscriptCue, ...], reader_store.TranscriptStore]:
    """Only reuse the recording's chapters and names for the matching cached VTT."""
    store = _cast_store(show_id, guid, vtt)
    doc, cues = store.load_source()
    return doc, cues, store


def _cache(episode: Episode, doc: TranscriptDocument, cues: tuple[TranscriptCue, ...]) -> None:
    """Use Cast's existing flat search and timed clip caches, both best effort APIs."""
    show_id, guid = episode.show_id, episode.key
    text, vtt = transcripts.cues_to_text(cues), transcripts.cues_to_vtt(cues)
    transcripts.save_cached_transcript_vtt(show_id, guid, vtt)
    if transcripts.load_cached_transcript_vtt(show_id, guid) != vtt:
        raise OSError("Cast could not save the timed transcript.")
    transcripts.save_cached_transcript(show_id, guid, text)
    if transcripts.load_cached_transcript(show_id, guid) != text:
        raise OSError("Cast could not save the searchable transcript.")
    _cast_store(show_id, guid, vtt).save(doc, cues=cues)


def structure(
    transcript: FileTranscript, title: str, job: FileJob | None
) -> tuple[TranscriptDocument, tuple[TranscriptCue, ...]]:
    """Use episode time for Cast and recording time for every other caller."""
    cues = transcript.cues()
    output = getattr(job, "output", None)
    episode = output.episode if output else None
    total = round(transcript.audio_seconds * 1000)
    offset = (episode.start_ms or 0) if episode else 0
    if offset:
        cues = tuple(
            replace(c, start_ms=c.start_ms + offset, end_ms=c.end_ms + offset) for c in cues
        )
    meta = TranscriptMeta(
        title=episode.title if episode else title,
        show=episode.show if episode else "",
        automatic=True,
        duration_ms=total + offset,
        language=("en" if job.translate else job.language) if job else "",
        engine=job.model if job else "",
    )
    sections = _sections(job.path, output, cues, total) if job and output else ()
    doc = build.from_cues(
        cues,
        meta=meta,
        sections=sections,
        options=build.BuildOptions(back_channels="keep", split_at_sections=True),
    )
    return doc, cues


def keep_recording(
    path: Path, text: str, transcript: FileTranscript, title: str, job: FileJob | None
) -> None:
    doc, cues = structure(transcript, title, job)
    episode = job.output.episode if job and job.output else None
    if doc.turns:
        reader_store.for_file(path, text).save(doc, cues=cues)
        if episode:
            _cache(episode, doc, cues)
