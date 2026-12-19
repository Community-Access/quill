"""FFmpeg and Piper installs are all-or-nothing (#4699 D116, D117).

Every hostile archive here used to leave the managed folder half-written,
having already overwritten the working install the user had before.
"""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import pytest

from quill.core import staged_install
from quill.core.speech import ffmpeg_install as fi
from quill.core.speech import piper_install as pi


def _zip(path: Path, entries: dict[str, bytes]) -> Path:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    path.write_bytes(buf.getvalue())
    return path


def _corrupt_member(path: Path, payload: bytes) -> None:
    """Flip a byte inside *payload*'s stored data so its CRC check fails on read."""
    raw = bytearray(path.read_bytes())
    at = raw.find(payload)
    assert at >= 0
    raw[at] ^= 0xFF
    path.write_bytes(bytes(raw))


def _previous_install(folder: Path, files: dict[str, bytes]) -> None:
    folder.mkdir(parents=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)


def _no_staging_left(parent: Path) -> bool:
    return not [p for p in parent.iterdir() if p.name.startswith(".")]


# -- FFmpeg ------------------------------------------------------------------


def test_ffmpeg_damaged_member_keeps_the_previous_install(tmp_path: Path) -> None:
    dest = tmp_path / "tools" / "ffmpeg"
    _previous_install(dest, {"ffmpeg.exe": b"OLD-FFMPEG", "ffprobe.exe": b"OLD-PROBE"})
    probe = b"NEW-PROBE-" * 50
    archive = _zip(
        tmp_path / "f.zip",
        {"build/bin/ffmpeg.exe": b"NEW-FFMPEG", "build/bin/ffprobe.exe": probe},
    )
    _corrupt_member(archive, probe)
    with pytest.raises(fi.FFmpegInstallError):
        fi._install_from_zip(archive, dest)
    assert (dest / "ffmpeg.exe").read_bytes() == b"OLD-FFMPEG"
    assert (dest / "ffprobe.exe").read_bytes() == b"OLD-PROBE"
    assert _no_staging_left(dest.parent)


def test_ffmpeg_incomplete_build_is_never_promoted(tmp_path: Path) -> None:
    dest = tmp_path / "ffmpeg"
    _previous_install(dest, {"ffmpeg.exe": b"OLD", "ffprobe.exe": b"OLD"})
    archive = _zip(tmp_path / "f.zip", {"build/bin/ffmpeg.exe": b"NEW"})
    with pytest.raises(fi.FFmpegInstallError, match="ffprobe.exe was not found"):
        fi._install_from_zip(archive, dest)
    assert (dest / "ffmpeg.exe").read_bytes() == b"OLD"
    assert _no_staging_left(tmp_path)


def test_ffmpeg_bomb_member_is_refused_and_nothing_escapes(tmp_path: Path) -> None:
    dest = tmp_path / "ffmpeg"
    _previous_install(dest, {"ffmpeg.exe": b"OLD", "ffprobe.exe": b"OLD"})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bin/ffmpeg.exe", b"NEW")
        zf.writestr("bin/ffprobe.exe", b"\0" * (60 * 1024 * 1024))
    archive = tmp_path / "bomb.zip"
    archive.write_bytes(buf.getvalue())
    with pytest.raises(fi.FFmpegInstallError, match="refused"):
        fi._install_from_zip(archive, dest)
    assert (dest / "ffmpeg.exe").read_bytes() == b"OLD"
    assert _no_staging_left(tmp_path)


def test_ffmpeg_good_archive_replaces_the_install_with_notices(tmp_path: Path) -> None:
    dest = tmp_path / "ffmpeg"
    _previous_install(dest, {"ffmpeg.exe": b"OLD", "stale.dll": b"OLD"})
    archive = _zip(
        tmp_path / "f.zip",
        {"b/bin/ffmpeg.exe": b"NEW", "b/bin/ffprobe.exe": b"NEWP", "../../evil.exe": b"e"},
    )
    assert fi._install_from_zip(archive, dest) == dest / "ffmpeg.exe"
    assert (dest / "ffmpeg.exe").read_bytes() == b"NEW"
    assert (dest / "ffprobe.exe").read_bytes() == b"NEWP"
    for name in fi.FFMPEG_NOTICE_FILES:
        assert (dest / name).is_file()
    assert not (dest / "stale.dll").exists()
    assert not (tmp_path.parent / "evil.exe").exists()
    assert _no_staging_left(tmp_path)


