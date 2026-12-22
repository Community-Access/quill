from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

from quill.core import install_edition, self_update, updates
from quill.core.release_catalog import product
from quill.core.runtime_apps import RUNTIME_APPS

_APP_KEYS = ("quilllite", "converter", "player", "studio", "inkwell", "transcribe", "quillville")


def _asset(name):
    return {"name": name, "browser_download_url": f"https://example.test/{name}"}


@pytest.mark.parametrize("key", _APP_KEYS)
@pytest.mark.parametrize("explicit", [False, True])
def test_companion_selects_launcher_edition_even_on_shared_runtime(
    tmp_path, monkeypatch, key, explicit
) -> None:
    app = next(app for app in RUNTIME_APPS if app.ref_id == key)
    runtime = tmp_path / "installed runtime"
    runtime.mkdir()
    (runtime / install_edition.MARKER_NAME).write_text("installer-full", encoding="utf-8")
    app_root = tmp_path / app.display
    app_root.mkdir()
    (app_root / app.launcher_exe).touch()
    if explicit:
        (app_root / install_edition.MARKER_NAME).write_text("portable", encoding="utf-8")
    else:
        (app_root / "data").mkdir()

    monkeypatch.setenv("QUILL_APP_ROOT", str(runtime))
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(app_root))
    monkeypatch.setattr(sys.modules["__main__"], "__spec__", SimpleNamespace(name=app.module))
    assert self_update.launcher_exe() == app_root / app.launcher_exe

    shown_portable = install_edition.detect() == install_edition.PORTABLE
    assert shown_portable
    assert install_edition.detect(runtime) == install_edition.INSTALLER_FULL
    prefix = product(key).lookup_asset_prefix
    setup = _asset(f"{prefix}-Setup-Shared-3.0.0.exe")
    portable = _asset(f"{prefix}-Portable-3.0.0.zip")
    for match in (True, False):
        assert (
            updates._app_asset_url(
                [setup], prefix, prefer_portable=shown_portable, match_edition=match
            )
            == ""
        )
        assert (
            updates._app_asset_url(
                [setup, portable], prefix, prefer_portable=shown_portable, match_edition=match
            )
            == portable["browser_download_url"]
        )

    (app_root / app.launcher_exe).unlink()
    assert install_edition.detect() == install_edition.INSTALLER_FULL


def test_detected_editor_portable_copy_is_not_offered_setup(tmp_path, monkeypatch) -> None:
    (tmp_path / install_edition.MARKER_NAME).write_text("portable", encoding="utf-8")
    monkeypatch.setenv("QUILL_APP_ROOT", str(tmp_path))
    monkeypatch.delenv("QUILL_LAUNCHER_DIR", raising=False)
    monkeypatch.setattr(updates.sys, "platform", "win32")
    assert updates._pick_asset([_asset("Quill-for-All-Setup-3.0.0.exe")]) == ""
