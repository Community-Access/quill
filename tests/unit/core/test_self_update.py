from __future__ import annotations

import os
import subprocess as _subprocess
import sys as _sys
import zipfile
from pathlib import Path

import pytest

import quill.core.self_update as su
from quill.core.self_update import (
    SelfUpdateError,
    build_apply_update_script,
    install_root_and_exe,
    stage_portable_update,
)


@pytest.fixture(autouse=True)
def _family_signed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Windows says every download here is the family's (see test_update_signature_policy)."""
    from quill.core.updater import signature_policy, update_trust
    from quill.platform.windows.authenticode import VALID, SignatureCheck

    monkeypatch.setattr(update_trust, "_publisher", lambda: "Jeffrey Bishop")
    monkeypatch.setattr(
        signature_policy,
        "default_verify",
        lambda _p: SignatureCheck(VALID, signer="Jeffrey Bishop"),
    )


# --- build_apply_update_script (pure) ---------------------------------------


def _portable_script() -> str:
    return build_apply_update_script(
        pid=4242,
        mode="portable",
        install_dir=Path(r"C:\Apps\QuillRadio"),
        exe_path=Path(r"C:\Apps\QuillRadio\QuillRadio.exe"),
        log_path=Path(r"C:\Users\me\AppData\Roaming\Quill\updates\apply-update.log"),
        source_dir=Path(r"C:\Users\me\AppData\Roaming\Quill\updates\staging\app"),
    )


def test_portable_script_waits_for_pid_then_copies_excluding_data_then_relaunches() -> None:
    script = _portable_script()
    assert "4242" in script
    assert "pid eq 4242" in script.lower()
    assert "robocopy" in script.lower()
    assert r'"C:\Apps\QuillRadio\data"' in script  # excluded via /XD
    assert "/xd" in script.lower()
    assert r'"C:\Apps\QuillRadio\QuillRadio.exe"' in script
    assert "apply-update.log" in script


def test_installer_script_runs_setup_silent_not_elevated_then_relaunches() -> None:
    """Every QuillVille installer is per-user, so the helper never asks for an
    administrator (2026-10-15): -Verb RunAs cost a UAC prompt for nothing, and a
    standard user's update went into the administrator's profile."""
    script = build_apply_update_script(
        pid=99,
        mode="installer",
        install_dir=Path(r"C:\Program Files\Quill Radio"),
        exe_path=Path(r"C:\Program Files\Quill Radio\QuillRadio.exe"),
        log_path=Path(r"C:\Users\me\AppData\Roaming\Quill\updates\apply-update.log"),
        setup_exe=Path(r"C:\Users\me\AppData\Roaming\Quill\updates\Setup-2.0.3.exe"),
    )
    assert "Start-Process" in script
    assert "RunAs" not in script
    assert "exit $p.ExitCode" in script
    assert "-ErrorAction Stop" in script
    assert "if ($null -eq $p.ExitCode) { exit 1 }" in script
    assert 'if not "%INSTALLRC%"=="0" goto :installfailed' in script
    assert "/VERYSILENT" in script
    assert "Setup-2.0.3.exe" in script
    assert r'"C:\Program Files\Quill Radio\QuillRadio.exe"' in script


def test_portable_mode_requires_source_dir() -> None:
    with pytest.raises(SelfUpdateError):
        build_apply_update_script(
            pid=1,
            mode="portable",
            install_dir=Path(r"C:\a"),
            exe_path=Path(r"C:\a\x.exe"),
            log_path=Path(r"C:\a\l.log"),
            source_dir=None,
        )


def test_installer_mode_requires_setup_exe() -> None:
    with pytest.raises(SelfUpdateError):
        build_apply_update_script(
            pid=1,
            mode="installer",
            install_dir=Path(r"C:\a"),
            exe_path=Path(r"C:\a\x.exe"),
            log_path=Path(r"C:\a\l.log"),
            setup_exe=None,
        )


# --- staging + install detection --------------------------------------------


