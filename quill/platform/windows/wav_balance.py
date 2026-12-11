"""Which ear a recorded source is in, measured from its own WAV parts (REC-021).

The spoken check warns before recording (``capture_health.one_sided``); this
is the after-check's half (drop.md G7), so the verification report catches a
source that went one-sided during the take: a stereo program playing in one
channel, or an interface input wired to one side. A mono WAV, or one whose two
channels match (Capture records the microphone centred), is never one-sided.
"""

from __future__ import annotations

import wave
from collections.abc import Iterable
from pathlib import Path

from quill.platform.windows.capture_health import one_sided


def channel_squares(path: Path) -> tuple[float, float, int]:
    """Each channel's sum of squared samples, and the samples per channel.

    ``(0, 0, 0)`` for anything that is not 16-bit stereo.
    """
    import numpy as np

    left = right = 0.0
    count = 0
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 2 or handle.getsampwidth() != 2:
            return 0.0, 0.0, 0
        rate = handle.getframerate() or 48000
        while True:
            block = handle.readframes(rate)
            if not block:
                break
            samples = np.frombuffer(block, dtype=np.int16).astype(np.float64)
            pairs = samples[: samples.size - samples.size % 2].reshape(-1, 2)
            left += float(np.sum(pairs[:, 0] ** 2))
            right += float(np.sum(pairs[:, 1] ** 2))
            count += int(pairs.shape[0])
    return left, right, count


def one_ear_of_wavs(paths: Iterable[Path]) -> str:
    """``"left"`` or ``"right"`` across every part of one source, else ``""``."""
    left = right = 0.0
    count = 0
    for path in paths:
        part_left, part_right, part_count = channel_squares(path)
        left, right, count = left + part_left, right + part_right, count + part_count
    return one_sided(left, right, count) if count else ""
