"""Run a local multitrack mixdown: two loudness passes, progress, stop, clean-up (#2200).

The graph and commands come from :mod:`quill.core.audio.multitrack_mix`; this
module runs them with :func:`quill.core.audio.ffmpeg_live.run_ffmpeg_live` (an
argv list, never a shell, a timeout, and a stop that kills ffmpeg at once).

Guarantees:

* **Nothing is overwritten.** The result is written to a temporary folder made
  beside the sources, then moved to a name that does not exist
  (:func:`quill.core.safe_paths.unique_path`: ``... - Local mix (2).wav``).
* **A stop or a failure leaves nothing behind.** The temporary folder is
  removed whatever happens; a stopped run reports ``cancelled`` and no files.
* **No network.** ffmpeg reads local files and writes local files.

wx-free. Progress is reported through ``on_progress(text, fraction)`` on the
calling (worker) thread; the UI marshals it with ``wx.CallAfter``.
"""

from __future__ import annotations

import logging
import os
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.audio.ffmpeg_live import LiveHooks, run_ffmpeg_live
from quill.core.audio.multitrack_mix import (
    LocalMixError,
    MixJob,
    build_graph,
    loudnorm_filter,
    measure_command,
    mix_command,
    output_format,
    output_stem,
    track_export_command,
)
from quill.core.safe_paths import unique_path
from quill.core.speech.loudness import parse_loudnorm_json

_log = logging.getLogger(__name__)

#: A mix of hours of audio is still bounded; a hung ffmpeg is not waited for forever.
_TIMEOUT_SECONDS = 6 * 3600.0

Runner = Callable[..., Any]
Progress = Callable[[str, float], None]


@dataclass(frozen=True, slots=True)
class MixResult:
    """How a run ended, in words and files."""

    ok: bool
    message: str
    files: tuple[Path, ...] = ()
    cancelled: bool = False
    notes: tuple[str, ...] = ()


class _Stop:
    def __init__(self, is_cancelled: Callable[[], bool]) -> None:
        self._is_cancelled = is_cancelled

    def is_cancelled(self) -> bool:
        return bool(self._is_cancelled())


def _finite(measured: dict[str, str]) -> bool:
    try:
        return all(abs(float(v)) < 1e9 for v in measured.values())
    except ValueError:
        return False


def _total_seconds(job: MixJob, probe: Callable[[Path], float] | None) -> float:
    if probe is None:
        return 0.0
    longest = 0.0
    for path, track in zip(job.paths, job.plan.tracks, strict=True):
        try:
            seconds = float(probe(path)) + float(track.settings.offset_seconds or 0.0)
        except Exception:  # noqa: BLE001 - an unknown length only means no percentage
            return 0.0
        longest = max(longest, seconds)
    return longest


def default_probe(path: Path) -> float:
    """A file's length in seconds through ffprobe (``0.0`` when it cannot be read)."""
    from quill.core.audio.media_probe import probe

    return float(probe(path).duration_s)


