"""The managed OCR runtime must pass offline validation before discovery."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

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

    def check(args, env, cancel, stage, **kwargs):
        if stage == "PyTorch CPU check":
            assert "-I" in args and kwargs["timeout"] == 120
            return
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
    monkeypatch.setattr(setup, "_run", lambda *_, **kw: None)
    with pytest.raises(model_store.ModelDownloadError, match="no test"):
        setup.install(lambda *_: None, lambda: False)
    assert not setup.installed()


def test_safe_mode_blocks_before_setup(isolated, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    with pytest.raises(model_store.ModelDownloadError, match="Safe Mode"):
        setup.install(lambda *_: None, lambda: False)
    assert not setup.folder().exists()


@pytest.mark.parametrize("supported, message", [(False, "Windows x64"), (True, "12 GB")])
def test_block_before_runtime_download(isolated, monkeypatch, supported, message):
    monkeypatch.setattr(setup, "supported", lambda: supported)
    monkeypatch.setattr(
        setup.shutil, "disk_usage", lambda _: SimpleNamespace(free=12 * 1024**3 - 1)
    )
    monkeypatch.setattr(setup, "_runtime", lambda *_: pytest.fail("started download"))
    with pytest.raises(model_store.ModelDownloadError, match=message):
        setup.install(lambda *_: None, lambda: False)


def test_failed_cpu_probe_skips_weights(isolated, monkeypatch):
    process = MagicMock(returncode=1)
    monkeypatch.setattr(setup, "spawn_subprocess_safely", lambda *a, **kw: process)
    monkeypatch.setattr(setup, "download_verified", lambda *a, **kw: pytest.fail("fetched model"))
    with pytest.raises(model_store.ModelDownloadError, match="CPU calculation.*RapidOCR"):
        setup.install(lambda *_: None, lambda: False)
    assert not setup.installed()


@pytest.mark.parametrize("gb, expected", [(4, "RapidOCR"), (8, ""), (0, "could not check")])
def test_ram_advice(monkeypatch, gb, expected):
    memory = SimpleNamespace(total=gb * 1024**3)
    monkeypatch.setitem(setup.sys.modules, "psutil", SimpleNamespace(virtual_memory=lambda: memory))
    advice = setup.ram_advice()
    assert expected in advice if expected else not advice