def _make_zip(path: Path, arcnames: list[str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name in arcnames:
            zf.writestr(name, b"x")


def test_stage_flat_layout_returns_root_with_exe(tmp_path: Path) -> None:
    zip_path = tmp_path / "portable.zip"
    _make_zip(zip_path, ["QuillRadio.exe", "tools/ffmpeg/ffmpeg.exe"])
    root = stage_portable_update(zip_path, tmp_path / "staging", exe_name="QuillRadio.exe")
    assert (root / "QuillRadio.exe").is_file()


def test_stage_descends_single_wrapping_folder(tmp_path: Path) -> None:
    zip_path = tmp_path / "portable.zip"
    _make_zip(zip_path, ["QuillRadio-2.0.3/QuillRadio.exe", "QuillRadio-2.0.3/docs/readme.txt"])
    root = stage_portable_update(zip_path, tmp_path / "staging", exe_name="QuillRadio.exe")
    assert root.name == "QuillRadio-2.0.3"
    assert (root / "QuillRadio.exe").is_file()


def test_stage_rejects_zip_without_exe(tmp_path: Path) -> None:
    zip_path = tmp_path / "portable.zip"
    _make_zip(zip_path, ["readme.txt"])
    with pytest.raises(SelfUpdateError):
        stage_portable_update(zip_path, tmp_path / "staging", exe_name="QuillRadio.exe")


def test_install_root_and_exe_is_none_in_dev_run() -> None:
    assert install_root_and_exe() is None


# --- begin_self_update orchestration ----------------------------------------


def test_begin_self_update_portable_stages_and_launches(tmp_path, monkeypatch) -> None:
    install = tmp_path / "install"
    (install / "data").mkdir(parents=True)
    (install / "QuillRadio.exe").write_bytes(b"old")
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "QuillRadio.exe"))

    zip_path = tmp_path / "updates" / "QuillRadio-Portable-2.0.3.zip"
    zip_path.parent.mkdir(parents=True)
    _make_zip(zip_path, ["QuillRadio.exe"])

    launched: dict = {}

    def _fake_launch(script, helper_dir):
        launched["script"] = script
        return helper_dir / "apply-update.bat"

    monkeypatch.setattr(su, "write_and_launch_helper", _fake_launch)

    su.begin_self_update(
        download_path=zip_path, portable=True, app_data_dir=tmp_path / "appdata", pid=1234
    )
    assert "robocopy" in launched["script"].lower()
    assert "1234" in launched["script"]
    assert (tmp_path / "appdata" / "updates" / "staging" / "QuillRadio.exe").is_file()


def test_begin_self_update_installer_builds_installer_script(tmp_path, monkeypatch) -> None:
    install = tmp_path / "install"
    install.mkdir(parents=True)
    (install / "QuillRadio.exe").write_bytes(b"old")
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "QuillRadio.exe"))
    setup = tmp_path / "updates" / "Setup-2.0.3.exe"
    setup.parent.mkdir(parents=True)
    setup.write_bytes(b"setup")
    captured: dict = {}

    def _fake_launch(script, helper_dir):
        captured["script"] = script
        return helper_dir / "apply-update.bat"

    monkeypatch.setattr(su, "write_and_launch_helper", _fake_launch)

    su.begin_self_update(
        download_path=setup, portable=False, app_data_dir=tmp_path / "appdata", pid=7
    )
    assert "/VERYSILENT" in captured["script"]
    assert "Setup-2.0.3.exe" in captured["script"]


