"""Chaptered assembly streams to disk and fails early (#2381, #3303).

Headless: a fake synthesizer writes WAVs of generated PCM, so the join, the
format check and the capacity check are proven without any TTS engine.
"""

from __future__ import annotations

import tracemalloc
import wave
from pathlib import Path

import pytest

from quill.core.speech import chapter_assemble
from quill.core.speech.chapter_assemble import (
    AssembleCapacityError,
    AssembleError,
    AssembleFormatError,
    ChapterAssembleOptions,
    assemble_chaptered_audio,
)
from quill.core.speech.earcon import PcmFormat, silence_frames
from quill.core.speech.text_polish import DocumentSection

_FMT = PcmFormat()


def _pcm(seed: int, frames: int) -> bytes:
    """Distinct, non-silent 16-bit mono samples, so a misplaced byte shows."""
    return bytes((seed * 31 + i * 7) % 251 for i in range(frames * 2))


def _write(path: Path, data: bytes, rate: int = _FMT.sample_rate) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data)


def _frames(path: Path) -> bytes:
    with wave.open(str(path), "rb") as w:
        return w.readframes(w.getnframes())


def _sections(n: int) -> list[DocumentSection]:
    return [DocumentSection(f"Part {i}", f"body {i}") for i in range(n)]


def test_streamed_join_matches_the_sections_and_gaps_exactly(tmp_path: Path) -> None:
    written: list[bytes] = []

    def synth(text: str, out: Path) -> None:
        data = _pcm(len(written) + 1, 2205 + 100 * len(written))
        written.append(data)
        _write(out, data)

    options = ChapterAssembleOptions(output_format="wav", article_gap_ms=500)
    result = assemble_chaptered_audio(
        _sections(3), tmp_path / "book.wav", synth, options, work_dir=tmp_path / "w"
    )
    gap = silence_frames(_FMT, 500)
    assert _frames(result.output_path) == written[0] + gap + written[1] + gap + written[2]
    assert [c.start_ms for c in result.chapters][0] == 0
    assert len(result.chapters) == 3


def test_a_section_at_another_rate_stops_the_run_at_that_section(tmp_path: Path) -> None:
    calls: list[str] = []

    def synth(text: str, out: Path) -> None:
        calls.append(text)
        rate = 16000 if len(calls) == 2 else _FMT.sample_rate
        _write(out, _pcm(1, 1000), rate=rate)

    with pytest.raises(AssembleFormatError, match="format mismatch"):
        assemble_chaptered_audio(
            _sections(5),
            tmp_path / "book.wav",
            synth,
            ChapterAssembleOptions(output_format="wav"),
            work_dir=tmp_path / "w",
        )
    # Sections three to five were never synthesized: the mismatch was known at two.
    assert len(calls) == 2
    assert not (tmp_path / "book.wav").exists()


def test_capacity_is_a_different_failure_from_format(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []

    def synth(text: str, out: Path) -> None:
        calls.append(text)
        _write(out, _pcm(2, 10_000))  # 20 KB of audio each

    monkeypatch.setattr(chapter_assemble, "_WAV_MAX_DATA_BYTES", 50_000)
    with pytest.raises(AssembleCapacityError, match="too long") as caught:
        assemble_chaptered_audio(
            _sections(6),
            tmp_path / "book.wav",
            synth,
            ChapterAssembleOptions(output_format="wav"),
            work_dir=tmp_path / "w",
        )
    assert not isinstance(caught.value, AssembleFormatError)
    assert isinstance(caught.value, AssembleError)
    assert caught.value.code != AssembleFormatError.code
    assert len(calls) == 3  # stopped once the running total passed the limit


def test_join_holds_one_chunk_not_the_whole_book(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    section_bytes = 2 * 1024 * 1024
    wavs = []
    for i in range(4):
        path = tmp_path / f"s{i}.wav"
        _write(path, bytes([i + 1]) * section_bytes)
        wavs.append(path)
    monkeypatch.setattr(chapter_assemble, "_STREAM_CHUNK_BYTES", 64 * 1024)
    out = tmp_path / "joined.wav"
    boundary = silence_frames(_FMT, 100)

    tracemalloc.start()
    try:
        chapter_assemble._join_to(out, wavs, boundary, _FMT)
        _current, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    # The old join held the 8 MB book about three times over; now one section
    # chunk (64 KB) plus small buffers is the most ever held at once.
    assert peak < section_bytes // 2
    with wave.open(str(out), "rb") as w:
        assert w.getnframes() * 2 == 4 * section_bytes + 3 * len(boundary)
    joined = _frames(out)
    assert joined[:section_bytes] == b"\x01" * section_bytes
    assert joined[-section_bytes:] == b"\x04" * section_bytes


def test_split_section_parts_are_streamed_with_their_gaps(tmp_path: Path) -> None:
    parts: list[bytes] = []

    def synth(text: str, out: Path) -> None:
        data = _pcm(len(parts) + 3, 1500)
        parts.append(data)
        _write(out, data)

    out = tmp_path / "section.wav"
    chapter_assemble._synthesize_section(
        "One. Two. Three.",
        out,
        synth,
        tmp_path / "w",
        0,
        sentence_gap_ms=200,
        tail_padding_ms=300,
    )
    gap = silence_frames(_FMT, 200)
    tail = silence_frames(_FMT, 300)
    assert len(parts) == 3
    assert _frames(out) == parts[0] + gap + parts[1] + gap + parts[2] + tail