def test_ffmpeg_licence_notice_failure_is_reported_and_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D117: a licence write failure is an FFmpegInstallError, not a raw OSError,
    and unlicensed binaries are never promoted over the working install."""
    dest = tmp_path / "ffmpeg"
    _previous_install(dest, {"ffmpeg.exe": b"OLD", "ffprobe.exe": b"OLD"})
    archive = _zip(tmp_path / "f.zip", {"b/ffmpeg.exe": b"NEW", "b/ffprobe.exe": b"NEW"})
    real_write = Path.write_bytes

    def _disk_full(self: Path, data: bytes) -> int:
        if self.name in fi.FFMPEG_NOTICE_FILES:
            raise OSError(28, "No space left on device")
        return real_write(self, data)

    monkeypatch.setattr(Path, "write_bytes", _disk_full)
    with pytest.raises(fi.FFmpegInstallError, match="licence notice"):
        fi._install_from_zip(archive, dest)
    monkeypatch.undo()
    assert (dest / "ffmpeg.exe").read_bytes() == b"OLD"
    assert _no_staging_left(tmp_path)


# -- Piper -------------------------------------------------------------------


def test_piper_traversal_member_keeps_the_previous_install(tmp_path: Path) -> None:
    dest = tmp_path / "speech" / "piper"
    _previous_install(dest, {"piper.exe": b"OLD", "onnxruntime.dll": b"OLD"})
    archive = _zip(
        tmp_path / "p.zip",
        {"piper/piper.exe": b"NEW", "piper/../../../evil.txt": b"e"},
    )
    with pytest.raises(pi.PiperInstallError):
        pi._install_piper_from_zip(archive, dest)
    assert (dest / "piper.exe").read_bytes() == b"OLD"
    assert (dest / "onnxruntime.dll").read_bytes() == b"OLD"
    assert not (tmp_path / "evil.txt").exists()
    assert _no_staging_left(dest.parent)


def test_piper_damaged_member_keeps_the_previous_install(tmp_path: Path) -> None:
    dest = tmp_path / "piper"
    _previous_install(dest, {"piper.exe": b"OLD"})
    dll = b"NEW-DLL-" * 40
    archive = _zip(tmp_path / "p.zip", {"piper/piper.exe": b"NEW", "piper/x.dll": dll})
    _corrupt_member(archive, dll)
    with pytest.raises(pi.PiperInstallError):
        pi._install_piper_from_zip(archive, dest)
    assert (dest / "piper.exe").read_bytes() == b"OLD"
    assert not (dest / "x.dll").exists()
    assert _no_staging_left(tmp_path)


def test_piper_archive_without_exe_is_never_promoted(tmp_path: Path) -> None:
    dest = tmp_path / "piper"
    _previous_install(dest, {"piper.exe": b"OLD"})
    archive = _zip(tmp_path / "p.zip", {"piper/readme.txt": b"hi"})
    with pytest.raises(pi.PiperInstallError, match="piper.exe was not found"):
        pi._install_piper_from_zip(archive, dest)
    assert (dest / "piper.exe").read_bytes() == b"OLD"


def test_piper_good_archive_installs_fresh(tmp_path: Path) -> None:
    dest = tmp_path / "piper"
    archive = _zip(tmp_path / "p.zip", {"piper/piper.exe": b"NEW", "piper/d/x.dll": b"d"})
    assert pi._install_piper_from_zip(archive, dest) == dest / "piper.exe"
    assert (dest / "d" / "x.dll").read_bytes() == b"d"
    assert _no_staging_left(tmp_path)


# -- The promotion itself ------------------------------------------------------


def test_failed_swap_puts_the_previous_install_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = tmp_path / "tool"
    _previous_install(dest, {"tool.exe": b"OLD"})
    staging = staged_install.new_staging_dir(dest)
    (staging / "tool.exe").write_bytes(b"NEW")
    real_replace = os.replace

    def _locked(src: object, dst: object) -> None:
        if Path(str(src)) == staging:
            raise PermissionError(5, "Access is denied")
        real_replace(src, dst)  # type: ignore[arg-type]

    monkeypatch.setattr(staged_install.os, "replace", _locked)
    with pytest.raises(OSError):
        staged_install.promote_staged_dir(staging, dest)
    assert (dest / "tool.exe").read_bytes() == b"OLD"


def test_new_staging_dir_clears_leftovers_from_a_killed_install(tmp_path: Path) -> None:
    dest = tmp_path / "tool"
    leftover = tmp_path / ".tool.staging-dead"
    leftover.mkdir()
    (leftover / "half.exe").write_bytes(b"x")
    unrelated = tmp_path / "keep.txt"
    unrelated.write_text("mine")
    staging = staged_install.new_staging_dir(dest)
    assert staging.is_dir() and staging.parent == tmp_path
    assert not leftover.exists()
    assert unrelated.read_text() == "mine"
