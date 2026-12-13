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
    # The person's own choices outrank the managed install.
    assert docling_engine.discover_docling() == external
    assert docling_engine.discover_docling(str(external)) == external
    monkeypatch.delenv("QUILL_DOCLING_PATH")
    assert docling_engine.discover_docling() == setup.executable()
    setup.remove()
    assert not setup.installed()
    monkeypatch.setenv("QUILL_DOCLING_PATH", str(external))
    assert docling_engine.discover_docling() == external


def test_discovery_order_setting_then_variable_then_managed_then_path(isolated, monkeypatch):
    chosen, variable, on_path = (isolated / f"{n}.exe" for n in ("chosen", "variable", "path"))
    for exe in (chosen, variable, on_path):
        exe.touch()
    managed = setup.executable()
    monkeypatch.setattr(setup, "installed", lambda: True)
    monkeypatch.setattr(docling_engine.shutil, "which", lambda name: str(on_path))
    monkeypatch.setenv("QUILL_DOCLING_PATH", str(variable))
    assert docling_engine.discover_docling(str(chosen)) == chosen
    assert docling_engine.discover_docling() == variable
    monkeypatch.delenv("QUILL_DOCLING_PATH")
    assert docling_engine.discover_docling() == managed
    monkeypatch.setattr(setup, "installed", lambda: False)
    assert docling_engine.discover_docling() == on_path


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


def test_install_uses_the_hashed_lock_and_cpu_pytorch():
    command = setup.install_command(["uv.exe", "--no-config"])
    assert "--require-hashes" in command and "--torch-backend=cpu" in command
    assert command[command.index("-r") + 1] == str(setup.LOCK)
    assert not any(arg.startswith(("docling", "torch==", "transformers")) for arg in command)
    assert not any("auto" in arg for arg in command)


def test_the_lock_pins_every_package_with_a_hash_and_cpu_torch():
    import re

    text = setup.LOCK.read_text(encoding="ascii")
    assert f"--python-version {setup.PYTHON}" in text
    assert "--python-platform x86_64-pc-windows-msvc" in text
    names, hashed, current = {}, set(), None
    for line in text.splitlines():
        if re.match(r"[A-Za-z0-9]", line):
            current, _, version = line.removesuffix(" \\").partition("==")
            names[current.lower()] = version
        elif re.fullmatch(r"    --hash=sha256:[0-9a-f]{64}( \\)?", line):
            hashed.add(current.lower())
    assert len(names) > 50 and hashed == set(names)  # every requirement carries hashes
    assert names["torch"] == "2.15.0+cpu" and names["transformers"] == "5.27.1"
    assert names["docling"] == "2.158.0"
    assert not any(name.startswith(("nvidia-", "triton")) for name in names)


def test_a_missing_lock_refuses_setup(isolated, monkeypatch):
    monkeypatch.setattr(setup, "LOCK", isolated / "missing.txt")
    with pytest.raises(model_store.ModelDownloadError, match="package list"):
        setup.install(lambda *_: None, lambda: False)
