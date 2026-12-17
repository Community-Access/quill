"""Find speakers' onnxruntime, fetched as one pinned wheel (onnxruntime_pack.py)."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

from quill.core.speech import onnxruntime_pack as pack
from quill.core.speech.engine_install import _known_pack_dirs


def _fake_wheel(path: Path) -> int:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("onnxruntime/__init__.py", "__version__ = '1.32.0'\n")
        zf.writestr("onnxruntime/capi/x.txt", "native bits\n")
        zf.writestr("onnxruntime-1.32.0.dist-info/METADATA", "Name: onnxruntime\n")
        zf.writestr("onnxruntime-1.32.0.data/scripts/tool.py", "not wanted\n")
    return path.stat().st_size


def _pinned(tmp_path: Path) -> tuple[pack.PinnedWheel, Path]:
    source = tmp_path / "source.whl"
    size = _fake_wheel(source)
    return pack.PinnedWheel(
        "fake.whl", "https://files.pythonhosted.org/fake.whl", size, "0" * 64
    ), source


@pytest.fixture(autouse=True)
def _keep_sys_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)


def test_every_supported_python_has_a_pinned_https_wheel() -> None:
    for tag, wheel in pack.ONNXRUNTIME_WHEELS.items():
        assert wheel.url.startswith("https://files.pythonhosted.org/")
        assert wheel.filename.endswith(f"{tag}-{tag}-win_amd64.whl")
        assert wheel.url.endswith(wheel.filename)
        assert len(wheel.sha256) == 64 and wheel.size > 10_000_000
        assert pack.ONNXRUNTIME_VERSION in wheel.filename


def test_the_wheel_is_chosen_by_python_and_platform() -> None:
    assert pack.wheel_for_this_python((3, 13), "win32", True) is pack.ONNXRUNTIME_WHEELS["cp313"]
    assert pack.wheel_for_this_python((3, 14), "win32", True) is pack.ONNXRUNTIME_WHEELS["cp314"]
    assert pack.wheel_for_this_python((3, 10), "win32", True) is None
    assert pack.wheel_for_this_python((3, 13), "darwin", True) is None
    assert pack.wheel_for_this_python((3, 13), "win32", False) is None


def test_install_unzips_only_the_package_and_goes_on_the_path(tmp_path: Path) -> None:
    wheel, source = _pinned(tmp_path)
    seen: dict[str, Any] = {}

    def download(url: str, dest: Path, sha256: str, _progress: Any) -> None:
        seen.update(url=url, sha256=sha256)
        dest.write_bytes(source.read_bytes())

    target = tmp_path / "packs" / "onnxruntime"
    result = pack.install_onnxruntime(dest=target, download=download, wheel=wheel)
    assert result == target
    assert seen == {"url": wheel.url, "sha256": wheel.sha256}
    assert (target / "onnxruntime" / "__init__.py").is_file()
    assert (target / "onnxruntime" / "capi" / "x.txt").is_file()
    assert (target / "onnxruntime-1.32.0.dist-info" / "METADATA").is_file()
    assert not (target / "onnxruntime-1.32.0.data").exists()
    assert sorted(p.name for p in target.iterdir()) == [
        "onnxruntime",
        "onnxruntime-1.32.0.dist-info",
    ]
    assert sys.path[0] == str(target)


def test_a_short_download_is_refused(tmp_path: Path) -> None:
    wheel, _source = _pinned(tmp_path)

    def download(_url: str, dest: Path, _sha: str, _progress: Any) -> None:
        dest.write_bytes(b"too short")

    with pytest.raises(pack.OnnxRuntimeInstallError, match="did not download correctly"):
        pack.install_onnxruntime(dest=tmp_path / "p", download=download, wheel=wheel)


def test_a_failed_download_is_one_sentence(tmp_path: Path) -> None:
    wheel, _source = _pinned(tmp_path)

    def download(*_args: Any) -> None:
        raise OSError("connection reset")

    with pytest.raises(pack.OnnxRuntimeInstallError, match="internet connection"):
        pack.install_onnxruntime(dest=tmp_path / "p", download=download, wheel=wheel)


def test_safe_mode_blocks_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")

    def download(*_args: Any) -> None:
        raise AssertionError("no download in Safe Mode")

    with pytest.raises(pack.OnnxRuntimeInstallError, match="Safe Mode"):
        pack.install_onnxruntime(dest=tmp_path / "p", download=download)


def test_no_wheel_for_this_python_is_said(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pack, "wheel_for_this_python", lambda: None)
    with pytest.raises(pack.OnnxRuntimeInstallError, match="no copy"):
        pack.install_onnxruntime(dest=tmp_path / "p", download=lambda *_a: None)


def test_the_pack_is_activated_at_every_start() -> None:
    assert pack.onnxruntime_pack_dir() in _known_pack_dirs()


def test_the_error_is_coded() -> None:
    assert pack.OnnxRuntimeInstallError.code == "QUILL-SPEECH-ONNXRUNTIME-INSTALL"


def test_cancel_is_a_cancel_not_a_failure(tmp_path: Path) -> None:
    from quill.core.release_assets import DownloadCancelled

    wheel, _source = _pinned(tmp_path)

    def download(*_args: Any) -> None:
        raise DownloadCancelled("stopped")

    with pytest.raises(DownloadCancelled):
        pack.install_onnxruntime(dest=tmp_path / "p", download=download, wheel=wheel)


def test_should_cancel_reaches_the_verified_download(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core import release_assets

    seen: dict[str, Any] = {}

    def verified(url: str, dest: Path, **kwargs: Any) -> None:
        seen.update(kwargs)
        raise release_assets.DownloadCancelled("stopped")

    monkeypatch.setattr(release_assets, "download_verified", verified)
    wheel, _source = _pinned(tmp_path)
    stop = lambda: True  # noqa: E731
    with pytest.raises(release_assets.DownloadCancelled):
        pack.install_onnxruntime(dest=tmp_path / "p", wheel=wheel, should_cancel=stop)
    assert seen["should_cancel"] is stop and seen["sha256"] == wheel.sha256
