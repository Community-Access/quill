"""The shared update journey keeps the edition, exits first, and never elevates (#3964).

A real Weather 2.2.0 portable upgrade downloaded the shared installer, hid the
app in the tray instead of exiting, and started Setup with ``-Verb RunAs``
after waiting only 60 seconds. These tests hold the three halves of the fix
with fakes only: fake release lists, stand-in processes and temp folders.
Nothing here downloads, installs or elevates anything.

1. **The edition.** A portable copy is never handed Setup -- not by the
   download step, not by the quiet Beta/Dev download, and not by the helper,
   which asks the folder it will replace rather than the shared runtime.
2. **The exit.** The quiet-download offer closes through the deliberate exit,
   like the two AppShell callbacks; the helper waits five minutes, and an app
   still open then is left alone and told why on its next start.
3. **No forced elevation.** No variant of the helper asks for RunAs.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.core.self_update as su
from quill.core import install_edition
from quill.core.updater import apply, preflight
from quill.core.updater.history import read_events

SETUP_URL = "https://github.com/o/r/releases/download/v4/Quill-Inkwell-Setup-Shared-4.0.0.exe"
ZIP_URL = "https://github.com/o/r/releases/download/v4/Quill-Inkwell-Portable-4.0.0.zip"


def _portable_bundle(tmp_path: Path) -> Path:
    """A portable folder as it ships: the launcher and its own data folder."""
    bundle = tmp_path / "My Weather"
    (bundle / "data").mkdir(parents=True)
    (bundle / "QuillWeather.exe").touch()
    return bundle


# -- 1. the edition ------------------------------------------------------------


def test_a_portable_copy_is_never_given_setup_by_the_helper(tmp_path) -> None:
    bundle = _portable_bundle(tmp_path)
    setup = tmp_path / "Quill-Weather-Setup-Shared-3.0.0.exe"
    problem = preflight.edition_problem(bundle, setup, portable=True, version="3.0.0")
    assert "portable copy" in problem and "version 3.0.0" in problem
    assert "nothing was changed" in problem


def test_the_folder_decides_even_when_the_check_thought_installed(tmp_path) -> None:
    """The observed case: a legacy portable launcher on a shared runtime whose
    own folder says "installer", so the check passed ``portable=False``."""
    bundle = _portable_bundle(tmp_path)
    assert install_edition.detect(bundle) == install_edition.PORTABLE
    setup = tmp_path / "Quill-Weather-Setup-Shared-3.0.0.exe"
    assert preflight.edition_problem(bundle, setup, portable=False, version="3.0.0")


def test_matching_editions_pass_and_a_zip_never_runs_as_setup(tmp_path) -> None:
    bundle = _portable_bundle(tmp_path)
    installed = tmp_path / "Installed"
    installed.mkdir()
    (installed / "unins000.exe").touch()
    zip_file = tmp_path / "Quill-Weather-Portable-3.0.0.zip"
    setup = tmp_path / "Quill-Weather-Setup-Shared-3.0.0.exe"
    assert preflight.edition_problem(bundle, zip_file, portable=True, version="3") == ""
    assert preflight.edition_problem(installed, setup, portable=False, version="3") == ""
    assert "portable zip" in preflight.edition_problem(
        installed, zip_file, portable=False, version="3"
    )


def test_begin_self_update_refuses_before_anything_is_staged(tmp_path, monkeypatch) -> None:
    bundle = _portable_bundle(tmp_path)
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (bundle, bundle / "QuillWeather.exe"))

    def _no_helper(*_a: object, **_k: object) -> None:
        pytest.fail("no helper may start for the wrong edition")

    monkeypatch.setattr(su, "write_and_launch_helper", _no_helper)
    profile = tmp_path / "profile"
    with pytest.raises(su.SelfUpdateError, match="portable copy"):
        su.begin_self_update(
            download_path=tmp_path / "Quill-Weather-Setup-Shared-3.0.0.exe",
            portable=False,
            app_data_dir=profile,
            version="3.0.0",
        )
    assert not (profile / "updates").exists()  # nothing pending, nothing staged


def _download(portable: bool, url: str, tmp_path: Path) -> tuple[list[tuple], list[str]]:
    from quill.ui.update_download import download_and_offer_install

    boxes: list[tuple] = []
    submitted: list[str] = []
    download_and_offer_install(
        None,  # type: ignore[arg-type] - never shown: the guard answers first
        release=SimpleNamespace(download_url=url, version="4.0.0"),
        target_dir=tmp_path / "updates",
        portable=portable,
        announce=lambda _m: None,
        show_message_box=lambda *a, **_k: boxes.append(a),
        show_modal_dialog=lambda *_a: 0,
        submit=lambda name, *_a, **_k: submitted.append(name),
        close_app=lambda: pytest.fail("nothing may close"),
    )
    return boxes, submitted


def test_a_portable_copy_offered_setup_is_told_plainly_and_downloads_nothing(tmp_path) -> None:
    boxes, submitted = _download(True, SETUP_URL, tmp_path)
    assert submitted == []
    assert not (tmp_path / "updates").exists()
    assert len(boxes) == 1
    assert boxes[0][0] == preflight.no_portable_update_text("4.0.0")
    assert "has no portable download" in boxes[0][0]


@pytest.mark.parametrize(("portable", "url"), [(True, ZIP_URL), (False, SETUP_URL)])
def test_the_matching_download_still_goes_ahead(tmp_path, portable, url) -> None:
    boxes, submitted = _download(portable, url, tmp_path)
    assert boxes == []
    assert submitted == ["app-update-download"]


def test_no_quiet_setup_download_for_a_portable_copy(monkeypatch) -> None:
    from quill.ui.updates import background

    monkeypatch.setattr(background, "silent_found", lambda **_k: pytest.fail("no download"))
    shell = SimpleNamespace(_running_portable_build=lambda: True)
    release = SimpleNamespace(download_url=SETUP_URL, version="4.0.0")
    assert background.shell_found(shell, "inkwell", release, None, "3.0.0") is False


# -- 2. the exit ---------------------------------------------------------------


def test_the_quiet_download_offer_closes_through_the_deliberate_exit(monkeypatch) -> None:
    """``frame.Close`` is minimize-to-tray in Weather; the update then waited
    on an app that never exited. The AppShell callbacks were fixed earlier;
    this was the third route to the same close."""
    from quill.ui.updates import background, quiet

    captured: dict[str, object] = {}

    def _silent_found(**kwargs: object) -> bool:
        kwargs["on_ready"](Path("update.zip"))  # type: ignore[operator]
        return True

    monkeypatch.setattr(background, "silent_found", _silent_found)
    monkeypatch.setattr(quiet, "shell_offer_when_quiet", lambda _s, _k, _r, offer: offer())
    monkeypatch.setattr(background, "offer_downloaded", lambda *_a, **k: captured.update(k))

    def _exit() -> None: ...

    shell = SimpleNamespace(
        _running_portable_build=lambda: True,
        _task_manager=SimpleNamespace(submit=None),
        _set_status=None,
        _announce=None,
        _show_message_box=None,
        _show_modal_dialog=None,
        _update_app_name=lambda: "Quill Weather",
        _exit_application=_exit,
        frame=SimpleNamespace(Close=lambda: pytest.fail("frame.Close hides in the tray")),
    )
    release = SimpleNamespace(download_url=ZIP_URL, version="4.0.0")
    assert background.shell_found(shell, "weather", release, None, "3.0.0") is True
    assert captured["close_app"] is _exit


def test_the_helper_waits_five_minutes_and_then_changes_nothing(tmp_path) -> None:
    result = tmp_path / "apply-result.json"
    script = su.build_apply_update_script(
        pid=4242,
        mode="installer",
        install_dir=tmp_path / "App",
        exe_path=tmp_path / "App" / "QuillWeather.exe",
        log_path=tmp_path / "apply-update.log",
        setup_exe=tmp_path / "Setup.exe",
        result_file=result,
        from_version="2.2.0",
        to_version="3.0.0",
    )
    assert su._PID_WAIT_SECONDS == 300  # "five minutes" in the notice below
    lines = script.splitlines()
    limit = lines.index("if %WAITED% LSS 300 goto :waitloop")
    give_up = lines[limit + 1 : limit + 4]
    assert "still open after 300s" in give_up[0]
    assert '"still_open": true' in give_up[1]
    assert give_up[2] == "goto :applyend"
    # Giving up skips Setup and the restart: both sit between there and the end.
    end = lines.index(":applyend")
    assert end > next(i for i, line in enumerate(lines) if "Start-Process" in line) > limit


def test_the_next_start_says_the_app_was_still_open(tmp_path) -> None:
    updates = tmp_path / "updates"
    apply.record_pending(
        updates, app_key="weather", from_version="2.2.0", to_version="3.0.0", setup=None
    )
    apply.result_path(updates).write_text(
        json.dumps({"version": "2.2.0", "still_open": True, "failed_version": "3.0.0"}),
        encoding="utf-8",
    )
    history_file = tmp_path / "history.jsonl"
    report = apply.confirm_started(
        updates,
        app_key="weather",
        app_name="Quill Weather",
        version="2.2.0",
        history_path=history_file,
        channel="stable",
    )
    assert report.install_failed == "3.0.0"
    assert "was still open five minutes after" in report.notice
    assert "Check for Updates" in report.notice
    assert not apply.result_path(updates).exists()  # said once
    events = read_events("weather", path=history_file)
    assert [e.kind for e in events] == ["failed"]


@pytest.mark.skipif(sys.platform != "win32", reason="the helper is a Windows batch file")
@pytest.mark.timeout(120)
def test_the_helper_run_for_real_leaves_a_still_open_app_alone(tmp_path) -> None:
    """A stand-in app that does not exit, a three-second limit, and a Setup
    that must never start: the helper gives up, writes still_open, and starts
    nothing (the app is still running)."""
    launches = tmp_path / "launches.txt"
    app = tmp_path / "app.py"
    app.write_text(f"open({str(launches)!r}, 'a').write('started\\n')\n", encoding="utf-8")
    setup = tmp_path / "setup.py"  # would record itself if it ever ran
    setup.write_text(f"open({str(launches)!r}, 'a').write('setup\\n')\n", encoding="utf-8")
    result = tmp_path / "updates" / "apply-result.json"
    result.parent.mkdir()
    log = tmp_path / "updates" / "apply-update.log"
    still_open = subprocess.Popen(  # noqa: S603 - a stand-in for the app
        [sys.executable, "-c", "import time; time.sleep(90)"],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        script = su.build_apply_update_script(
            pid=still_open.pid,
            mode="installer",
            install_dir=tmp_path,
            exe_path=Path(sys.executable).with_name("pythonw.exe"),
            relaunch_args=[str(app)],
            log_path=log,
            setup_exe=setup,
            wait_limit_seconds=3,
            result_file=result,
            from_version="2.2.0",
            to_version="3.0.0",
        )
        bat = tmp_path / "helper" / "apply-update.bat"
        bat.parent.mkdir()
        bat.write_text(script, encoding="utf-8")
        subprocess.run(  # noqa: S603 - our own generated batch, against temp folders
            ["cmd.exe", "/c", str(bat)],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            timeout=90,
            check=False,
        )
        time.sleep(1.0)  # anything started late would show up here
        assert still_open.poll() is None  # the helper never touched it
    finally:
        still_open.kill()
        still_open.wait(timeout=10)
    assert not launches.exists(), launches.read_text(encoding="utf-8")
    text = log.read_text(encoding="utf-8", errors="replace")
    assert "still open after 3s" in text
    assert "running the installer" not in text
    assert json.loads(result.read_text(encoding="utf-8")) == {
        "version": "2.2.0",
        "still_open": True,
        "failed_version": "3.0.0",
    }


# -- 3. no forced elevation ---------------------------------------------------


def _variants(tmp_path: Path) -> dict[str, str]:
    base = {
        "pid": 7,
        "install_dir": tmp_path / "App",
        "exe_path": tmp_path / "App" / "QuillWeather.exe",
        "log_path": tmp_path / "apply-update.log",
    }
    health = {
        "health_marker": tmp_path / "started-3.0.0.ok",
        "result_file": tmp_path / "apply-result.json",
        "from_version": "2.2.0",
        "to_version": "3.0.0",
    }
    setup = {"mode": "installer", "setup_exe": tmp_path / "Setup.exe", "channel": "stable"}
    portable = {"mode": "portable", "source_dir": tmp_path / "staging", "swap": True}
    return {
        "installer": su.build_apply_update_script(**base, **setup),  # type: ignore[arg-type]
        "installer, health check and undo": su.build_apply_update_script(
            **base,  # type: ignore[arg-type]
            **setup,
            **health,
            rollback_setup=tmp_path / "rollback" / "Setup-2.2.0.exe",
        ),
        "installer on close": su.build_apply_update_script(
            **base,  # type: ignore[arg-type]
            **setup,
            relaunch=False,
            wait_limit_seconds=None,
        ),
        "portable swap and undo": su.build_apply_update_script(**base, **portable, **health),  # type: ignore[arg-type]
    }


def test_no_helper_variant_asks_for_administrator_rights(tmp_path) -> None:
    for name, script in _variants(tmp_path).items():
        lowered = script.lower()
        assert "runas" not in lowered, name
        assert "-verb" not in lowered, name
    # Setup runs (and is undone) as the user, with Inno deciding for itself.
    assert _variants(tmp_path)["installer, health check and undo"].count("Start-Process") == 2