def run_mix(
    job: MixJob,
    ffmpeg: str,
    *,
    on_progress: Progress = lambda _text, _fraction: None,
    is_cancelled: Callable[[], bool] = lambda: False,
    run: Runner = run_ffmpeg_live,
    probe: Callable[[Path], float] | None = default_probe,
    timeout_seconds: float = _TIMEOUT_SECONDS,
) -> MixResult:
    """Mix *job* and return a :class:`MixResult`; never raises for an ffmpeg failure.

    The steps and their share of the progress bar: measuring loudness (when the
    plan has a loudness target), writing the mix, then each track on its own
    when asked. *run* is injectable so tests can see every command.
    """
    problems = job.problems()
    if problems:
        return MixResult(False, "The mix cannot be made yet: " + " ".join(problems))
    fmt = output_format(job.options.format)
    paths = tuple(p.resolve() for p in job.paths)
    folder = paths[0].parent
    stop = _Stop(is_cancelled)
    hooks_for = _hooks_factory(stop)
    seconds = _total_seconds(job, probe)
    steps = 1 + (1 if _wants_loudness(job) else 0) + len(paths) * int(job.options.export_tracks)
    done = 0

    def report(text: str, inner: float = 0.0) -> None:
        on_progress(text, min(0.99, (done + inner) / steps))

    try:
        work = Path(tempfile.mkdtemp(prefix=".quill-mix-", dir=str(folder)))
    except OSError as error:
        return MixResult(False, f"Could not make a working folder beside the tracks: {error}")
    try:
        label = "Mixing"

        def step_hooks() -> LiveHooks:
            return hooks_for(lambda fraction: report(label, fraction))

        graph = build_graph(job.plan)
        loudness_step: str | None = None
        if graph.loudness is not None:
            target, peak = graph.loudness
            label = "Measuring loudness"
            report(label)
            measuring = build_graph(
                job.plan, loudness_step=loudnorm_filter(target, peak, measure=True)
            )
            live = run(
                measure_command(ffmpeg, paths, measuring.text),
                duration_s=seconds,
                hooks=step_hooks(),
                timeout_seconds=timeout_seconds,
            )
            if getattr(live, "cancelled", False):
                return MixResult(False, "Stopped. Nothing was saved.", cancelled=True)
            if int(live.returncode) != 0:
                return MixResult(False, _failure("measuring the loudness", live))
            measured = parse_loudnorm_json(str(live.stderr or ""))
            # A silent or all-but-silent mix measures as infinite: fall back to the
            # single-pass form rather than feeding ffmpeg a value it refuses.
            if measured is not None and _finite(measured):
                loudness_step = loudnorm_filter(target, peak, measured)
            else:
                loudness_step = loudnorm_filter(target, peak)
            done += 1
        label = "Mixing"
        report(label)
        final = build_graph(job.plan, loudness_step=loudness_step)
        staged = work / f"mix{fmt.extension}"
        live = run(
            mix_command(ffmpeg, paths, final.text, staged, fmt),
            duration_s=seconds,
            hooks=step_hooks(),
            timeout_seconds=timeout_seconds,
        )
        if getattr(live, "cancelled", False):
            return MixResult(False, "Stopped. Nothing was saved.", cancelled=True)
        if int(live.returncode) != 0 or not staged.is_file():
            return MixResult(False, _failure("mixing", live))
        done += 1
        target_path = unique_path(folder, output_stem(paths) + fmt.extension)
        notes = list(final.notes)
        exported: list[tuple[Path, Path]] = []
        if job.options.export_tracks:
            for number, (path, track) in enumerate(zip(paths, job.plan.tracks, strict=True), 1):
                label = f"Saving track {number} of {len(paths)}"
                report(label)
                command, more = track_export_command(
                    ffmpeg, path, track, work / f"track{number:02d}.wav"
                )
                notes += more
                live = run(
                    command,
                    duration_s=seconds,
                    hooks=step_hooks(),
                    timeout_seconds=timeout_seconds,
                )
                if getattr(live, "cancelled", False):
                    return MixResult(False, "Stopped. Nothing was saved.", cancelled=True)
                if int(live.returncode) != 0:
                    return MixResult(False, _failure(f"saving track {number}", live))
                exported.append((work / f"track{number:02d}.wav", path))
                done += 1
        saved = [_place(staged, target_path)]
        for number, (made, _source) in enumerate(exported, 1):
            name = f"{target_path.stem} - Track {number} - {job.plan.tracks[number - 1].track_id}"
            saved.append(_place(made, unique_path(folder, _safe_name(name) + ".wav")))
        on_progress("Done", 1.0)
        message = f"The mix is saved as {saved[0].name} in {folder}."
        if len(saved) > 1:
            message += f" {len(saved) - 1} processed tracks are saved beside it."
        return MixResult(True, message, tuple(saved), notes=tuple(dict.fromkeys(notes)))
    except LocalMixError as error:
        return MixResult(False, str(error))
    except (OSError, ValueError) as error:
        _log.exception("Local mix failed")
        return MixResult(False, f"The mix could not be made: {error}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _wants_loudness(job: MixJob) -> bool:
    try:
        return build_graph(job.plan).loudness is not None
    except LocalMixError:
        return False


def _hooks_factory(stop: _Stop) -> Callable[[Callable[[float], None]], LiveHooks]:
    def make(on_fraction: Callable[[float], None]) -> LiveHooks:
        return LiveHooks(on_fraction=on_fraction, cancel=stop)

    return make


def _failure(doing: str, live: Any) -> str:
    from quill.core.audio.ffmpeg_errors import explain_failure

    reason = explain_failure(str(getattr(live, "stderr", "") or ""))
    return f"Stopped while {doing}: {reason}"


def _safe_name(name: str) -> str:
    return "".join("_" if c in '<>:"/\\|?*' else c for c in name).strip(" .")


def _place(staged: Path, target: Path) -> Path:
    """Move a finished file to its final name; ``os.replace`` is atomic on one volume."""
    os.replace(staged, target)
    return target
