"""A portable QUILL Scan writes only inside its own data folder (2026-12-08).

The rule QUILL and QUILL Lite keep: a portable copy never writes to the host's
%APPDATA% or %LOCALAPPDATA%. Scan is portable when QuillScan.exe has a ``data``
folder beside it, which the portable ZIP ships and the installer does not.
"""

from __future__ import annotations

import sys
import tempfile

import pytest

from quill.core import paths
from quill.io.scanning import checkpoint, model_store, scan_paths


@pytest.fixture
def bundle(tmp_path, monkeypatch, absent_env):
    """A frozen QuillScan.exe in *tmp_path*, with the host folders elsewhere."""
    home = tmp_path / "QuillScan"
    home.mkdir()
    (home / "QuillScan.exe").write_bytes(b"")
    host = tmp_path / "host"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(home / "QuillScan.exe"))
    monkeypatch.setenv("APPDATA", str(host / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(host / "Local"))
    # Portable mode sets these itself; absent_env removes them again afterwards.
    absent_env("QUILL_PORTABLE", "QUILL_APP_ROOT", model_store.DOWNLOADS_VARIABLE)
    monkeypatch.setenv("TEMP", str(host / "Temp"))
    monkeypatch.setenv("TMP", str(host / "Temp"))
    monkeypatch.setattr(tempfile, "tempdir", tempfile.tempdir)
    confined, running = paths._CONFINED_APP_DATA_DIR, paths._RUNNING_APP_DATA_DIR
    yield home, host
    paths.confine_app_data_dir(confined)
    paths.use_running_app_data_dir(running)


def test_an_installed_copy_keeps_its_usual_folders(bundle):
    home, host = bundle
    assert scan_paths.enter_portable_mode() is None
    assert scan_paths.config_dir() == host / "Roaming" / "QUILL Scan"
    assert checkpoint.checkpoint_root() == host / "Local" / "QuillVille" / "Scan" / "recovery"
    assert model_store.models_root() == host / "Local" / "QuillVille" / "Scan" / "ocr-models"


def test_a_source_run_is_never_portable(bundle, monkeypatch):
    home, _host = bundle
    (home / "data").mkdir()
    monkeypatch.setattr(sys, "frozen", False)
    assert scan_paths.portable_data() is None


def test_a_portable_copy_keeps_everything_in_its_data_folder(bundle):
    home, host = bundle
    data = (home / "data").resolve()
    data.mkdir()

    assert scan_paths.enter_portable_mode() == data
    assert scan_paths.config_dir() == data / "QUILL Scan"
    assert scan_paths.logs_dir() == data / "QUILL Scan" / "logs"
    assert checkpoint.checkpoint_root() == data / "scan" / "recovery"
    # Asked through the shared code, as the model downloads and the secret store ask it.
    assert paths.portable_bundle_root() == home.resolve()
    assert model_store.models_root() == data / "scan" / "ocr-models"
    assert paths.app_data_dir() == data
    assert paths.running_app_data_dir() == data / "QUILL Scan"
    assert tempfile.gettempdir() == str(data / "temp")

    for where in (
        scan_paths.config_dir(),
        checkpoint.checkpoint_root(),
        model_store.models_root(),
        paths.app_data_dir(),
        paths.running_app_data_dir(),
        tempfile.gettempdir(),
    ):
        assert str(where).startswith(str(data)), where
        assert not str(where).startswith(str(host)), where
    assert not host.exists()
