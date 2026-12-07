"""run_ffmpeg: timeout and launch failure raise one coded error; stderr is bounded.

The call-site tests prove the audio fallbacks hold: a timeout used to escape as a
raw ``subprocess.TimeoutExpired`` past every ``except TranscodeError`` (#2373).
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from quill.core.media.ffmpeg_run import FfmpegRunError, run_ffmpeg
from quill.core.speech import audio_edit, loudness, silence
from quill.core.speech import ffmpeg as sp
from quill.core.speech.ffmpeg import TranscodeError


def _patch(monkeypatch, fn):
    monkeypatch.setattr("quill.stability.safe_subprocess.run_subprocess_safely", fn)


def _timeout(args, **kw):
    raise subprocess.TimeoutExpired(args, 1)


def test_timeout_becomes_coded_error(monkeypatch):
    _patch(monkeypatch, _timeout)
    with pytest.raises(FfmpegRunError) as info:
        run_ffmpeg(["ffmpeg"], timeout_seconds=1)
    assert info.value.timed_out is True
    assert info.value.code.startswith("QUILL-MEDIA-")


def test_launch_failure_becomes_coded_error(monkeypatch):
    def boom(args, **kw):
        raise OSError("nope")

    _patch(monkeypatch, boom)
    with pytest.raises(FfmpegRunError) as info:
        run_ffmpeg(["ffmpeg"], timeout_seconds=1)
    assert info.value.timed_out is False


def test_stderr_keeps_only_the_tail(monkeypatch):
    done = subprocess.CompletedProcess(["x"], 1, "out", "a" * 1000 + "THE-REASON")
    _patch(monkeypatch, lambda args, **kw: done)
    run = run_ffmpeg(["ffmpeg"], timeout_seconds=1, stderr_limit=50)
    assert len(run.stderr) == 50 and run.stderr.endswith("THE-REASON")
    assert not run.ok and run.detail(10) == "THE-REASON"


def test_nonzero_exit_is_not_an_error(monkeypatch):
    _patch(monkeypatch, lambda args, **kw: subprocess.CompletedProcess(["x"], 3, None, None))
    run = run_ffmpeg(["ffmpeg"], timeout_seconds=1)
    assert run.returncode == 3 and run.stdout == "" and run.stderr == ""


def test_transcode_audio_timeout_is_a_transcode_error(monkeypatch, tmp_path: Path):
    src = tmp_path / "a.wav"
    src.write_bytes(b"RIFF")
    monkeypatch.setattr(sp, "find_ffmpeg", lambda: "ffmpeg")
    _patch(monkeypatch, _timeout)
    with pytest.raises(TranscodeError):
        sp.transcode_audio(src, tmp_path / "out.mp3", "mp3", timeout_seconds=1)


def test_edit_step_timeout_is_a_transcode_error(monkeypatch, tmp_path: Path):
    _patch(monkeypatch, _timeout)
    with pytest.raises(TranscodeError):
        audio_edit._run(["ffmpeg"], tmp_path / "o.wav", "trim")


def test_probe_duration_timeout_is_unknown_not_an_exception(monkeypatch, tmp_path: Path):
    src = tmp_path / "a.wav"
    src.write_bytes(b"RIFF")
    monkeypatch.setattr(sp, "find_ffprobe", lambda: "ffprobe")
    _patch(monkeypatch, _timeout)
    assert sp.probe_duration_ms(src) == 0


def test_loudness_functions_keep_their_no_raise_contract(monkeypatch, tmp_path: Path):
    src = tmp_path / "a.wav"
    src.write_bytes(b"RIFF")
    monkeypatch.setattr("quill.core.speech.ffmpeg.find_ffmpeg", lambda: "ffmpeg")
    _patch(monkeypatch, _timeout)
    assert loudness.normalize_wav_loudness(src) is False
    assert loudness.measure_loudness(src) is None
    assert loudness.acx_check_file(src) is None


def test_silence_trim_timeout_is_a_transcode_error(monkeypatch, tmp_path: Path):
    src = tmp_path / "a.wav"
    src.write_bytes(b"RIFF")
    monkeypatch.setattr(silence, "find_ffmpeg", lambda: "ffmpeg")
    _patch(monkeypatch, _timeout)
    with pytest.raises(TranscodeError):
        silence.trim_silence(src, tmp_path / "o.wav")


def test_chapter_preview_cut_goes_through_the_shared_runner(monkeypatch, tmp_path: Path):
    """#3171: no raw subprocess.run; a timeout means no preview, never an exception."""
    from quill.ui.media.chapter_preview import ChapterPreviewPlayer

    src = tmp_path / "a.mp3"
    src.write_bytes(b"x")
    monkeypatch.setattr(sp, "find_ffmpeg", lambda: "ffmpeg")
    player = ChapterPreviewPlayer(src)

    class _Proc:
        returncode = 0

        def __init__(self, args):
            self.args = args

        def communicate(self, timeout=None):
            Path(self.args[-1]).write_bytes(b"RIFFwav")
            return b"", b""

        def poll(self):
            return 0

        def kill(self):
            pass

    monkeypatch.setattr("quill.stability.safe_subprocess.spawn_subprocess_safely", _Proc)
    assert player._cut(0, 1000) == b"RIFFwav"

    def cannot_start(args, **kw):
        raise OSError("nope")

    monkeypatch.setattr("quill.stability.safe_subprocess.spawn_subprocess_safely", cannot_start)
    assert player._cut(0, 1000) == b""


def test_a_superseded_preview_cut_kills_ffmpeg_instead_of_letting_it_finish(tmp_path: Path):
    """The cancel token used to discard the *result*; the decode ran to the end anyway."""
    import sys
    import time

    from quill.core.media.ffmpeg_run import run_ffmpeg_cancellable

    flips = iter([False, False, True])
    started = time.monotonic()
    run = run_ffmpeg_cancellable(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        timeout_seconds=60,
        cancelled=lambda: next(flips, True),
        poll_seconds=0.05,
    )
    assert run is None
    assert time.monotonic() - started < 20


def test_the_cancellable_runner_returns_the_finished_process(tmp_path: Path):
    import sys

    from quill.core.media.ffmpeg_run import run_ffmpeg_cancellable

    run = run_ffmpeg_cancellable(
        [sys.executable, "-c", "print('hi')"], timeout_seconds=30, cancelled=lambda: False
    )
    assert run is not None and run.ok and "hi" in run.stdout
