"""Cutting a recording into Gemini-sized pieces at its silences.

Gemini Transcribe 1 names speakers reliably only on **15 minutes or less per
request**; past that, Google's model card warns of "speaker over-splitting"
and an independent test lost a whole speaker's words without an error. So
with speakers on, QUILL sends pieces of **14 minutes or less** (a minute of
margin under Google's limit), cut where nobody is speaking, each overlapping
the next by about five seconds so a word at a cut is heard whole by one piece
or the other.

The silences come from QUILL's own voice detection: the windowed RMS energy
of :mod:`quill.core.speech.speech_vad`, at its calibration (30 ms windows,
speech at or above RMS 500 of 16-bit full scale), read through the decoded
16 kHz mono WAV a block at a time so an eight-hour recording never sits in
memory. A quiet recording whose floor never drops under that threshold is
read again against its own floor. :data:`SilenceFinder` is the seam where the
Silero detector can stand in later.

:func:`plan_pieces` is pure: durations and silences in, pieces out, and it
asserts the limit rather than trusting itself. wx-free.
"""

from __future__ import annotations

import wave
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.speech.speech_vad import _SPEECH_RMS, _WINDOW_MS, _window_rms_values

__all__ = [
    "GOOGLE_SPEAKER_LIMIT_MS",
    "MAX_PIECE_MS",
    "OVERLAP_MS",
    "Piece",
    "SilenceFinder",
    "find_silences",
    "plan_pieces",
    "silences_from_rms",
    "wav_duration_ms",
    "write_piece",
]

#: Google's own ceiling for a request with speakers on. Never reached.
GOOGLE_SPEAKER_LIMIT_MS = 15 * 60 * 1000
#: The longest piece QUILL sends with speakers on.
MAX_PIECE_MS = 14 * 60 * 1000
#: How much consecutive pieces share, centred on the cut.
OVERLAP_MS = 5000
#: A gap in speech shorter than this is a breath, not a place to cut.
MIN_SILENCE_MS = 300

#: Finds the silences in a 16 kHz mono WAV: ``(start_ms, end_ms)`` pairs.
SilenceFinder = Callable[[Path], list[tuple[int, int]]]

_BLOCK_WINDOWS = 2000  # one minute of 30 ms windows per read


@dataclass(frozen=True, slots=True)
class Piece:
    """One request's worth of a recording.

    ``start_ms``/``end_ms`` is what is sent; ``keep_from_ms``/``keep_until_ms``
    is the part whose words this piece is trusted for (the cut points), so
    words in an overlap are kept once.
    """

    index: int
    start_ms: int
    end_ms: int
    keep_from_ms: int
    keep_until_ms: int

    @property
    def length_ms(self) -> int:
        return self.end_ms - self.start_ms


def _best_cut(
    silences: Sequence[tuple[int, int]], low: int, high: int, min_silence_ms: int
) -> int | None:
    """The middle of the longest silence whose middle lies in ``[low, high]``."""
    best: tuple[int, int] | None = None
    for start, end in silences:
        if end - start < min_silence_ms:
            continue
        middle = (start + end) // 2
        if low <= middle <= high:
            score = (end - start, middle)  # longest; the later one on a tie
            if best is None or score > best:
                best = score
    return None if best is None else best[1]


