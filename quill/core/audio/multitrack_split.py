"""Split a specifically selected multichannel file into local mono WAV tracks."""

from __future__ import annotations

import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path

from quill.core.audio.ffmpeg_live import LiveHooks, LiveResult, run_ffmpeg_live
from quill.core.audio.media_probe import MediaInfo, probe
from quill.core.audio.multitrack_mix import LocalMixError
from quill.core.audio.multitrack_preview import Cancellation


def channel_count(info: MediaInfo) -> int:
    if len(info.audio) != 1:
        raise LocalMixError(
            "Splitting needs one readable audio stream; multiple streams are not split."
        )
    count = info.audio[0].channels
    if not 2 <= count <= 32:
        raise LocalMixError("Splitting needs between 2 and 32 channels in one audio stream.")
    return count


def channel_command(ffmpeg: str, source: Path, index: int, target: Path) -> list[str]:
    if not 0 <= index < 32:
        raise LocalMixError("That channel number is outside the supported range.")
    return [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
        "-map",
        "0:a:0",
        "-af",
        f"pan=mono|c0=c{index}",
        "-c:a",
        "pcm_s24le",
        "-n",
        str(target),
    ]


def split_channels(
    ffmpeg: str,
    source: Path,
    *,
    cancel: Cancellation | None,
    inspect: Callable[[Path], MediaInfo] = probe,
    run: Callable[..., LiveResult] = run_ffmpeg_live,
    on_progress: Callable[[str], None] = lambda _words: None,
) -> tuple[Path, ...]:
    info = inspect(source)
    count = channel_count(info)
    if cancel is not None and cancel.is_cancelled():
        raise LocalMixError("Split stopped. Nothing was saved.")
    folder = Path(tempfile.mkdtemp(prefix="QUILL channel split-", dir=source.parent))
    results: list[Path] = []
    try:
        for index in range(count):
            if cancel is not None and cancel.is_cancelled():
                raise LocalMixError("Split stopped. Nothing was saved.")
            target = folder / f"Channel {index + 1:02d}.wav"
            on_progress(f"Splitting channel {index + 1} of {count}.")
            outcome = run(
                channel_command(ffmpeg, source, index, target),
                duration_s=info.duration_s,
                hooks=LiveHooks(cancel=cancel),
                timeout_seconds=3600,
            )
            if outcome.cancelled or (cancel is not None and cancel.is_cancelled()):
                raise LocalMixError("Split stopped. Nothing was saved.")
            if outcome.returncode or not target.is_file() or target.stat().st_size <= 44:
                raise LocalMixError(f"Could not save channel {index + 1}. Nothing was saved.")
            results.append(target)
        return tuple(results)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
