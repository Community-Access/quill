"""Prepare a short local excerpt for an explicitly approved Auphonic audition."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from quill.core.audio.ffmpeg_live import LiveHooks, run_ffmpeg_live

AUDITION_SECONDS = 180.0


class Cancellable(Protocol):
    def is_cancelled(self) -> bool: ...


def prepare_sample(ffmpeg: str, source: Path, destination: Path, cancel: Cancellable) -> Path:
    """Decode at most the first three minutes without changing the source."""
    if cancel.is_cancelled():
        raise RuntimeError("The audition was stopped before the excerpt was prepared.")
    result = run_ffmpeg_live(
        [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(source),
            "-t",
            str(int(AUDITION_SECONDS)),
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c:a",
            "pcm_s16le",
            "-n",
            str(destination),
        ],
        duration_s=AUDITION_SECONDS,
        hooks=LiveHooks(cancel=cancel),
        timeout_seconds=600,
    )
    if result.cancelled:
        raise RuntimeError("The audition was stopped while preparing the excerpt.")
    if result.returncode != 0:
        raise RuntimeError(f"Could not prepare the audition excerpt: {result.stderr.strip()}")
    if not destination.is_file() or destination.stat().st_size <= 44:
        raise RuntimeError("The audition excerpt contains no sound.")
    return destination