def plan_pieces(
    duration_ms: int,
    silences: Sequence[tuple[int, int]],
    *,
    max_ms: int = MAX_PIECE_MS,
    overlap_ms: int = OVERLAP_MS,
    min_silence_ms: int = MIN_SILENCE_MS,
) -> list[Piece]:
    """Cut ``[0, duration_ms]`` into pieces no longer than *max_ms*.

    Each cut goes in the longest silence in the last third of the room a piece
    has; failing that, anywhere in its second half; failing that (a recording
    with no pause at all), at the latest point that still fits, where the
    overlap is what keeps a word whole. Pieces overlap by *overlap_ms* centred
    on the cut.
    """
    if duration_ms <= 0:
        return []
    if max_ms > GOOGLE_SPEAKER_LIMIT_MS or overlap_ms * 4 >= max_ms:
        raise ValueError("A piece may not be longer than Google's speaker limit.")
    half = overlap_ms // 2
    ordered = sorted(silences)
    pieces: list[Piece] = []
    start = 0
    keep_from = 0
    while duration_ms - start > max_ms:
        latest = start + max_ms - half
        cut = _best_cut(ordered, start + (max_ms * 2) // 3, latest, min_silence_ms)
        if cut is None:
            cut = _best_cut(ordered, start + max_ms // 2, latest, min_silence_ms)
        if cut is None:
            cut = latest
        pieces.append(Piece(len(pieces), start, cut + half, keep_from, cut))
        start = cut - half
        keep_from = cut
    pieces.append(Piece(len(pieces), start, duration_ms, keep_from, duration_ms))
    for piece in pieces:  # the promise, checked rather than trusted
        if piece.length_ms > max_ms:
            raise AssertionError("A planned piece is longer than the speaker limit.")
    return pieces


def _wav_rms(path: Path) -> tuple[list[float], int]:
    """RMS per 30 ms window of a 16-bit mono WAV, read a block at a time."""
    values: list[float] = []
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise ValueError("Silence finding needs a 16-bit mono WAV.")
        rate = wav.getframerate()
        window = max(1, (rate * _WINDOW_MS) // 1000)
        block = window * _BLOCK_WINDOWS
        while True:
            frames = wav.readframes(block)
            count = len(frames) // 2
            if count == 0:
                break
            values.extend(_window_rms_values(frames, count, window))
    return values, _WINDOW_MS


def _quiet_runs(
    values: Sequence[float], window_ms: int, threshold: float, min_silence_ms: int
) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    run_start: int | None = None
    for index, value in enumerate([*values, threshold + 1.0]):
        if value < threshold:
            if run_start is None:
                run_start = index
        elif run_start is not None:
            if (index - run_start) * window_ms >= min_silence_ms:
                runs.append((run_start * window_ms, index * window_ms))
            run_start = None
    return runs


def silences_from_rms(
    values: Sequence[float],
    window_ms: int = _WINDOW_MS,
    *,
    min_silence_ms: int = MIN_SILENCE_MS,
) -> list[tuple[int, int]]:
    """Silences in a list of window RMS values (pure).

    First at :mod:`speech_vad`'s speech threshold; when that finds none (a
    recording with a noise floor or music under it), against the recording's
    own floor: twice its tenth-percentile window.
    """
    runs = _quiet_runs(values, window_ms, _SPEECH_RMS, min_silence_ms)
    if runs or not values:
        return runs
    ranked = sorted(values)
    floor = ranked[len(ranked) // 10]
    return _quiet_runs(values, window_ms, max(floor * 2.0, 1.0), min_silence_ms)


def find_silences(wav_path: Path) -> list[tuple[int, int]]:
    """The silences in a decoded recording, as ``(start_ms, end_ms)``."""
    values, window_ms = _wav_rms(wav_path)
    return silences_from_rms(values, window_ms)


def write_piece(wav_path: Path, piece: Piece, out_path: Path) -> Path:
    """Copy *piece*'s span of a WAV to *out_path*, a block at a time."""
    with wave.open(str(wav_path), "rb") as source:
        rate = source.getframerate()
        first = (piece.start_ms * rate) // 1000
        last = min(source.getnframes(), (piece.end_ms * rate) // 1000)
        source.setpos(min(first, source.getnframes()))
        with wave.open(str(out_path), "wb") as out:
            out.setnchannels(source.getnchannels())
            out.setsampwidth(source.getsampwidth())
            out.setframerate(rate)
            remaining = max(0, last - first)
            while remaining > 0:
                frames = source.readframes(min(remaining, rate * 60))
                if not frames:
                    break
                out.writeframes(frames)
                remaining -= len(frames) // (source.getsampwidth() * source.getnchannels())
    return out_path


def wav_duration_ms(wav_path: Path) -> int:
    """A WAV's length in milliseconds, from its header."""
    with wave.open(str(wav_path), "rb") as wav:
        rate = wav.getframerate()
        return (wav.getnframes() * 1000) // rate if rate else 0