def test_begin_self_update_raises_in_dev_run(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(su, "install_root_and_exe", lambda: None)
    with pytest.raises(SelfUpdateError):
        su.begin_self_update(
            download_path=tmp_path / "x.zip", portable=True, app_data_dir=tmp_path, pid=1
        )


# --- end-to-end helper batch (Windows only) ---------------------------------


@pytest.mark.skipif(not _sys.platform.startswith("win"), reason="Windows helper batch")
def test_helper_launches_in_hidden_console_not_detached(tmp_path, monkeypatch) -> None:
    # #1191: the update helper must run in ONE hidden console (CREATE_NO_WINDOW),
    # NOT DETACHED_PROCESS. Detached gives cmd.exe no console, so its tasklist |
    # find wait-loop child popped its own visible "find" terminal that stole
    # focus and left the update hanging.
    captured: dict = {}

    class _FakeSub:
        CREATE_NO_WINDOW = 0x08000000
        DETACHED_PROCESS = 0x00000008

        @staticmethod
        def Popen(cmd, **kwargs):
            captured["flags"] = kwargs.get("creationflags", 0)
            return object()

    monkeypatch.setattr(su, "subprocess", _FakeSub)
    monkeypatch.setattr(su.os, "name", "nt")
    su.write_and_launch_helper("@echo off\n", tmp_path)

    flags = captured["flags"]
    assert flags & _FakeSub.CREATE_NO_WINDOW  # hidden console
    assert not (flags & _FakeSub.DETACHED_PROCESS)  # never detached (the #1191 bug)
    # Out of the launcher's kill-on-close job (the 2026-09-30 bug).
    assert flags & su._CREATE_BREAKAWAY_FROM_JOB


def test_a_job_that_forbids_breakaway_falls_back_to_wmi(monkeypatch, tmp_path: Path) -> None:
    """An installed launcher from before the fix does not allow breakaway."""
    calls: list = []

    class _FakeSub:
        CREATE_NO_WINDOW = 0x08000000

        @staticmethod
        def Popen(cmd, **kwargs):
            raise PermissionError(5, "Access is denied")

        @staticmethod
        def list2cmdline(args):
            return " ".join(args)

        @staticmethod
        def run(cmd, **kwargs):
            calls.append(cmd)
            return type("R", (), {"returncode": 0})()

    monkeypatch.setattr(su, "subprocess", _FakeSub)
    monkeypatch.setattr(su.os, "name", "nt")
    su.write_and_launch_helper("@echo off\n", tmp_path)
    assert calls and calls[0][0] == "powershell.exe"
    assert "Win32_Process" in calls[0][-1] and "ShowWindow=[uint16]0" in calls[0][-1]


def test_wmi_refusing_is_an_error_the_app_stays_open_for(monkeypatch, tmp_path: Path) -> None:
    class _FakeSub:
        CREATE_NO_WINDOW = 0x08000000

        @staticmethod
        def Popen(cmd, **kwargs):
            raise PermissionError(5, "Access is denied")

        @staticmethod
        def list2cmdline(args):
            return " ".join(args)

        @staticmethod
        def run(cmd, **kwargs):
            return type("R", (), {"returncode": 9})()

    monkeypatch.setattr(su, "subprocess", _FakeSub)
    monkeypatch.setattr(su.os, "name", "nt")
    with pytest.raises(su.SelfUpdateError):
        su.write_and_launch_helper("@echo off\n", tmp_path)


def test_portable_helper_batch_copies_and_preserves_data(tmp_path: Path) -> None:
    install = tmp_path / "install"
    (install / "data").mkdir(parents=True)
    (install / "QuillRadio.exe").write_text("OLD", encoding="utf-8")
    (install / "data" / "favorites.json").write_text("keep me", encoding="utf-8")

    source = tmp_path / "staging" / "app"
    source.mkdir(parents=True)
    (source / "QuillRadio.exe").write_text("NEW", encoding="utf-8")
    (source / "docs").mkdir()
    (source / "docs" / "readme.txt").write_text("hello", encoding="utf-8")
    # Every portable zip ships a data folder (it marks the copy portable). With
    # only the installed data folder excluded, robocopy walked into this one and
    # /MIR purged the user's files as "extra" (2026-10-15).
    (source / "data").mkdir()
    (source / "data" / "README.txt").write_text("shipped", encoding="utf-8")

    log = tmp_path / "apply.log"
    # Relaunch target: a .cmd that exits immediately, so running the real script
    # end-to-end never opens a lingering console or steals focus on this box.
    relaunch = tmp_path / "relaunch.cmd"
    relaunch.write_text("@exit /b 0\r\n", encoding="utf-8")
    script = build_apply_update_script(
        pid=999999,  # already-gone PID: the wait loop falls straight through
        mode="portable",
        install_dir=install,
        exe_path=relaunch,
        log_path=log,
        source_dir=source,
    )
    bat = tmp_path / "apply-update.bat"
    bat.write_text(script, encoding="utf-8")
    _subprocess.run(["cmd.exe", "/c", str(bat)], check=False, timeout=60)

    assert (install / "QuillRadio.exe").read_text(encoding="utf-8") == "NEW"
    assert (install / "docs" / "readme.txt").read_text(encoding="utf-8") == "hello"
    assert (install / "data" / "favorites.json").read_text(encoding="utf-8") == "keep me"


def test_helper_batch_switches_to_utf8_before_any_path(tmp_path: Path) -> None:
    """cmd reads the file in the OEM code page; the paths are UTF-8 (#2319)."""
    script = build_apply_update_script(
        pid=1,
        mode="portable",
        install_dir=tmp_path / "José Müller",
        exe_path=tmp_path / "José Müller" / "app.exe",
        log_path=tmp_path / "José Müller" / "apply.log",
        source_dir=tmp_path / "staging" / "app",
    )
    lines = script.splitlines()
    assert lines[0] == "@echo off"
    assert lines[1] == "@chcp 65001 >nul"
    assert "José Müller" in script


@pytest.mark.skipif(os.name != "nt", reason="cmd.exe")
def test_helper_batch_finds_a_non_ascii_path_when_run_for_real(tmp_path: Path) -> None:
    import subprocess

    folder = tmp_path / "José Müller"
    folder.mkdir()
    log = folder / "apply.log"
    relaunch = folder / "relaunch.cmd"
    relaunch.write_text("@exit /b 0\r\n", encoding="utf-8")
    install = folder / "install"
    install.mkdir()
    source = folder / "staging" / "app"
    source.mkdir(parents=True)
    (source / "app.exe").write_text("NEW", encoding="utf-8")
    script = build_apply_update_script(
        pid=999999,
        mode="portable",
        install_dir=install,
        exe_path=relaunch,
        log_path=log,
        source_dir=source,
    )
    bat = tmp_path / "h.bat"
    bat.write_text(script, encoding="utf-8")
    subprocess.run(
        ["cmd.exe", "/c", str(bat)],
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        timeout=60,
        check=False,
    )
    assert (install / "app.exe").read_text(encoding="utf-8") == "NEW"
    assert "[apply] done" in log.read_text(encoding="utf-8", errors="replace")


def test_each_helper_gets_its_own_file_and_stale_ones_are_swept(
    monkeypatch, tmp_path: Path
) -> None:
    """A long-lived on-close helper must not be rewritten by the next update (#2322)."""

    class _FakeSub:
        CREATE_NO_WINDOW = 0x08000000

        @staticmethod
        def Popen(cmd, **kwargs):
            return object()

    monkeypatch.setattr(su, "subprocess", _FakeSub)
    stale = tmp_path / "apply-update-1-deadbeef.bat"
    stale.write_text("old", encoding="utf-8")
    old = stale.stat().st_mtime - 3 * 86400
    os.utime(stale, (old, old))
    fresh = tmp_path / "apply-update-2-cafef00d.bat"
    fresh.write_text("running", encoding="utf-8")

    first = su.write_and_launch_helper("@echo off\n", tmp_path)
    second = su.write_and_launch_helper("@echo off\n", tmp_path)

    assert first != second
    assert first.parent == tmp_path and first.name.startswith("apply-update-")
    assert first.read_text(encoding="utf-8").startswith("@echo off")
    assert not stale.exists()
    assert fresh.read_text(encoding="utf-8") == "running"


def test_portable_update_in_a_read_only_folder_is_a_plain_error(
    monkeypatch, tmp_path: Path
) -> None:
    """Preflight before the app closes (#2321)."""
    install = tmp_path / "app"
    install.mkdir()
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "a.exe"))
    monkeypatch.setattr(su, "_probe_writable", lambda folder: False)
    launched: list[object] = []
    monkeypatch.setattr(su, "write_and_launch_helper", lambda *a, **k: launched.append(a))
    with pytest.raises(su.SelfUpdateError, match="can't change"):
        su.begin_self_update(
            download_path=tmp_path / "x.zip",
            portable=True,
            app_data_dir=tmp_path / "data",
        )
    assert not launched


def test_an_oserror_while_staging_becomes_a_self_update_error(monkeypatch, tmp_path: Path) -> None:
    install = tmp_path / "app"
    install.mkdir()
    monkeypatch.setattr(su, "install_root_and_exe", lambda: (install, install / "a.exe"))

    def _boom(self, *a, **k):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(Path, "mkdir", _boom)
    with pytest.raises(su.SelfUpdateError, match="could not be written"):
        su.begin_self_update(
            download_path=tmp_path / "x.exe",
            portable=False,
            app_data_dir=tmp_path / "data",
        )


def test_probe_writable_tells_a_writable_folder_from_a_missing_one(tmp_path: Path) -> None:
    assert su._probe_writable(tmp_path)
    assert not su._probe_writable(tmp_path / "nope")
