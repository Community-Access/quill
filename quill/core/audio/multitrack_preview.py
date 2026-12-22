"""Short, local-only preview of the tracks selected in the Auphonic editor."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Protocol

from quill.core.audio.ffmpeg_live import LiveHooks, LiveResult, run_ffmpeg_live
from quill.core.audio.multitrack_mix import LocalMixError, track_filters
from quill.core.publish.auphonic_tracks import TrackPlan

PREVIEW_SECONDS = 15
EXPLANATION = (
    "The selected tracks are heard together, or one track alone. Other tracks are silent. "
    "This local sample approximates the chosen gain, pan and supported local effects. "
    "It does not reproduce Auphonic processing, start offsets, sync, ducking or final "
    "mix loudness. Nothing is uploaded, and the source files are not changed."
)


def preview_command(
    ffmpeg: str, paths: Sequence[Path], tracks: Sequence[TrackPlan], output: Path
) -> tuple[list[str], list[str]]:
    if not paths or len(paths) != len(tracks):
        raise LocalMixError("Choose at least one track to hear.")
    if len(paths) > 32:
        raise LocalMixError("Choose no more than 32 tracks to hear.")
    command = [ffmpeg, "-hide_banner", "-loglevel", "error"]
    filters = []
    notes = []
    for index, (path, track) in enumerate(zip(paths, tracks, strict=True)):
        settings = replace(track.settings, offset_seconds=None, keep_offset=None)
        problems = settings.problems()
        if problems:
            raise LocalMixError(f"{track.track_id}: " + " ".join(problems))
        chain, warnings = track_filters(replace(track, settings=settings))
        notes.extend(warnings)
        command.extend(("-t", str(PREVIEW_SECONDS), "-i", str(path)))
        filters.append(f"[{index}:a:0]{','.join(chain)}[track{index}]")
    labels = "".join(f"[track{i}]" for i in range(len(tracks)))
    mix = f"amix=inputs={len(tracks)}:normalize=1," if len(tracks) > 1 else ""
    filters.append(f"{labels}{mix}alimiter=limit=0.95[out]")
    command.extend((
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-t",
        str(PREVIEW_SECONDS),
        "-c:a",
        "pcm_s16le",
        "-n",
        str(output),
    ))
    return command, list(dict.fromkeys(notes))


class Cancellation(Protocol):
    def is_cancelled(self) -> bool: ...


def render_selection(
    ffmpeg: str,
    paths: Sequence[Path],
    tracks: Sequence[TrackPlan],
    output: Path,
    *,
    cancel: Cancellation | None,
    run: Callable[..., LiveResult] = run_ffmpeg_live,
) -> list[str]:
    command, notes = preview_command(ffmpeg, paths, tracks, output)
    completed = run(
        command, duration_s=PREVIEW_SECONDS, hooks=LiveHooks(cancel=cancel), timeout_seconds=60
    )
    if completed.cancelled or completed.returncode or not output.is_file():
        output.unlink(missing_ok=True)
        if completed.cancelled:
            raise LocalMixError("Preview stopped. Nothing was saved.")
        raise LocalMixError("The local preview could not be prepared.")
    return notes
