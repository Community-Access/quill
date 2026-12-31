"""An installer QuillVille starts finishes even when it has to close QuillVille.

The launch-day bug (2026-12-24): installing Quill Weather 3.2.0, whose shared
runtime was newer than QuillVille's, had Restart Manager close QuillVille --
and with it, through the launcher's kill-on-close job, the setup itself.
``quill.core.quillville.install_handoff`` runs the setup outside that job under
a watcher that keeps the exit code and reopens QuillVille; these tests hold the
watcher's script, the records the next QuillVille reads, and (on Windows) one
real run of the watcher against a stand-in setup.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from quill.core.quillville import install_handoff as handoff
from quill.core.quillville.install_handoff import InstallRecord, Outcome


def _record(key: str = "weather", asset: str = "Quill-Weather-Setup-Shared-3.2.0.exe", **kw):
    values = {
        "key": key,
        "name": "Quill Weather",
        "version": "3.2.0",
        "action": "install",
        "asset_name": asset,
        "created": time.time(),
    }
    values.update(kw)
    return InstallRecord(**values)


# -- the watcher's script -------------------------------------------------------------


def test_the_watcher_keeps_the_code_and_reopens_quillville_only_when_it_is_gone() -> None:
    script = handoff.watcher_script(
        Path(r"C:\Temp\QuillVille\Setup.exe"),
        Path(r"C:\Temp\QuillVille\installs\Setup.exe.code"),
        pid=4242,
        program=r"C:\Runtime\QuillVilleRuntime.exe",
        relaunch=[r"C:\Programs\QuillVille\QuillVille.exe"],
    )
    assert "Start-Process -FilePath 'C:\\Temp\\QuillVille\\Setup.exe' -PassThru" in script
    assert "SetForegroundWindow" not in script  # a quiet setup has no window to bring forward
    assert "$null = $p.Handle" in script  # or Windows PowerShell loses ExitCode
    # The code is written whole (a temp file, then a rename), before anything else.
    assert script.index("Set-Content") < script.index("Move-Item") < script.index("Get-Process")
    assert "Get-Process -Id 4242" in script
    assert "Start-Process -FilePath 'C:\\Programs\\QuillVille\\QuillVille.exe'" in script
    assert "-ArgumentList" not in script.split("Get-Process", 1)[1]


def test_the_watcher_quotes_every_path_and_passes_the_python_fallback() -> None:
    script = handoff.watcher_script(
        Path(r"C:\Users\O'Brien\Setup.exe"),
        Path(r"C:\Users\O'Brien\installs\Setup.exe.code"),
        pid=1,
        program="python.exe",
        relaunch=["python.exe", "-m", "quill.apps.quillville"],
    )
    assert "'C:\\Users\\O''Brien\\Setup.exe'" in script
    assert "-ArgumentList '-m','quill.apps.quillville'" in script


def test_the_setup_gets_its_quiet_switches_each_carrying_its_own_quotes() -> None:
    from quill.core.updater.setup_progress import quiet_arguments

    args = quiet_arguments(
        log=Path(r"C:\Users\O'Brien\logs\Setup.txt"),
        progress=Path(r"C:\Temp\installs\Setup.exe.progress"),
        first_install=False,
    )
    script = handoff.watcher_script(
        Path(r"C:\Temp\Setup.exe"),
        Path(r"C:\Temp\installs\Setup.exe.code"),
        pid=1,
        program="p",
        relaunch=["QuillVille.exe"],
        setup_args=args,
    )
    started = script.split("\r\n")[2]
    assert started.startswith(
        "  $p = Start-Process -FilePath 'C:\\Temp\\Setup.exe' -ArgumentList "
        "'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"
        "'/LOG=\"C:\\Users\\O''Brien\\logs\\Setup.txt\"',"
        "'/PROGRESSFILE=\"C:\\Temp\\installs\\Setup.exe.progress\"' -PassThru"
    ), started


def test_the_full_wizard_is_brought_to_the_front() -> None:
    script = handoff.watcher_script(
        Path(r"C:\Temp\Setup.exe"),
        Path(r"C:\Temp\installs\Setup.exe.code"),
        pid=1,
        program="p",
        relaunch=["QuillVille.exe"],
        setup_args=['/LOG="C:\\Temp\\x.txt"'],
        bring_to_front=True,
    )
    # After the setup starts and before the wait: its child's window, forward.
    assert script.index("$null = $p.Handle") < script.index("SetForegroundWindow")
    assert script.index("SetForegroundWindow") < script.index("$p.WaitForExit()")
    assert "ParentProcessId=$($p.Id)" in script
    assert "} catch { }" in script  # a failure here never stops the wait


def test_first_install_and_update_pass_different_choices(tmp_path) -> None:
    from quill.core.updater.setup_progress import quiet_arguments

    log = tmp_path / "s.txt"
    first = quiet_arguments(log=log, progress=None, first_install=True)
    update = quiet_arguments(log=log, progress=None, first_install=False)
    wizard = quiet_arguments(log=log, progress=None, first_install=True, show_wizard=True)
    # The owner's defaults (2026-12-29): a desktop icon, no documentation.
    assert "/TYPE=compact" in first and "/DESKTOPICON=yes" in first
    # An update keeps what was chosen last time: Inno does, when it runs quietly.
    assert "/TYPE=compact" not in update and "/DESKTOPICON=yes" not in update
    assert update[:3] == ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
    # The full wizard asks the person instead.
    assert wizard == [f'/LOG="{log}"']


def test_the_installer_is_started_outside_quillvilles_job(monkeypatch, tmp_path) -> None:
    seen: list[int] = []

    class FakePopen:
        pid = 99

        def __init__(self, _command, *, creationflags=0, **_kw) -> None:
            seen.append(creationflags)

    monkeypatch.setattr(handoff.subprocess, "Popen", FakePopen)
    assert handoff._start_outside_job(["powershell.exe"], tmp_path) == 99
    assert seen[0] & 0x01000000  # CREATE_BREAKAWAY_FROM_JOB


def test_a_launcher_without_breakaway_falls_back_to_wmi(monkeypatch, tmp_path) -> None:
    def refuse(*_a, **_k):
        raise PermissionError(5, "Access is denied")

    ran: list[list[str]] = []

    def run(command, **_kw):
        ran.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="321", stderr="")

    monkeypatch.setattr(handoff.subprocess, "Popen", refuse)
    monkeypatch.setattr(handoff.subprocess, "run", run)
    assert handoff._start_outside_job(["powershell.exe", "-File", "x.ps1"], tmp_path) == 321
    assert "Win32_Process -MethodName Create" in ran[0][-1]


# -- the records the next QuillVille reads ---------------------------------------------


def _finish(download_dir: Path, asset: str, code: int) -> None:
    folder = handoff.records_dir(download_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{asset}.code").write_text(str(code), encoding="ascii")
    (download_dir / asset).write_bytes(b"setup")


def test_a_finished_installer_is_read_once_and_its_download_removed(tmp_path) -> None:
    record = _record()
    handoff.write_record(tmp_path, record)
    _finish(tmp_path, record.asset_name, 0)
    assert handoff.read_outcomes(tmp_path) == [Outcome(record, 0)]
    assert not (tmp_path / record.asset_name).exists()
    assert handoff.read_outcomes(tmp_path) == []


def test_an_install_still_waiting_its_turn_has_no_code(tmp_path) -> None:
    record = _record(key="radio", asset="Quill-Radio-Setup-Shared-3.3.0.exe")
    handoff.write_record(tmp_path, record)
    assert handoff.read_outcomes(tmp_path) == [Outcome(record, None)]


def test_an_installer_still_running_is_left_for_later(tmp_path) -> None:
    record = _record()
    handoff.write_record(tmp_path, record)
    script = handoff.records_dir(tmp_path) / f"{record.asset_name}.watch.ps1"
    script.write_text("# running", encoding="utf-8")
    assert handoff.read_outcomes(tmp_path) == []
    script.unlink()
    _finish(tmp_path, record.asset_name, 0)
    assert handoff.read_outcomes(tmp_path) == [Outcome(record, 0)]


def test_stale_and_damaged_records_are_dropped_without_a_word(tmp_path) -> None:
    handoff.write_record(tmp_path, _record(created=time.time() - 2 * 60 * 60))
    folder = handoff.records_dir(tmp_path)
    (folder / "cast.json").write_text("{not json", encoding="utf-8")
    (folder / "radio.json").write_text(json.dumps({"key": "radio"}), encoding="utf-8")
    assert handoff.read_outcomes(tmp_path) == []
    assert list(folder.glob("*.json")) == []


def test_a_cleared_record_is_never_reported(tmp_path) -> None:
    handoff.write_record(tmp_path, _record())
    handoff.clear_record(tmp_path, "weather")
    assert handoff.read_outcomes(tmp_path) == []


@pytest.mark.parametrize(
    ("code", "sentence"),
    [
        (0, "Quill Weather 3.2.0 is installed."),
        (
            5,
            "Quill Weather 3.2.0 could not be installed: its setup stopped at an error and "
            "put things back as they were.",
        ),
        (
            2,
            "Quill Weather 3.2.0 could not be installed: its setup stopped before installing "
            "anything.",
        ),
        (1, "Quill Weather 3.2.0 could not be installed: its setup could not start."),
    ],
)
def test_the_sentence_is_the_one_the_action_says(code: int, sentence: str) -> None:
    assert handoff.outcome_sentence(Outcome(_record(), code)) == sentence


def test_a_reopened_quillville_names_the_cause_and_the_log(tmp_path) -> None:
    record = _record(action="update")
    log = handoff.log_path_for(tmp_path / record.asset_name)
    log.parent.mkdir(parents=True)
    log.write_text(
        "2026-12-24 15:50:36.168   Installing the file.\r\n"
        "2026-12-24 15:50:40.168   The existing file appears to be in use (32). Retrying.\r\n",
        encoding="utf-8",
    )
    assert handoff.outcome_sentence(Outcome(record, 5), tmp_path) == (
        "Quill Weather 3.2.0 could not be updated: a file it needed to replace was in use. "
        f"Close Quill Weather and try again. The setup's log is {log}."
    )


def test_an_update_says_updated() -> None:
    record = _record(action="update")
    assert handoff.outcome_sentence(Outcome(record, 0)) == "Quill Weather 3.2.0 is updated."


# -- the actions use it ---------------------------------------------------------------


def test_the_real_action_environment_runs_installers_through_the_watcher(monkeypatch) -> None:
    from quill.core.quillville import actions

    ran: list[Path] = []
    monkeypatch.setattr(
        handoff, "run_installer_outside_job", lambda path, _run=None: ran.append(path) or 0
    )
    run = handoff.SetupRun(args=("/VERYSILENT",))
    assert actions.default_action_environment().run_installer(Path("Setup.exe"), run) == 0
    assert ran == [Path("Setup.exe")]


def test_an_app_quillville_opens_leaves_its_job_too(monkeypatch) -> None:
    from quill.core.quillville import actions

    flags: list[int] = []

    def popen(_argv, *, creationflags=0, **_kw):
        flags.append(creationflags)
        if creationflags & 0x01000000:
            raise PermissionError(5, "Access is denied")  # an older launcher's job

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(subprocess, "Popen", popen)
    actions._spawn(["QuillWeather.exe"], None)
    assert len(flags) == 2
    assert flags[0] & 0x01000000 and not flags[1] & 0x01000000


# -- for real, on Windows --------------------------------------------------------------


@pytest.mark.skipif(os.name != "nt", reason="the watcher is Windows PowerShell")
@pytest.mark.timeout(120)
def test_the_watcher_runs_a_setup_and_hands_back_its_exit_code(monkeypatch, tmp_path) -> None:
    folder = tmp_path / "Zoë O'Brien"  # what Windows PowerShell reads as ANSI without a BOM
    folder.mkdir()
    setup = folder / "Stand-In-Setup.cmd"
    setup.write_text("@exit /b 3\r\n", encoding="ascii")
    # This process is alive, so nothing is reopened; the argv would say what.
    monkeypatch.setattr(handoff, "relaunch_argv", lambda: ["cmd.exe", "/c", "exit"])
    polls: list[int] = []
    run = handoff.SetupRun(args=("/VERYSILENT",), on_poll=lambda: polls.append(1))
    assert handoff.run_installer_outside_job(setup, run, poll=0.1) == 3
    assert polls  # the caller read the setup's progress while it ran
    assert list(handoff.records_dir(folder).iterdir()) == []  # the code and the script are gone


# -- every installer QuillVille runs takes this path -----------------------------------


def _every_app() -> list[object]:
    from quill.core.quillville.builtin import builtin_catalogue

    return [app for app in builtin_catalogue().apps if app.key != "quillville"]


def _installer_env(tmp_path: Path):
    from quill.core.quillville.actions import ActionEnvironment
    from quill.platform.windows.authenticode import VALID, SignatureCheck

    return ActionEnvironment(
        download=lambda _url, dest, *_a: dest.write_bytes(b"MZ"),
        verify_signature=lambda _path: SignatureCheck(VALID, signer="Jeffrey Bishop"),
        publisher_for=lambda _key: "Jeffrey Bishop",
        download_dir=tmp_path / "downloads",
        show_setup_window=lambda: False,
    )


def _installer_release(app: object, version: str = "9.0.0"):
    from quill.core.quillville.fetch import AppRelease

    repo = getattr(app, "release_repo", "") or "Community-Access/quill"
    name = f"{app.asset_prefix}-Setup-{version}.exe"  # type: ignore[attr-defined]
    return AppRelease(
        app_key=app.key,  # type: ignore[attr-defined]
        version=version,
        tag=f"v{version}",
        published_at="",
        notes="",
        prerelease=False,
        kind="installer",
        asset_name=name,
        url=f"https://github.com/{repo}/releases/download/v{version}/{name}",
        digest="a" * 64,
    )


@pytest.mark.parametrize("app", _every_app(), ids=lambda app: app.key)
@pytest.mark.parametrize("action", ["install", "update", "repair", "update_all"])
def test_every_family_and_external_installer_runs_under_the_watcher(
    app: object, action: str, monkeypatch, tmp_path
) -> None:
    """Each family app on the shared runtime, and Perspective Meetings with its
    own Inno script, through every action that runs a setup: the downloaded
    file is handed to the watcher with the quiet switches and a log (2026-12-29),
    never to a plain child of QuillVille's job; a first install alone passes the
    owner's choices."""
    from quill.core.quillville import actions
    from quill.core.quillville.local import LocalEnvironment, LocalInstall

    ran: list[Path] = []
    runs: list[handoff.SetupRun] = []

    def watched(path: Path, run: handoff.SetupRun | None = None) -> int:
        ran.append(path)
        runs.append(run or handoff.SetupRun())
        return 0

    monkeypatch.setattr(handoff, "run_installer_outside_job", watched)

    def no_plain_child(*_a, **_k):
        raise AssertionError("an installer was started inside QuillVille's job")

    monkeypatch.setattr(subprocess, "Popen", no_plain_child)
    env = _installer_env(tmp_path)
    release = _installer_release(app)
    installed = LocalInstall(app.key, "installed", tmp_path, None, release.version)  # type: ignore[attr-defined]
    local_env = LocalEnvironment()
    if action == "install":
        result = actions.install_app(app, release, local_env=local_env, env=env)  # type: ignore[arg-type]
    elif action == "update":
        result = actions.update_app(app, release, installed, local_env=local_env, env=env)  # type: ignore[arg-type]
    elif action == "repair":
        result = actions.repair_app(app, [release], installed, local_env=local_env, env=env)  # type: ignore[arg-type]
    else:
        item = actions.UpdateItem(app, release, installed)  # type: ignore[arg-type]
        summary = actions.update_all([item, item], local_env=local_env, env=env)
        assert summary.summary == "Updated 2 apps."
        assert ran == [env.download_dir / release.asset_name] * 2
        return
    assert result.ok, result.message
    assert ran == [env.download_dir / release.asset_name]
    args = runs[0].args
    assert args[:3] == ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
    assert any(arg.startswith('/LOG="') for arg in args)
    assert ("/DESKTOPICON=yes" in args) == (action == "install")
    assert not runs[0].bring_to_front


