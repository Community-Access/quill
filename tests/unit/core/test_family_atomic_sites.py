"""Writers converted to atomic output keep the old file on failure (#3844)."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from quill.core.ai import tts
from quill.core.speech import audio_edit
from quill.core.speech.ffmpeg import TranscodeError


def test_mp3_export_cancel_keeps_the_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.mp3"
    out.write_bytes(b"old audio")
    cancel = threading.Event()

    def fake_speech(*_a: object, **_k: object) -> bytes:
        cancel.set()
        return b"chunk"

    monkeypatch.setattr(tts, "request_speech", fake_speech)
    monkeypatch.setattr(tts, "chunk_text", lambda _t: ["a", "b"])
    with pytest.raises(tts.TTSCancelledError):
        tts.export_to_mp3("x", out, "key", cancel_event=cancel)
    assert out.read_bytes() == b"old audio"
    assert [p.name for p in tmp_path.iterdir()] == ["book.mp3"]


def test_mp3_export_provider_error_keeps_the_existing_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.mp3"
    out.write_bytes(b"old audio")
    calls = {"n": 0}

    def flaky(*_a: object, **_k: object) -> bytes:
        calls["n"] += 1
        if calls["n"] == 2:
            raise tts.TTSError("provider down")
        return b"chunk"

    monkeypatch.setattr(tts, "request_speech", flaky)
    monkeypatch.setattr(tts, "chunk_text", lambda _t: ["a", "b"])
    with pytest.raises(tts.TTSError):
        tts.export_to_mp3("x", out, "key")
    assert out.read_bytes() == b"old audio"


def test_mp3_export_success_writes_every_chunk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "book.mp3"
    monkeypatch.setattr(tts, "request_speech", lambda *_a, **_k: b"ab")
    monkeypatch.setattr(tts, "chunk_text", lambda _t: ["a", "b"])
    tts.export_to_mp3("x", out, "key")
    assert out.read_bytes() == b"abab"


class _Done:
    def __init__(self, code: int) -> None:
        self.returncode = code
        self.stderr = "boom"


def test_a_failed_ffmpeg_run_keeps_the_file_it_was_going_to_replace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "slice.wav"
    target.write_bytes(b"precious")

    def fake_run(args: list[str], **_k: object) -> _Done:
        Path(args[-1]).write_bytes(b"half")  # ffmpeg wrote some, then failed
        return _Done(1)

    monkeypatch.setattr("quill.stability.safe_subprocess.run_subprocess_safely", fake_run)
    with pytest.raises(TranscodeError):
        audio_edit._run(["ffmpeg", "-i", "in.wav", str(target)], target, "trim the audio")
    assert target.read_bytes() == b"precious"
    assert [p.name for p in tmp_path.iterdir()] == ["slice.wav"]


def test_a_good_ffmpeg_run_replaces_the_target(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "slice.wav"
    target.write_bytes(b"old")

    def fake_run(args: list[str], **_k: object) -> _Done:
        Path(args[-1]).write_bytes(b"new")
        return _Done(0)

    monkeypatch.setattr("quill.stability.safe_subprocess.run_subprocess_safely", fake_run)
    audio_edit._run(["ffmpeg", str(target)], target, "trim the audio")
    assert target.read_bytes() == b"new"


def test_a_repair_that_cannot_finish_keeps_the_working_pack(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.speech import yt_dlp_update as ydu

    dest = tmp_path / "pack"
    (dest / "yt_dlp").mkdir(parents=True)
    (dest / "yt_dlp" / "__init__.py").write_text("old", encoding="utf-8")
    (dest / "yt_dlp-1.0.dist-info").mkdir()
    staging = tmp_path / "stage"
    (staging / "yt_dlp").mkdir(parents=True)
    (staging / "yt_dlp" / "__init__.py").write_text("new", encoding="utf-8")

    real_replace = Path.replace
    calls = {"n": 0}

    def flaky_replace(self: Path, target: object) -> Path:
        # Moving the old pack aside works; moving the new one in hits a lock.
        calls["n"] += 1
        if self.parent == staging:
            raise PermissionError("locked")
        return real_replace(self, target)  # type: ignore[arg-type]

    monkeypatch.setattr(Path, "replace", flaky_replace)
    with pytest.raises(ydu.YtDlpRepairError):
        ydu._swap_in(staging, dest, "yt_dlp", "yt_dlp")
    monkeypatch.undo()
    assert (dest / "yt_dlp" / "__init__.py").read_text(encoding="utf-8") == "old"
    assert (dest / "yt_dlp-1.0.dist-info").is_dir()


def test_a_good_repair_swaps_the_pack(tmp_path: Path) -> None:
    from quill.core.speech import yt_dlp_update as ydu

    dest = tmp_path / "pack"
    (dest / "yt_dlp").mkdir(parents=True)
    (dest / "yt_dlp" / "__init__.py").write_text("old", encoding="utf-8")
    staging = tmp_path / "stage"
    (staging / "yt_dlp").mkdir(parents=True)
    (staging / "yt_dlp" / "__init__.py").write_text("new", encoding="utf-8")
    ydu._swap_in(staging, dest, "yt_dlp", "yt_dlp")
    assert (dest / "yt_dlp" / "__init__.py").read_text(encoding="utf-8") == "new"


def test_a_failed_backup_keeps_the_previous_backup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import zipfile

    from quill.core.podcasts import backup

    data = tmp_path / "data"
    data.mkdir()
    name = backup.CAST_DATA_FILES[0]
    (data / name).write_text("{}", encoding="utf-8")
    dest = tmp_path / "cast.zip"
    dest.write_bytes(b"previous backup")

    def boom(self: zipfile.ZipFile, *_a: object, **_k: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(zipfile.ZipFile, "write", boom)
    with pytest.raises(backup.CastBackupError):
        backup.create_backup(data, dest)
    assert dest.read_bytes() == b"previous backup"
