"""Failed polish is reported (#3289) and encode timeouts follow the audio (#2373)."""

from __future__ import annotations

import wave
from pathlib import Path

import pytest

from quill.core.speech import audio_edit, encode_timeout, ffmpeg
from quill.core.speech.audiobook import AudiobookChapter, build_audiobook
from quill.core.speech.ffmpeg import TranscodeError


class _Completed:
    def __init__(self, returncode: int = 0) -> None:
        self.returncode = returncode
        self.stdout = ""
        self.stderr = ""


def _fake_steps(monkeypatch: pytest.MonkeyPatch, *, fail_fades_for: str) -> None:
    def trim(source: Path, out: Path) -> Path:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"trimmed:" + Path(source).read_bytes())
        return out

    def fades(source: Path, out: Path, **_kwargs: object) -> Path:
        if Path(source).name.endswith(fail_fades_for):
            raise TranscodeError("ffmpeg could not apply the fades.")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"faded:" + Path(source).read_bytes())
        return out

    monkeypatch.setattr("quill.core.speech.silence.trim_silence", trim)
    monkeypatch.setattr(audio_edit, "apply_fades", fades)
    monkeypatch.setattr("quill.core.speech.ffmpeg.probe_duration_ms", lambda p, **k: 1000)


def test_a_failed_step_is_reported_and_the_earlier_step_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sources = []
    for name in ("01.wav", "02.wav"):
        path = tmp_path / name
        path.write_bytes(name.encode())
        sources.append(path)
    _fake_steps(monkeypatch, fail_fades_for="02.wav")
    failures: list[str] = []

    prepared = audio_edit.prepare_chapter_files(
        sources,
        tmp_path / "work",
        trim_silence_files=True,
        fade_in_ms=100,
        failures=failures,
    )

    assert [p.name for p in prepared] == ["01.wav", "02.wav"]
    assert prepared[0].read_bytes() == b"faded:trimmed:01.wav"
    # The trim that worked is kept; only the failed fade is missing.
    assert prepared[1].read_bytes() == b"trimmed:02.wav"
    assert failures == ["02.wav (fades): ffmpeg could not apply the fades."]
    assert [p.read_bytes() for p in sources] == [b"01.wav", b"02.wav"]


def test_without_a_failures_list_the_old_call_shape_still_works(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = tmp_path / "01.wav"
    source.write_bytes(b"x")
    _fake_steps(monkeypatch, fail_fades_for="01.wav")
    prepared = audio_edit.prepare_chapter_files([source], tmp_path / "w", fade_in_ms=100)
    assert prepared == [source]


def test_build_audiobook_does_not_pass_a_failed_polish_off_as_polished(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    chapters = []
    for i in (1, 2):
        path = tmp_path / f"0{i}.wav"
        path.write_bytes(b"audio")
        chapters.append(AudiobookChapter(path=path, title=f"C{i}", duration_ms=1000))
    _fake_steps(monkeypatch, fail_fades_for="02.wav")
    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "ffmpeg")

    def encode(args: list[str], **_kwargs: object) -> _Completed:
        Path(args[-1]).write_bytes(b"book")
        return _Completed()

    monkeypatch.setattr("quill.core.media.ffmpeg_run.run_ffmpeg", encode)
    result = build_audiobook(chapters, tmp_path / "book.m4b", fade_in_ms=200)

    assert (tmp_path / "book.m4b").read_bytes() == b"book"
    assert len(result.notes) == 1
    note = result.notes[0]
    assert "1 of 2" in note and "02.wav (fades)" in note and "01.wav" not in note


def test_build_audiobook_with_clean_polish_has_no_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "01.wav"
    path.write_bytes(b"audio")
    _fake_steps(monkeypatch, fail_fades_for="never")
    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "ffmpeg")

    def encode(args: list[str], **_kwargs: object) -> _Completed:
        Path(args[-1]).write_bytes(b"book")
        return _Completed()

    monkeypatch.setattr("quill.core.media.ffmpeg_run.run_ffmpeg", encode)
    result = build_audiobook(
        [AudiobookChapter(path=path, title="C", duration_ms=1000)],
        tmp_path / "book.m4b",
        fade_in_ms=200,
    )
    assert result.notes == []


# ---------------------------------------------------------------------------
# #2373: a healthy long encode is not stopped for being long


def test_encode_timeout_keeps_the_floor_and_grows_with_the_audio() -> None:
    assert encode_timeout.encode_timeout_seconds(0) == encode_timeout.ENCODE_TIMEOUT_FLOOR_S
    assert encode_timeout.encode_timeout_seconds(60_000) == encode_timeout.ENCODE_TIMEOUT_FLOOR_S
    twenty_hours_ms = 20 * 3600 * 1000
    assert encode_timeout.encode_timeout_seconds(twenty_hours_ms) >= 20 * 3600
    assert encode_timeout.encode_timeout_seconds(60_000, floor=1800.0) == 1800.0


def _write_wav(path: Path, *, rate: int, frames: int) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(rate)
        w.writeframes(b"\x80" * frames)


def test_estimate_reads_the_wav_header(tmp_path: Path) -> None:
    wav = tmp_path / "speech.wav"
    _write_wav(wav, rate=8000, frames=8000 * 3)
    assert encode_timeout.estimate_duration_ms(wav) == 3000


def test_estimate_errs_long_for_a_compressed_file(tmp_path: Path) -> None:
    mp3 = tmp_path / "speech.mp3"
    mp3.write_bytes(b"\0" * 64_000)  # 16 s at 32 kbps; any real speech rate is shorter
    assert encode_timeout.estimate_duration_ms(mp3) == 16_000
    assert encode_timeout.estimate_duration_ms(tmp_path / "missing.mp3") == 0


def test_transcode_audio_timeout_follows_a_long_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A one-hertz WAV: two hours of "audio" in a 7 KB header-honest file.
    wav = tmp_path / "long.wav"
    _write_wav(wav, rate=1, frames=7200)
    seen: list[float] = []

    def run(args: list[str], *, timeout_seconds: float, **_kwargs: object) -> _Completed:
        seen.append(timeout_seconds)
        Path(args[-1]).write_bytes(b"mp3")
        return _Completed()

    monkeypatch.setattr(ffmpeg, "find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr("quill.core.media.ffmpeg_run.run_ffmpeg", run)
    ffmpeg.transcode_audio(wav, tmp_path / "out.mp3", "mp3")
    ffmpeg.transcode_audio(wav, tmp_path / "out2.mp3", "mp3", timeout_seconds=30.0)
    assert seen[0] >= 7200 > encode_timeout.ENCODE_TIMEOUT_FLOOR_S
    assert seen[1] == 30.0


def test_audiobook_master_timeout_follows_the_book_length(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "01.wav"
    path.write_bytes(b"audio")
    seen: list[float] = []

    def encode(args: list[str], *, timeout_seconds: float, **_kwargs: object) -> _Completed:
        seen.append(timeout_seconds)
        Path(args[-1]).write_bytes(b"book")
        return _Completed()

    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr("quill.core.media.ffmpeg_run.run_ffmpeg", encode)
    ten_hours_ms = 10 * 3600 * 1000
    build_audiobook(
        [AudiobookChapter(path=path, title="C", duration_ms=ten_hours_ms)], tmp_path / "b.m4b"
    )
    short = tmp_path / "02.wav"
    short.write_bytes(b"audio")
    build_audiobook([AudiobookChapter(path=short, title="C", duration_ms=1000)], tmp_path / "c.m4b")
    assert seen[0] >= 10 * 3600
    assert seen[1] == 1800.0
