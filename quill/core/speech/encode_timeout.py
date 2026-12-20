"""How long an ffmpeg encode may run: long enough for the audio it is given (#2373).

wx-free, strict-typed, and tool-free: the length comes from the WAV header or,
failing that, the file size, so no ffprobe run is needed to set a timeout. A
fixed ten-minute (or half-hour) ceiling stopped a healthy encode of a long book
part-way; a hung ffmpeg is still stopped, just later for longer audio.
"""

from __future__ import annotations

import wave
from pathlib import Path

__all__ = [
    "ENCODE_TIMEOUT_FLOOR_S",
    "encode_timeout_seconds",
    "estimate_duration_ms",
    "timeout_for",
]

#: The fixed ceiling encodes used to have, kept as the floor.
ENCODE_TIMEOUT_FLOOR_S = 600.0

#: A healthy encode runs far faster than real time even on a slow machine, so
#: the recording's own length is a generous ceiling.
_REALTIME_FACTOR = 1.0

#: Lowest plausible byte rates, used when a file's length cannot be read from
#: its header: they over-estimate the duration, so the timeout errs long.
_MIN_PCM_BYTES_PER_S = 8000 * 2  # 8 kHz mono 16-bit
_MIN_COMPRESSED_BYTES_PER_S = 4000  # 32 kbps


def encode_timeout_seconds(duration_ms: int, *, floor: float = ENCODE_TIMEOUT_FLOOR_S) -> float:
    """How long an ffmpeg encode of *duration_ms* of audio may run."""
    return max(float(floor), max(0, int(duration_ms)) / 1000.0 * _REALTIME_FACTOR)


def estimate_duration_ms(path: Path) -> int:
    """*path*'s length without running a tool: the WAV header, else its size.

    Never much of an under-estimate, so a timeout built from it errs long. 0
    when the file cannot be read.
    """
    try:
        size = path.stat().st_size
    except OSError:
        return 0
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as reader:
                rate = reader.getframerate()
                if rate > 0:
                    return int(reader.getnframes() * 1000 / rate)
        except (OSError, EOFError, wave.Error):
            pass
        return int(size * 1000 / _MIN_PCM_BYTES_PER_S)
    return int(size * 1000 / _MIN_COMPRESSED_BYTES_PER_S)


def timeout_for(source: Path, timeout_seconds: float | None) -> float:
    """*timeout_seconds* when the caller chose one, else one sized to *source*."""
    if timeout_seconds is not None:
        return timeout_seconds
    return encode_timeout_seconds(estimate_duration_ms(source))
