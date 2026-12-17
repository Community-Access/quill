"""Whisper with names' ctranslate2, fetched as one pinned wheel (ctranslate2_pack.py)."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

from quill.core.speech import ctranslate2_pack as pack
from quill.core.speech.engine_install import _known_pack_dirs
from quill.core.speech.onnxruntime_pack import PinnedWheel


def _pinned(tmp_path: Path) -> tuple[PinnedWheel, Path]:
    source = tmp_path / "source.whl"
    with zipfile.ZipFile(source, "w") as zf:
        zf.writestr("ctranslate2/__init__.py", "__version__ = '4.8.2'\n")
        zf.writestr("ctranslate2/ctranslate2.dll", "native bits\n")
        zf.writestr("ctranslate2-4.8.2.dist-info/METADATA", "Name: ctranslate2\n")
        zf.writestr("ctranslate2-4.8.2.data/scripts/ct2-converter.py", "not wanted\n")
    wheel = PinnedWheel(
        "fake.whl", "https://files.pythonhosted.org/fake.whl", source.stat().st_size, "0" * 64
    )
    return wheel, source


@pytest.fixture(autouse=True)
def _keep_sys_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)


def test_every_supported_python_has_a_pinned_https_wheel() -> None:
    assert set(pack.CTRANSLATE2_WHEELS) == {"cp311", "cp312", "cp313", "cp314"}
    for tag, wheel in pack.CTRANSLATE2_WHEELS.items():
        assert wheel.url.startswith("https://files.pythonhosted.org/")
        assert wheel.filename.endswith(f"{tag}-{tag}-win_amd64.whl")
        assert wheel.url.endswith(wheel.filename)
        assert len(wheel.sha256) == 64 and wheel.size > 10_000_000
        assert pack.CTRANSLATE2_VERSION in wheel.filename


def test_the_wheel_is_chosen_by_python_and_platform() -> None:
    assert pack.wheel_for_this_python((3, 14), "win32", True) is pack.CTRANSLATE2_WHEELS["cp314"]
    assert pack.wheel_for_this_python((3, 10), "win32", True) is None
    assert pack.wheel_for_this_python((3, 13), "darwin", True) is None
    assert pack.wheel_for_this_python((3, 13), "win32", False) is None


def test_install_unzips_only_the_package_and_goes_on_the_path(tmp_path: Path) -> None:
    wheel, source = _pinned(tmp_path)
    seen: dict[str, Any] = {}

    def download(url: str, dest: Path, sha256: str, _progress: Any) -> None:
        seen.update(url=url, sha256=sha256)
        dest.write_bytes(source.read_bytes())

    target = tmp_path / "packs" / "ctranslate2"
    assert pack.install_ctranslate2(dest=target, download=download, wheel=wheel) == target
    assert seen == {"url": wheel.url, "sha256": wheel.sha256}
    assert sorted(p.name for p in target.iterdir()) == [
        "ctranslate2",
        "ctranslate2-4.8.2.dist-info",
    ]
    assert sys.path[0] == str(target)


def test_failures_are_one_sentence_and_safe_mode_downloads_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    wheel, _source = _pinned(tmp_path)

    def short(_url: str, dest: Path, _sha: str, _progress: Any) -> None:
        dest.write_bytes(b"too short")

    with pytest.raises(pack.CTranslate2InstallError, match="did not download correctly"):
        pack.install_ctranslate2(dest=tmp_path / "a", download=short, wheel=wheel)

    def offline(*_args: Any) -> None:
        raise OSError("connection reset")

    with pytest.raises(pack.CTranslate2InstallError, match="internet connection"):
        pack.install_ctranslate2(dest=tmp_path / "b", download=offline, wheel=wheel)

    monkeypatch.setenv("QUILL_SAFE_MODE", "1")

    def never(*_args: Any) -> None:
        raise AssertionError("no download in Safe Mode")

    with pytest.raises(pack.CTranslate2InstallError, match="Safe Mode"):
        pack.install_ctranslate2(dest=tmp_path / "c", download=never)


def test_cancel_is_a_cancel_not_a_failure(tmp_path: Path) -> None:
    from quill.core.release_assets import DownloadCancelled

    wheel, _source = _pinned(tmp_path)

    def download(*_args: Any) -> None:
        raise DownloadCancelled("stopped")

    with pytest.raises(DownloadCancelled):
        pack.install_ctranslate2(dest=tmp_path / "p", download=download, wheel=wheel)


def test_the_pack_is_activated_at_every_start_and_the_error_is_coded() -> None:
    assert pack.ctranslate2_pack_dir() in _known_pack_dirs()
    assert pack.CTranslate2InstallError.code == "QUILL-SPEECH-CTRANSLATE2-INSTALL"
