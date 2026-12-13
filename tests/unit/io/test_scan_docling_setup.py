"""The managed OCR runtime must pass offline validation before discovery."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.release_assets import DownloadCancelled
from quill.io.scanning import docling_engine, model_store
from quill.io.scanning import docling_setup as setup


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    monkeypatch.setattr(setup, "supported", lambda: True)
    monkeypatch.setattr(setup.shutil, "disk_usage", lambda _: SimpleNamespace(free=20 * 1024**3))
    monkeypatch.setattr(setup, "_FILES", (("config.json", 2, "1" * 64),))

    def runtime(root, progress, cancel):
        exe = setup.executable()
        exe.parent.mkdir(parents=True, exist_ok=True)
        exe.touch()

    def download(url, target, **options):
        assert setup._REVISION in url and options["sha256"] == "1" * 64
        target.write_bytes(b"{}")

    monkeypatch.setattr(setup, "_runtime", runtime)
    monkeypatch.setattr(setup, "download_verified", download)
    return tmp_path


def test_check_then_discover_and_remove(isolated, monkeypatch):
    external = isolated / "external.exe"
    external.touch()
    monkeypatch.setenv("QUILL_DOCLING_PATH", str(external))

    def check(args, env, cancel, stage):
        assert env["HF_HUB_OFFLINE"] == "1" and env["USE_HUB_KERNELS"] == "0"
        assert not setup.installed()
        assert docling_engine.discover_docling() == external
        (Path(args[args.index("--output") + 1]) / "check.md").write_text("Reading test")

    monkeypatch.setattr(setup, "_run", check)
    setup.install(lambda *_: None, lambda: False)
    assert setup.installed()
    assert docling_engine.discover_docling() == setup.executable()
    assert docling_engine.discover_docling(str(external)) == external
    setup.remove()
    assert not setup.installed()
    assert docling_engine.discover_docling() == external


def test_cancel_and_failed_offline_check_do_not_publish(isolated, monkeypatch):
    with pytest.raises(DownloadCancelled):
        setup.install(lambda *_: None, lambda: True)
    monkeypatch.setattr(setup, "_run", lambda *_: None)
    with pytest.raises(model_store.ModelDownloadError, match="no test"):
        setup.install(lambda *_: None, lambda: False)
    assert not setup.installed()


def test_safe_mode_blocks_before_setup(isolated, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(model_store.ModelDownloadError, match="Safe Mode"):
        setup.install(lambda *_: None, lambda: False)
    assert not setup.folder().exists()
