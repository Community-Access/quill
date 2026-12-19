"""Head/tail silence trim without ``areverse`` (#3386).

The pure bound rules run everywhere. With ffmpeg present, a generated file is
trimmed both ways -- the old ``silenceremove``/``areverse`` filter and the new
detect-then-``atrim`` path -- and the ends, length and kept speech compared.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path

import pytest

from quill.core.speech import silence
from quill.core.speech.ffmpeg import ffmpeg_available, find_ffmpeg
from quill.core.speech.silence import (
    parse_log_duration_s,
    parse_silence_log,
    silence_trim_bounds,
)

_RATE = 22050


def test_leading_and_trailing_silence_are_cut_to_the_allowance() -> None:
    silences = [(0.0, 2.0), (5.0, 6.0), (8.0, 10.5)]
    assert silence_trim_bounds(silences, 10.5, keep_s=0.35) == pytest.approx((1.65, 8.35))


def test_inner_pauses_and_short_edges_are_left_alone() -> None:
    # No silence at either edge: nothing is cut, the inner pause stays.
    assert silence_trim_bounds([(5.0, 6.0)], 10.0, keep_s=0.35) == (0.0, 10.0)
    assert silence_trim_bounds([], 10.0, keep_s=0.35) == (0.0, 10.0)


def test_a_trailing_silence_logged_without_an_end_still_counts() -> None:
    log = "silence_start: 0\nsilence_end: 1.0\nsilence_start: 7.5\n"
    pairs = parse_silence_log(log)
    assert silence_trim_bounds(pairs, 9.0, keep_s=0.35) == pytest.approx((0.65, 7.85))


def test_an_all_silent_file_keeps_only_the_allowance() -> None:
    assert silence_trim_bounds([(0.0, 4.0)], 4.0, keep_s=0.35) == (0.0, 0.35)


def test_duration_is_read_from_the_ffmpeg_log() -> None:
    assert parse_log_duration_s("  Duration: 01:02:03.50, bitrate: 352 kb/s") == 3723.5
    assert parse_log_duration_s("no duration here") == 0.0


def _segment(kind: str, seconds: float, freq: float = 440.0) -> list[int]:
    count = int(_RATE * seconds)
    if kind == "silence":
        return [0] * count
    return [int(12000 * math.sin(2 * math.pi * freq * n / _RATE)) for n in range(count)]


def _write(path: Path, samples: list[int]) -> None:
    import struct

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_RATE)
        w.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def _read(path: Path) -> tuple[int, list[int]]:
    import struct

    with wave.open(str(path), "rb") as w:
        rate, n = w.getframerate(), w.getnframes()
        return rate, list(struct.unpack(f"<{n}h", w.readframes(n)))


def _first_and_last_loud(samples: list[int]) -> tuple[int, int]:
    loud = [i for i, v in enumerate(samples) if abs(v) > 300]
    return loud[0], loud[-1]


@pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")
def test_streaming_trim_matches_the_old_reverse_filter(tmp_path: Path) -> None:
    from quill.core.media.ffmpeg_run import run_ffmpeg

    source = tmp_path / "speech.wav"
    _write(
        source,
        _segment("silence", 2.0)
        + _segment("tone", 3.0)
        + _segment("silence", 1.0)
        + _segment("tone", 2.0, 660.0)
        + _segment("silence", 2.5),
    )
    new = silence.trim_silence(source, tmp_path / "new.wav")

    old = tmp_path / "old.wav"
    remove = "silenceremove=start_periods=1:start_threshold=-45.0dB:start_silence=0.35"
    ffmpeg = find_ffmpeg()
    assert ffmpeg is not None
    done = run_ffmpeg(
        [ffmpeg, "-hide_banner", "-nostdin", "-i", str(source), "-af",
         f"{remove},areverse,{remove},areverse", "-y", str(old)],
        timeout_seconds=120.0,
    )  # fmt: skip
    assert done.returncode == 0

    rate_new, new_samples = _read(new)
    rate_old, old_samples = _read(old)
    assert rate_new == rate_old == _RATE
    # Same length to within 20 ms: 10.5 s in, about 6.7 s out either way.
    assert abs(len(new_samples) - len(old_samples)) <= _RATE // 50
    assert abs(len(new_samples) / _RATE - 6.7) <= 0.02
    # The speech is where it was in the old result: 0.35 s of lead-in kept,
    # 0.35 s of tail kept, the 1 s inner pause untouched.
    first_new, last_new = _first_and_last_loud(new_samples)
    first_old, last_old = _first_and_last_loud(old_samples)
    assert abs(first_new - first_old) <= _RATE // 50
    assert abs((len(new_samples) - last_new) - (len(old_samples) - last_old)) <= _RATE // 50
    inner_gap = [
        i for i in range(first_new, last_new) if all(abs(v) <= 300 for v in new_samples[i : i + 2])
    ]
    assert len(inner_gap) >= int(_RATE * 0.95)


@pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg not installed")
def test_a_file_with_no_edge_silence_keeps_its_length(tmp_path: Path) -> None:
    source = tmp_path / "tight.wav"
    _write(source, _segment("tone", 1.5) + _segment("silence", 0.8) + _segment("tone", 1.0))
    out = silence.trim_silence(source, tmp_path / "out.wav")
    _rate, samples = _read(out)
    assert abs(len(samples) - int(_RATE * 3.3)) <= _RATE // 100
