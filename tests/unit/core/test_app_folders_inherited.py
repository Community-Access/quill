"""An app started by a sibling does not take the sibling's folder for its own.

Every build shipped before 2026-12-27 (QuillVille 1.1, QUILL Cast 2.0, Quill
Weather 3.2.3 and the rest) starts a sibling as ``<runtime> -m <module>`` with
its own ``QUILL_LAUNCHER_DIR`` still set. Quill Radio opened that way looked in
Cast's folder for its changelog and its version file. The launched app now
checks the folder for its own launcher and, when it is not there, uses its
portable folder or its installed folder instead.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from quill.core import app_folders as af
from quill.core import app_version

RADIO = "quill.apps.radio"


def _install(root: Path, launcher: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / launcher).write_bytes(b"MZ")
    return root


@pytest.fixture
def two_apps(tmp_path: Path) -> tuple[Path, Path]:
    cast = _install(tmp_path / "QUILL Cast", "QuillCast.exe")
    radio = _install(tmp_path / "Quill Radio", "QuillRadio.exe")
    return cast, radio


def test_its_own_launchers_folder_is_kept(two_apps) -> None:
    _cast, radio = two_apps
    env = {"QUILL_LAUNCHER_DIR": str(radio)}
    assert af.own_launcher_dir(env=env, module=RADIO, installed=lambda _m: None) == radio


def test_a_siblings_folder_gives_way_to_the_installed_one(two_apps) -> None:
    cast, radio = two_apps
    env = {"QUILL_LAUNCHER_DIR": str(cast)}
    found = af.own_launcher_dir(
        env=env,
        module=RADIO,
        executable="C:/Runtime/3.14/QuillVilleRuntime.exe",
        installed=lambda module: radio if module == RADIO else None,
    )
    assert found == radio


def test_a_siblings_folder_gives_way_to_the_portable_one(tmp_path: Path, two_apps) -> None:
    cast, _radio = two_apps
    portable = _install(tmp_path / "QuillRadio-portable", "QuillRadio.exe")
    found = af.own_launcher_dir(
        env={"QUILL_LAUNCHER_DIR": str(cast)},
        module=RADIO,
        executable=str(portable / "python" / "pythonw.exe"),
        installed=lambda _m: None,
    )
    assert found == portable


def test_with_no_folder_of_its_own_the_siblings_is_still_not_used(two_apps) -> None:
    cast, _radio = two_apps
    found = af.own_launcher_dir(
        env={"QUILL_LAUNCHER_DIR": str(cast)},
        module=RADIO,
        executable="C:/Runtime/3.14/QuillVilleRuntime.exe",
        installed=lambda _m: None,
    )
    assert found is None


def test_the_process_environment_is_corrected_for_every_other_reader(two_apps, monkeypatch) -> None:
    cast, radio = two_apps
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(cast))
    monkeypatch.setattr(af, "_installed_launcher_dir", lambda m: radio if m == RADIO else None)
    assert af.own_launcher_dir(module=RADIO) == radio
    assert os.environ["QUILL_LAUNCHER_DIR"] == str(radio)


def test_documents_are_looked_for_in_the_apps_own_folder(two_apps, monkeypatch) -> None:
    cast, radio = two_apps
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(cast))
    monkeypatch.setattr(af, "_main_module", lambda: RADIO)
    monkeypatch.setattr(af, "_installed_launcher_dir", lambda m: radio if m == RADIO else None)
    folders = af.app_folders(executable="C:/Runtime/3.14/QuillVilleRuntime.exe")
    assert folders[0] == radio and cast not in folders


def test_the_version_file_is_read_from_the_apps_own_folder(two_apps, monkeypatch) -> None:
    cast, radio = two_apps
    app_version.write_marker(cast, "2.0.0+1")
    app_version.write_marker(radio, "4.0.1+1")
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(cast))
    monkeypatch.setattr(af, "_main_module", lambda: RADIO)
    monkeypatch.setattr(af, "_installed_launcher_dir", lambda m: radio if m == RADIO else None)
    assert app_version.installed_version("4.0.1", build=1) == "4.0.1+1"
    folder, _exe = app_version._launcher()
    assert folder == radio


def test_the_runtime_corrects_it_before_the_app_starts(two_apps, monkeypatch) -> None:
    from quill.core import runtime_apps

    cast, radio = two_apps
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(cast))
    monkeypatch.setattr(af, "_installed_launcher_dir", lambda m: radio if m == RADIO else None)
    monkeypatch.setattr("sys.platform", "linux")  # no taskbar identity in a test
    runtime_apps.claim_taskbar_identity(RADIO)
    assert os.environ["QUILL_LAUNCHER_DIR"] == str(radio)


def test_an_app_the_runtime_does_not_know_keeps_what_it_was_given(tmp_path: Path) -> None:
    env = {"QUILL_LAUNCHER_DIR": str(tmp_path)}
    assert af.own_launcher_dir(env=env, module="quill") == tmp_path
    assert af.own_launcher_dir(env={}, module=RADIO) is None


def test_a_frozen_app_takes_its_own_exes_folder_over_an_inherited_one(tmp_path: Path) -> None:
    """QUILL Scan started with Weather's folder opened Weather's What's New (2026-12-27)."""
    weather = _install(tmp_path / "Quill Weather", "QuillWeather.exe")
    scan = _install(tmp_path / "QUILL Scan", "QuillScan.exe")
    exe = str(scan / "QuillScan.exe")
    env = {"QUILL_LAUNCHER_DIR": str(weather)}
    assert af.own_launcher_dir(env=env, module="", executable=exe) == scan.resolve()
    env = {"QUILL_LAUNCHER_DIR": str(scan)}
    assert af.own_launcher_dir(env=env, module="", executable=exe) == scan