def test_the_full_setup_window_preference_runs_the_wizard_in_front(monkeypatch, tmp_path) -> None:
    from dataclasses import replace

    from quill.core.quillville import actions
    from quill.core.quillville.builtin import builtin_catalogue
    from quill.core.quillville.local import LocalEnvironment

    runs: list[handoff.SetupRun] = []
    monkeypatch.setattr(
        handoff, "run_installer_outside_job", lambda _p, run=None: runs.append(run) or 0
    )
    app = next(a for a in builtin_catalogue().apps if a.key == "weather")
    env = replace(_installer_env(tmp_path), show_setup_window=lambda: True)
    release = _installer_release(app)
    result = actions.install_app(app, release, local_env=LocalEnvironment(), env=env)
    assert result.ok, result.message
    assert runs[0].bring_to_front
    assert "/VERYSILENT" not in runs[0].args and "/DESKTOPICON=yes" not in runs[0].args


def test_perspective_meetings_is_in_that_list() -> None:
    assert "perspectivemeetings" in {app.key for app in _every_app()}  # type: ignore[attr-defined]


def test_quillville_updates_itself_through_the_helper_that_leaves_its_job() -> None:
    """QuillVille's own update is not one of these: Help > Check for Updates
    runs the shared update helper, which waits for QuillVille to exit, runs
    the setup quietly and opens QuillVille again -- and is itself started
    outside the launcher's job (quill.core.self_update, 2026-09-30)."""
    import inspect

    from quill.core import self_update

    source = inspect.getsource(self_update.write_and_launch_helper)
    assert "_CREATE_BREAKAWAY_FROM_JOB" in source and "_launch_outside_job" in source


