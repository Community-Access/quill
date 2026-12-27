"""Sibling-app launcher: the pure argv builder (from source it runs
``python -m quill.apps.<app>``), the unknown-key guard, and that launch_app is
best-effort (never raises, reports success/failure)."""

from __future__ import annotations

import sys

import pytest

from quill.core import app_launcher


def test_build_argv_from_source_uses_dash_m(monkeypatch) -> None:
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    assert app_launcher.build_launch_argv("weather") == [sys.executable, "-m", "quill.apps.weather"]
    assert app_launcher.build_launch_argv("radio") == [sys.executable, "-m", "quill.apps.radio"]
    assert app_launcher.build_launch_argv("quill") == [sys.executable, "-m", "quill"]


def test_unknown_key_returns_none() -> None:
    assert app_launcher.build_launch_argv("nope") is None


def test_frozen_sibling_not_installed_returns_none(monkeypatch, tmp_path) -> None:
    # A frozen build whose sibling .exe is NOT next to it (the app was installed
    # on its own -- e.g. Quill Radio present but Quill Weather never installed,
    # and the reverse) must report "cannot launch" rather than guess a path.
    # The running exe is a neutral name so it is not itself a Radio/Weather
    # candidate; no sibling exes exist beside it.
    running = tmp_path / "Launcher.exe"
    running.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(running), raising=False)
    assert app_launcher.build_launch_argv("weather") is None
    assert app_launcher.build_launch_argv("radio") is None
    assert app_launcher.launch_app("weather") is False
    assert app_launcher.launch_app("radio") is False


def test_on_the_shared_runtime_a_sibling_is_the_same_interpreter(monkeypatch, tmp_path) -> None:
    # Every QuillVille app shares one runtime, so a sibling is -m <module> on
    # it; looking for a sibling .exe beside the runtime found nothing (2026-09-27).
    runtime = tmp_path / "QuillVilleRuntime.exe"
    runtime.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(runtime), raising=False)
    argv = app_launcher.build_launch_argv("weather")
    assert argv is not None and argv[:2] == [str(runtime), "-m"]


def test_frozen_sibling_installed_alongside_launches(monkeypatch, tmp_path) -> None:
    # When the sibling .exe IS present next to the running app, launch it by path.
    (tmp_path / "QuillRadio.exe").write_bytes(b"MZ")
    (tmp_path / "QuillWeather.exe").write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "QuillRadio.exe"), raising=False)
    assert app_launcher.build_launch_argv("weather") == [str(tmp_path / "QuillWeather.exe")]
    assert app_launcher.build_launch_argv("radio") == [str(tmp_path / "QuillRadio.exe")]


def test_frozen_standalone_lite_installed_alongside_launches(monkeypatch, tmp_path) -> None:
    lite = tmp_path / "QuillLite.exe"
    lite.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "QuillConverter.exe"), raising=False)
    assert app_launcher.build_launch_argv("quilllite") == [str(lite)]


def test_frozen_portable_sibling_in_adjacent_folder_launches(monkeypatch, tmp_path) -> None:
    # Portable layout: each app in its own folder under a shared parent, e.g.
    #   USB\QuillRadio\QuillRadio.exe   and   USB\QuillWeather\QuillWeather.exe
    # Radio must find Weather one level over (its own folder is not enough).
    (tmp_path / "QuillRadio").mkdir()
    (tmp_path / "QuillRadio" / "QuillRadio.exe").write_bytes(b"MZ")
    (tmp_path / "QuillWeather").mkdir()
    (tmp_path / "QuillWeather" / "QuillWeather.exe").write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(
        sys, "executable", str(tmp_path / "QuillRadio" / "QuillRadio.exe"), raising=False
    )
    assert app_launcher.build_launch_argv("weather") == [
        str(tmp_path / "QuillWeather" / "QuillWeather.exe")
    ]
    # And the reverse direction (Weather finding Radio) from Weather's folder.
    monkeypatch.setattr(
        sys, "executable", str(tmp_path / "QuillWeather" / "QuillWeather.exe"), raising=False
    )
    assert app_launcher.build_launch_argv("radio") == [
        str(tmp_path / "QuillRadio" / "QuillRadio.exe")
    ]


