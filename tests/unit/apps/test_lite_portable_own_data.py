r"""A portable QUILL Lite never reads or writes the installed app's data.

Decided 2026-11-28. ``storage-mode.json`` inside the bundle can say ``appdata``
(or ``custom``), which makes QUILL's ``app_data_dir()`` answer with the host's
``%APPDATA%\Quill``. Two Lite commands still asked it: Tools > Sound Scheme and
the update-started marker. Each test below is built so the old behaviour fails.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core import paths as core_paths
from quill.core import storage_mode
from quill.core.lite import paths as lite_paths


@pytest.fixture
def portable_host(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SimpleNamespace:
    """A portable bundle whose marker says ``appdata``, on a host with a QUILL profile."""
    monkeypatch.delenv("QUILL_LITE_DATA_DIR", raising=False)
    monkeypatch.delenv("QUILL_DATA_DIR", raising=False)
    fake_exe_dir = tmp_path / "fake-python" / "bin"
    fake_exe_dir.mkdir(parents=True)
    monkeypatch.setattr(storage_mode.sys, "executable", str(fake_exe_dir / "python.exe"))
    bundle = tmp_path / "QuillLite"
    (bundle / "data").mkdir(parents=True)
    (bundle / "QuillLite.exe").write_bytes(b"MZ\x00\x00")
    (bundle / "data" / "storage-mode.json").write_text(
        json.dumps({"mode": "appdata"}), encoding="utf-8"
    )
    (bundle / "storage-mode.json").write_text(json.dumps({"mode": "appdata"}), encoding="utf-8")
    host_appdata = tmp_path / "host-appdata"
    host_local = tmp_path / "host-local"
    host_appdata.mkdir()
    host_local.mkdir()
    monkeypatch.setenv("APPDATA", str(host_appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(host_local))
    monkeypatch.setenv("QUILL_APP_ROOT", str(bundle))
    monkeypatch.setenv("QUILL_PORTABLE", "1")
    monkeypatch.setattr(core_paths, "_DEV_BUILD", False)
    monkeypatch.setattr(core_paths, "_CONFINED_APP_DATA_DIR", None)
    return SimpleNamespace(
        bundle=bundle, own=bundle / "data" / "QuillLite", appdata=host_appdata, local=host_local
    )


def _untouched(host: SimpleNamespace) -> bool:
    return not any(host.appdata.iterdir()) and not any(host.local.iterdir())


def test_the_marker_really_does_send_quills_core_to_the_host(portable_host) -> None:
    """The premise: without the fix, ``app_data_dir()`` is the host's folder."""
    assert core_paths.app_data_dir() == portable_host.appdata / "Quill"


def test_sound_scheme_uses_lites_own_folder_in_a_portable_copy(
    lite_window, monkeypatch, portable_host
) -> None:
    import quill.ui.sound_scheme_dialog as dialog_module

    opened: list[dict] = []

    class _Dialog:
        def __init__(self, *_a, **kwargs):
            opened.append(kwargs)

        def show(self):
            return SimpleNamespace(changed=False)

    monkeypatch.setattr(dialog_module, "SoundSchemeDialog", _Dialog)
    monkeypatch.setattr("quill.core.settings.load_settings", lambda: SimpleNamespace())
    win = lite_window("hello")

    win.cmd_sound_scheme()

    data_dir = Path(opened[0]["data_dir"])
    assert portable_host.own in data_dir.parents, data_dir
    assert portable_host.appdata not in data_dir.parents


def test_update_started_marker_uses_lites_own_folder_in_a_portable_copy(
    monkeypatch, portable_host
) -> None:
    import quill.ui.updates.started as started
    from quill.apps import lite_updates

    seen: list[Path] = []
    monkeypatch.setattr(
        started, "confirm_after_start", lambda **kwargs: seen.append(kwargs["updates_dir"])
    )

    lite_updates._confirm_update_started(SimpleNamespace(shell=None))

    assert seen and portable_host.own in seen[0].parents, seen
    assert portable_host.appdata not in seen[0].parents


def test_confinement_sends_every_shared_store_inside_the_bundle(portable_host) -> None:
    """Sound settings, App Sounds and family preferences all ask ``app_data_dir()``."""
    assert lite_paths.confine_quill_data_if_portable() is True
    try:
        shared = core_paths.app_data_dir()
        assert shared == portable_host.own / "shared"
        from quill.core.settings import Settings, load_settings, save_settings, settings_path

        save_settings(Settings())
        load_settings()
        assert settings_path().parent == shared
        assert _untouched(portable_host), "nothing may be created on the host"
    finally:
        core_paths.confine_app_data_dir(None)


def test_lites_own_settings_file_is_not_the_shared_one(portable_host) -> None:
    """QUILL's settings.json and Lite's would parse each other as damaged."""
    assert lite_paths.quill_shared_dir() != lite_paths.data_dir()
    assert lite_paths.settings_path().parent == lite_paths.data_dir()


def test_an_installed_copy_still_shares_quills_folder(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("QUILL_PORTABLE", raising=False)
    monkeypatch.setattr(core_paths, "_CONFINED_APP_DATA_DIR", None)
    sentinel = tmp_path / "quill-data"
    monkeypatch.setattr(core_paths, "app_data_dir", lambda: sentinel)

    assert lite_paths.confine_quill_data_if_portable() is False
    assert lite_paths.quill_shared_dir() == sentinel


def test_main_confines_a_portable_copy_at_startup() -> None:
    """Wiring guard: the call sits next to the running-folder declaration."""
    import inspect

    from quill.apps import lite

    source = inspect.getsource(lite.main)
    assert (
        source.index("use_running_app_data_dir(local_dir)")
        < source.index("confine_quill_data_if_portable()")
        < source.index("apply_pending_at_launch()")
    )
