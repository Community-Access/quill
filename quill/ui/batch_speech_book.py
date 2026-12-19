"""Audiobook assembly for Batch Export to Speech Audio (the book step).

Moved out of :mod:`quill.ui.batch_speech_runner` so that module stays within its
size budget (GATE-11). :func:`assemble_book` runs on the batch worker thread and
forwards the run's cancel event to the core build, so Cancel stops polish and
the encode rather than waiting out up to 30 minutes of ffmpeg (#2896).
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from quill.ui.audio_studio.request import BatchSpeechRequest

__all__ = ["assemble_book", "book_output_path"]


def book_output_path(req: BatchSpeechRequest) -> Path:
    """Where the assembled audiobook is written (explicit path, or named from folder)."""
    if req.book_output_path.strip():
        return Path(req.book_output_path).with_suffix(f".{req.book_format}")
    folder = req.source_folder
    return folder / f"{folder.name}.{req.book_format}"


def assemble_book(
    req: BatchSpeechRequest,
    audio_files: list[Path],
    log: Any,
    *,
    plan: list[tuple[str, list[str]]] | None = None,
    cancel_event: threading.Event | None = None,
) -> str:
    """Combine *audio_files* into one chaptered audiobook; return a summary line.

    When *plan* is given (the user reviewed/edited chapters) it drives the chapter
    titles and any merges; otherwise one filename-derived chapter per file is used.
    """
    from quill.core.speech.audiobook import (
        build_audiobook,
        build_chapter_list,
        chapters_from_plan,
        estimate_output,
        find_cover,
        format_size,
        preflight_check,
        probe_stream_stats,
        verify_audiobook,
        write_book_sidecars,
    )
    from quill.core.speech.ffmpeg import AudioMetadata

    out = book_output_path(req)
    # Never fold a previously built book (or this run's own target) back in as a chapter.
    sources = [p for p in audio_files if p.is_file() and p.resolve() != out.resolve()]
    if not sources:
        log.log("Audiobook: no audio files to assemble.")
        return "audiobook skipped (no audio found)"
    if plan is not None:
        chapters = chapters_from_plan([(title, [Path(p) for p in paths]) for title, paths in plan])
    else:
        chapters = build_chapter_list(sources)
    cover_text = req.book_cover_path.strip()
    cover = Path(cover_text) if cover_text else find_cover(req.source_folder)
    metadata = AudioMetadata(
        album=req.book_title or req.source_folder.name,
        artist=req.book_author,
        album_artist=req.book_narrator or req.book_author,
        genre=req.book_genre,
        year=req.book_year,
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    # Pre-flight: mixed stream shapes are fine (the build re-encodes) but the
    # user should hear about them in the log before a long run.
    preflight = preflight_check([probe_stream_stats(p) for c in chapters for p in c.all_paths])
    for note in preflight.notes:
        log.log(f"Audiobook pre-flight: {note}")
    total_ms, est_bytes = estimate_output(chapters)
    log.log(
        f"Audiobook: assembling {len(chapters)} chapter(s) -> {out.name} "
        f"({req.book_format}, about {total_ms // 60000} min, ~{format_size(est_bytes)})"
    )
    result = build_audiobook(
        chapters,
        out,
        output_format=req.book_format,
        metadata=metadata,
        cover=cover if (cover and cover.is_file()) else None,
        acx_normalize=req.book_acx_normalize,
        trim_silence_files=req.trim_silence_files,
        fade_in_ms=req.book_fade_in_ms,
        fade_out_ms=req.book_fade_out_ms,
        tempo=req.book_tempo,
        on_progress=lambda m: log.log(f"Audiobook: {m}"),
        cancel_event=cancel_event,
    )
    for note in result.notes:
        log.log(f"Audiobook: {note}")
    try:
        for sidecar in write_book_sidecars(out, chapters, title=req.book_title):
            log.log(f"Audiobook sidecar: {sidecar.name}")
    except OSError as exc:  # sidecars are best-effort artifacts
        log.log(f"Audiobook sidecars not written: {exc}")
    # Post-build read-back: report what a player will actually see.
    verdict = verify_audiobook(out, expected_chapters=result.chapter_count)
    if verdict.ok and not result.notes:
        verified = f"verified {verdict.chapter_count} chapters"
    else:
        verified = " ".join([*result.notes, *verdict.issues]).rstrip(".") or "verification failed"
    log.log(f"Audiobook built: {result.output_path} ({verified})")
    return f"audiobook {out.name} ({verified})"