def test_app_names() -> None:
    assert app_launcher.app_name("weather") == "Quill Weather"
    assert app_launcher.app_name("radio") == "Quill Radio"


def test_studio_name_and_portable_identity_follow_the_runtime() -> None:
    from quill.core.runtime_apps import app_for_module

    studio = app_for_module("quill.apps.studio")
    assert studio is not None
    assert app_launcher.app_name("studio") == studio.display
    assert app_launcher.portable_sibling_dirname("studio") == "QuillAudioStudio"


@pytest.mark.parametrize("alongside", [True, False])
@pytest.mark.parametrize(
    ("folder", "executable"),
    [
        ("QuillAudioStudio", "QuillAudioStudio.exe"),
        ("QuillStudio", "QuillStudio.exe"),
    ],
)
def test_frozen_studio_preserves_shipping_and_rename_aliases(
    monkeypatch, tmp_path, alongside, folder, executable
) -> None:
    radio_dir = tmp_path / "QuillRadio"
    radio_dir.mkdir()
    studio_dir = radio_dir if alongside else tmp_path / folder
    studio_dir.mkdir(exist_ok=True)
    launcher = studio_dir / executable
    launcher.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(radio_dir / "QuillRadio.exe"))

    assert app_launcher.build_launch_argv("studio") == [str(launcher)]


def test_launch_app_unknown_key_is_false() -> None:
    assert app_launcher.launch_app("nope") is False


def test_launch_app_spawns_and_never_raises(monkeypatch) -> None:
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    spawned: dict = {}

    class _FakePopen:
        def __init__(self, argv, **kwargs):
            spawned["argv"] = argv

    monkeypatch.setattr("subprocess.Popen", _FakePopen)
    assert app_launcher.launch_app("weather") is True
    assert spawned["argv"][:2] == [sys.executable, "-m"]
    assert spawned["argv"][2] == "quill.apps.weather"


def test_launch_app_swallows_spawn_errors(monkeypatch) -> None:
    monkeypatch.setattr(sys, "frozen", False, raising=False)

    def _boom(*_a, **_k):
        raise OSError("no exec")

    monkeypatch.setattr("subprocess.Popen", _boom)
    assert app_launcher.launch_app("weather") is False  # error -> False, not a crash


def test_launch_argv_preserves_literal_arguments_and_reports_failure(monkeypatch) -> None:
    spawned: dict = {}

    class _FakePopen:
        def __init__(self, argv, **kwargs):
            spawned["argv"] = argv
            spawned.update(kwargs)

    monkeypatch.setattr("subprocess.Popen", _FakePopen)
    path = r"C:\Users\Test\My Scribe 文档.pdf"
    assert app_launcher.launch_argv(["C:\\QuillLite.exe", path]) is True
    assert spawned["argv"] == ["C:\\QuillLite.exe", path]

    def _boom(*_a, **_k):
        raise OSError("no exec")

    monkeypatch.setattr("subprocess.Popen", _boom)
    assert app_launcher.launch_argv(["C:\\QuillLite.exe", path]) is False


def test_a_sibling_does_not_inherit_the_fault_handler_or_our_identity(monkeypatch) -> None:
    """Open Quill Radio from Quill Weather's tray did nothing (2026-12-01).

    The native launcher sets PYTHONFAULTHANDLER=1 for the app it starts. A
    sibling spawned detached has no stderr, and with nowhere to write the
    interpreter exits 1 before any QUILL code runs, so the sibling silently
    never appeared.
    """
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.setenv("PYTHONFAULTHANDLER", "1")
    monkeypatch.setenv("QUILL_PRODUCT_NAME", "QuillWeather")
    monkeypatch.setenv("QUILL_PRODUCT_DISPLAY", "Quill Weather")
    monkeypatch.setenv("QUILL_PRODUCT_VERSION", "3.0.0")
    monkeypatch.setenv("QUILL_PORTABLE", "1")
    spawned: dict = {}

    class _FakePopen:
        def __init__(self, argv, **kwargs):
            spawned.update(kwargs)

    monkeypatch.setattr("subprocess.Popen", _FakePopen)
    assert app_launcher.launch_app("radio") is True
    env = spawned["env"]
    for name in (
        "PYTHONFAULTHANDLER",
        "QUILL_PRODUCT_NAME",
        "QUILL_PRODUCT_DISPLAY",
        "QUILL_PRODUCT_VERSION",
    ):
        assert name not in env
    assert env["QUILL_PORTABLE"] == "1"  # a portable family stays portable


