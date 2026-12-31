"""Prepare a bounded local recognition sample without opening another stream."""

from __future__ import annotations

import logging
import subprocess
import wave
from enum import Enum
from pathlib import Path

_log = logging.getLogger(__name__)
MIN_SECONDS = 10


class CaptureStatus(Enum):
    READY = "ready"
    SHORT = "short"
    FAILED = "failed"


def prepare_sample(source: Path, output: Path, seconds: int) -> CaptureStatus:
    """Decode a local Matroska cache dump to a provider-compatible PCM WAV.

    A successful mpv command alone doesn't prove it wrote audio packets.
    Limit decoded audio to the requested duration and never permit network
    protocols in the decoder. Run this on the recognition worker.
    """
    from quill.core.speech.ffmpeg import find_ffmpeg
    from quill.stability.safe_subprocess import run_subprocess_safely

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return CaptureStatus.FAILED
    try:
        if not source.is_file() or source.stat().st_size == 0:
            return CaptureStatus.FAILED
        result = run_subprocess_safely(
            [
                ffmpeg,
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-protocol_whitelist",
                "file",
                "-f",
                "matroska",
                "-i",
                str(source),
                "-map",
                "0:a:0",
                "-vn",
                "-sn",
                "-dn",
                "-t",
                str(seconds),
                "-ac",
                "1",
                "-ar",
                "16000",
                "-c:a",
                "pcm_s16le",
                "-y",
                str(output),
            ],
            timeout_seconds=20,
        )
        if result.returncode:
            return CaptureStatus.FAILED
        with wave.open(str(output), "rb") as audio:
            frames = audio.getnframes()
            rate = audio.getframerate()
            # Confirm actual PCM bytes, not merely a WAV header.
            data = audio.readframes(frames)
            if not data or len(data) != frames * audio.getsampwidth() * audio.getnchannels():
                return CaptureStatus.FAILED
            if frames < rate * MIN_SECONDS:
                return CaptureStatus.SHORT
    except (OSError, EOFError, wave.Error, subprocess.TimeoutExpired, ValueError):
        _log.warning("Could not decode recognition sample", exc_info=True)
        return CaptureStatus.FAILED
    return CaptureStatus.READY
