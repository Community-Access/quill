"""Local, bounded encoding and comparison of a Converter queue item's picture."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol

from PIL import Image

from quill.core.ai.picture_prep import frame_command
from quill.core.audio.convert import ConversionJob, ConversionSpec, build_convert_command
from quill.core.audio.formats import VIDEO_OUTPUT_FORMATS
from quill.core.audio.media_probe import MediaInfo, build_probe_command, describe, parse_probe_json
from quill.core.media.ffmpeg_run import FfmpegRun, run_ffmpeg_cancellable


def retention_warnings(info: MediaInfo, spec: ConversionSpec) -> list[str]:
    """Known track selection from Converter's explicit stream maps."""
    profile = VIDEO_OUTPUT_FORMATS.get(spec.fmt)
    warnings = []
    if not profile and info.video:
        warnings.append("The selected audio format drops the picture.")
    if profile and not profile.all_audio_tracks and len(info.audio) > 1:
        warnings.append("Only the first audio track will be kept.")
    if (not profile or not profile.keep_subtitles or not spec.keep_subtitles) and any(
        track.kind == "subtitle" for track in info.streams
    ):
        warnings.append("Subtitle tracks will be dropped.")
    if profile and len(info.video) > 1:
        warnings.append("Only the first video track will be kept.")
    return warnings


@dataclass(frozen=True)
class PictureComparison:
    source: bytes
    converted: bytes
    report: str


class PreviewRunner(Protocol):
    def __call__(
        self, args: Sequence[str], *, timeout_seconds: float, cancelled: Callable[[], bool]
    ) -> FfmpegRun | None: ...


def compare_picture(
    ffmpeg: str,
    ffprobe: str,
    source: Path,
    spec: ConversionSpec,
    moment: float,
    cancelled: Callable[[], bool],
    *,
    runner: PreviewRunner = run_ffmpeg_cancellable,
) -> PictureComparison:
    """Compare the first frame of a bounded encode with its source timeline position."""
    if not spec.is_video() or spec.copy_video or spec.exact_optilab:
        raise ValueError(
            "Picture comparison requires a video re-encode with local encoder settings."
        )
    start = spec.start_s + moment
    if not math.isfinite(start) or moment < 0 or (spec.end_s and start >= spec.end_s):
        raise ValueError("Choose a time inside the trimmed output.")

    def run(args: list[str]) -> FfmpegRun:
        if cancelled():
            raise InterruptedError("Picture preview stopped.")
        result = runner(
            [args[0], "-protocol_whitelist", "file,pipe", *args[1:]],
            timeout_seconds=60,
            cancelled=cancelled,
        )
        if result is None or cancelled():
            raise InterruptedError("Picture preview stopped.")
        if result.returncode:
            raise ValueError(result.stderr.strip() or "The media tool could not read this file.")
        return result

    def inspect(path: Path) -> MediaInfo:
        info = parse_probe_json(path, run(build_probe_command(ffprobe, path)).stdout)
        if not info.video:
            raise ValueError("No readable video track was found.")
        return info

    original = inspect(source)
    if original.duration_s and start >= original.duration_s:
        raise ValueError("The selected time is past the end of the source.")
    end = min(start + 2, spec.end_s or start + 2)
    with TemporaryDirectory(prefix="quill-converter-picture-") as folder:
        scratch = Path(folder)
        output = scratch / ("converted" + spec.output_extension())
        job = ConversionJob(source, output, replace(spec, start_s=start, end_s=end))
        run(build_convert_command(ffmpeg, job))
        converted = inspect(output)

        def frame(path: Path, time: float, name: str, width: int) -> bytes:
            target = scratch / name
            args = frame_command(ffmpeg, path, time, target, min(width, 960))
            args[args.index("-i") - 1] = str(time)
            args[args.index("-frames:v") : args.index("-frames:v")] = ["-map", "0:V:0"]
            run(args)
            with Image.open(target) as picture:
                picture.verify()
            return target.read_bytes()

        before = frame(source, start, "source.png", original.video[0].width)
        after = frame(output, 0, "converted.png", converted.video[0].width)
        lost = Counter(s.kind for s in original.streams) - Counter(
            s.kind for s in converted.streams
        )
        lines = [
            f"Source at {start:g} seconds. Converted timeline at {moment:g} seconds.",
            "Source properties",
            *describe(original),
            "Encoded sample properties",
            *describe(converted),
        ]
        lines.extend(f"Warning: sample has {n} fewer {kind} track(s)." for kind, n in lost.items())
        return PictureComparison(before, after, "\n".join(lines))