# -- the watcher does not inherit the runtime's DLL folder ------------------------------


def _dll_directory() -> str:
    import ctypes

    buffer = ctypes.create_unicode_buffer(32768)
    ctypes.windll.kernel32.GetDllDirectoryW(len(buffer), buffer)  # type: ignore[attr-defined]
    return buffer.value


@pytest.mark.skipif(os.name != "nt", reason="SetDllDirectoryW is Windows")
def test_the_watcher_is_started_without_the_runtimes_dll_folder(monkeypatch, tmp_path) -> None:
    """The runtime's bootloader sets the DLL directory to its _internal folder,
    and a child inherits it: the watcher's PowerShell then loaded the runtime's
    VCRUNTIME140.dll and Restart Manager closed it with QuillVille (seen
    installing Quill Weather 3.2.0 from build 2's first cut)."""
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    before = _dll_directory()
    kernel32.SetDllDirectoryW(str(tmp_path))
    seen: list[str] = []

    class FakePopen:
        pid = 7

        def __init__(self, *_a, **_k) -> None:
            seen.append(_dll_directory())

    monkeypatch.setattr(handoff.subprocess, "Popen", FakePopen)
    try:
        handoff._start_outside_job(["powershell.exe"], tmp_path)
        assert seen == [""]
        assert _dll_directory() == str(tmp_path)  # and put back for the app
    finally:
        kernel32.SetDllDirectoryW(before or None)


@pytest.mark.skipif(os.name != "nt", reason="SetDllDirectoryW is Windows")
def test_the_update_helper_is_started_without_it_too(monkeypatch, tmp_path) -> None:
    import ctypes

    from quill.core import self_update

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    before = _dll_directory()
    kernel32.SetDllDirectoryW(str(tmp_path))
    seen: list[str] = []
    monkeypatch.setattr(
        self_update.subprocess, "Popen", lambda *_a, **_k: seen.append(_dll_directory())
    )
    try:
        self_update.write_and_launch_helper("@echo off\r\n", tmp_path / "helper")
        assert seen == [""]
        assert _dll_directory() == str(tmp_path)
    finally:
        kernel32.SetDllDirectoryW(before or None)