def test_sibling_environment_leaves_the_caller_environment_alone() -> None:
    base = {"PYTHONFAULTHANDLER": "1", "PATH": "x"}
    assert app_launcher.sibling_environment(base) == {"PATH": "x"}
    assert base == {"PYTHONFAULTHANDLER": "1", "PATH": "x"}


# -- a sibling learns its own folder, never the caller's (2026-12-27) ----------
#
# Quill Radio 4.0.0 opened from QUILL Cast ran as "<runtime> -m quill.apps.radio"
# and inherited Cast's QUILL_LAUNCHER_DIR, so it looked for its What's New (and
# its version file) in Cast's folder.


def test_the_launcher_folder_is_not_inherited_by_a_sibling() -> None:
    base = {"QUILL_LAUNCHER_DIR": r"C:\Apps\QUILL Cast", "PATH": "x"}
    assert app_launcher.sibling_environment(base) == {"PATH": "x"}


def _packaged(monkeypatch, tmp_path, *, frozen: bool):
    runtime = tmp_path / "Runtime" / ("QuillVilleRuntime.exe" if frozen else "pythonw.exe")
    runtime.parent.mkdir(parents=True)
    runtime.write_bytes(b"MZ")
    monkeypatch.setattr(sys, "frozen", frozen, raising=False)
    monkeypatch.setattr(sys, "executable", str(runtime), raising=False)
    return runtime


def test_a_packaged_app_starts_a_portable_sibling_through_its_launcher(
    monkeypatch, tmp_path
) -> None:
    _packaged(monkeypatch, tmp_path, frozen=False)
    cast = tmp_path / "QuillCast"
    radio = tmp_path / "QuillRadio"
    cast.mkdir()
    radio.mkdir()
    (radio / "QuillRadio.exe").write_bytes(b"MZ")
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(cast))
    assert app_launcher.build_launch_argv("radio") == [str(radio / "QuillRadio.exe")]


def test_a_packaged_app_starts_an_installed_sibling_through_its_launcher(
    monkeypatch, tmp_path
) -> None:
    _packaged(monkeypatch, tmp_path, frozen=True)
    installed = tmp_path / "Programs" / "Quill Radio" / "QuillRadio.exe"
    installed.parent.mkdir(parents=True)
    installed.write_bytes(b"MZ")
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(tmp_path / "Programs" / "QUILL Cast"))
    from quill.core import runtime_apps

    asked: list[str] = []
    monkeypatch.setattr(
        runtime_apps, "installed_launcher", lambda app: asked.append(app.ref_id) or installed
    )
    assert app_launcher.build_launch_argv("radio") == [str(installed)]
    assert asked == ["radio"]


def test_with_no_sibling_launcher_the_runtime_runs_it_without_the_callers_folder(
    monkeypatch, tmp_path
) -> None:
    runtime = _packaged(monkeypatch, tmp_path, frozen=True)
    monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(tmp_path / "QUILL Cast"))
    from quill.core import runtime_apps

    monkeypatch.setattr(runtime_apps, "installed_launcher", lambda _app: None)
    assert app_launcher.build_launch_argv("radio") == [str(runtime), "-m", "quill.apps.radio"]
    spawned: dict = {}

    class _FakePopen:
        def __init__(self, argv, **kwargs):
            spawned.update(kwargs)

    monkeypatch.setattr("subprocess.Popen", _FakePopen)
    assert app_launcher.launch_app("radio") is True
    assert "QUILL_LAUNCHER_DIR" not in spawned["env"]


def test_a_dev_run_keeps_python_dash_m(monkeypatch) -> None:
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    monkeypatch.delenv("QUILL_LAUNCHER_DIR", raising=False)
    assert app_launcher.build_launch_argv("radio") == [sys.executable, "-m", "quill.apps.radio"]
