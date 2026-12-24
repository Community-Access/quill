"""Run an app's installer so it finishes even when it has to close QuillVille.

**The launch-day bug (2026-12-24).** Installing Quill Weather 3.2.0 from
QuillVille 1.0.0 closed QuillVille and left Weather uninstalled, with no
uninstall entry. Three facts met:

1. Every app installer carries the shared runtime and lays it down when its
   build is newer than the one installed (``installer/shared-runtime.iss``,
   ``RuntimeNeedsInstall``). Weather 3.2.0's runtime was built three hours
   after QuillVille's, so its setup set out to replace all of it --
   ``python314.dll``, ``QuillVilleRuntime.exe`` and 85 more programs and
   libraries (89 files with Weather's own two, the count in the Inno log).
2. QuillVille *runs* in that runtime, so Restart Manager found it holding
   those files and, under ``CloseApplications=force``, closed it. That is
   unavoidable: a runtime cannot be replaced under the process running it,
   and ``/NOCLOSEAPPLICATIONS`` would only turn the close into a failed
   install with the old runtime left in place.
3. QuillVille started the setup as an ordinary child, and every family
   launcher runs its app in a Job Object with ``KILL_ON_JOB_CLOSE``. When
   QuillVille closed, its launcher closed the job, and Windows killed the
   setup mid-install -- the Inno log simply stops.

So the setup now runs **outside QuillVille's job**, under a small hidden
PowerShell watcher that also leaves the job: it runs the setup, writes its
exit code beside it, and -- only if QuillVille is no longer running by then --
starts QuillVille again. QuillVille stays open in every install that does not
replace its runtime (Restart Manager has nothing of QuillVille's to match), and
when one must, the install completes and QuillVille comes back and says what
happened (:mod:`quill.apps.quillville_handoff`, from the records kept here).

Installers also run **one at a time**: the welcome's Finish starts one install
per checked app, and two setups laying down the same runtime at once is how a
runtime gets half of each.

wx-free and strict-typed. Nothing here runs at import.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from quill.core.updater.apply_script import ps_single_quoted

__all__ = [
    "InstallRecord",
    "Outcome",
    "clear_record",
    "outcome_sentence",
    "read_outcomes",
    "records_dir",
    "relaunch_argv",
    "run_installer_outside_job",
    "watcher_script",
    "write_record",
]

#: CREATE_BREAKAWAY_FROM_JOB (``subprocess`` does not export it).
_BREAKAWAY = 0x01000000
#: A record older than this is not acted on at the next start: an install
#: QuillVille was closed in the middle of yesterday is not resumed today.
_FRESH_SECONDS = 60 * 60
_INSTALL_LOCK = threading.Lock()


def records_dir(download_dir: Path) -> Path:
    """Where the records of installs in flight are kept."""
    return download_dir / "installs"


def _code_file(setup: Path) -> Path:
    return records_dir(setup.parent) / f"{setup.name}.code"


# -- the watcher -------------------------------------------------------------------


def watcher_script(
    setup: Path, code_file: Path, *, pid: int, program: str, relaunch: Sequence[str]
) -> str:
    """The PowerShell that runs *setup*, keeps its exit code, and brings QuillVille back.

    *pid* and *program* identify this QuillVille (a process id alone can be
    reused); *relaunch* is the command that starts it again.
    """
    args = ",".join(ps_single_quoted(arg) for arg in relaunch[1:])
    arg_list = f" -ArgumentList {args}" if args else ""
    tmp = code_file.with_name(code_file.name + ".tmp")
    return "\r\n".join([
        "$code = -1",
        "try {",
        # Start-Process goes through the shell, so a setup that must
        # elevate asks UAC instead of failing with error 740.
        f"  $p = Start-Process -FilePath {ps_single_quoted(setup)} -PassThru -ErrorAction Stop",
        # Reading .Handle first is what makes Windows PowerShell keep ExitCode.
        "  $null = $p.Handle",
        "  $p.WaitForExit()",
        "  if ($null -ne $p.ExitCode) { $code = [int]$p.ExitCode }",
        "} catch { $code = -1 }",
        f"Set-Content -LiteralPath {ps_single_quoted(tmp)} -Value $code -Encoding ascii",
        f"Move-Item -LiteralPath {ps_single_quoted(tmp)} "
        f"-Destination {ps_single_quoted(code_file)} -Force",
        # Gone means finished: the next QuillVille reads the code, not a run in flight.
        "Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue",
        f"$q = Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue",
        f"if (-not $q -or ($q.Path -and $q.Path -ne {ps_single_quoted(program)})) {{",
        f"  Start-Process -FilePath {ps_single_quoted(relaunch[0])}{arg_list}",
        "}",
        "exit 0",
        "",
    ])


def relaunch_argv() -> list[str]:
    """How to start this QuillVille again: its own launcher, else ``python -m``."""
    from quill.core.self_update import launcher_exe

    launcher = launcher_exe()
    if launcher is not None:
        return [str(launcher)]
    return [sys.executable, "-m", "quill.apps.quillville"]


def _start_outside_job(command: list[str], cwd: Path) -> int:
    """Start *command* hidden and outside this app's job; its process id."""
    from quill.core.dll_directory import no_inherited_dll_directory

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        # Without the runtime's DLL folder, or the watcher loads the runtime's
        # VCRUNTIME140.dll and Restart Manager closes it with QuillVille.
        with no_inherited_dll_directory():
            return subprocess.Popen(  # noqa: S603 - our own generated script
                command, creationflags=flags | _BREAKAWAY, close_fds=True, cwd=str(cwd)
            ).pid
    except OSError:
        pass
    # A launcher built before BREAKAWAY_OK: WMI starts it, outside every job.
    line = subprocess.list2cmdline(command).replace("'", "''")
    folder = str(cwd).replace("'", "''")
    script = (
        "$s = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly "
        "-Property @{ShowWindow=[uint16]0}; "
        "$r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create "
        f"-Arguments @{{CommandLine='{line}'; CurrentDirectory='{folder}'; "
        "ProcessStartupInformation=$s}; "
        "if ($r.ReturnValue -eq 0) { [Console]::Out.Write($r.ProcessId) }; exit [int]$r.ReturnValue"
    )
    result = subprocess.run(  # noqa: S603 - fixed PowerShell, our own argv
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True,
        text=True,
        timeout=60,
        creationflags=flags,
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip().isdigit():
        raise OSError(f"Windows would not start the installer (WMI {result.returncode}).")
    return int(result.stdout.strip())


def _alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return False
    try:
        return bool(kernel32.WaitForSingleObject(handle, 0) == 0x102)  # WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def run_installer_outside_job(setup: Path, *, poll: float = 0.5) -> int | None:
    """Run *setup* under the watcher and wait for its exit code. One at a time.

    Raises :class:`OSError` when the setup could not be started at all.
    """
    with _INSTALL_LOCK:
        code_file = _code_file(setup)
        code_file.parent.mkdir(parents=True, exist_ok=True)
        code_file.unlink(missing_ok=True)
        script = _watch_script(setup)
        script.write_text(
            watcher_script(
                setup,
                code_file,
                pid=os.getpid(),
                program=str(Path(sys.executable).resolve()),
                relaunch=relaunch_argv(),
            ),
            # With a BOM, or Windows PowerShell reads it as ANSI and a profile
            # folder named with an accent becomes a path that does not exist.
            encoding="utf-8-sig",
        )
        command = [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-WindowStyle",
            "Hidden",
            "-File",
            str(script),
        ]
        watcher = _start_outside_job(command, setup.parent)
        while _alive(watcher) and not code_file.exists():
            time.sleep(poll)
        try:
            text = code_file.read_text(encoding="ascii").strip()
        except OSError as exc:
            raise OSError("the installer's helper stopped without saying how it went") from exc
        finally:
            code_file.unlink(missing_ok=True)
            script.unlink(missing_ok=True)
        code = int(text) if text.lstrip("-").isdigit() else -1
        if code == -1:
            raise OSError("Windows would not start the installer.")
        return code


# -- what the next QuillVille reads --------------------------------------------------


@dataclass(frozen=True, slots=True)
class InstallRecord:
    """One install, update or repair QuillVille started and has not yet reported."""

    key: str
    name: str
    version: str
    #: ``install``, ``update`` or ``repair``.
    action: str
    #: The installer's file name in the download folder; "" for a portable zip.
    asset_name: str
    created: float


@dataclass(frozen=True, slots=True)
class Outcome:
    """What became of a record a previous QuillVille left behind."""

    record: InstallRecord
    #: The installer's exit code, or None when it never ran (QuillVille closed first).
    code: int | None


def _record_file(download_dir: Path, key: str) -> Path:
    return records_dir(download_dir) / f"{key}.json"


def write_record(download_dir: Path, record: InstallRecord) -> None:
    """Note that *record*'s action has started. Never raises."""
    try:
        target = _record_file(download_dir, record.key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(asdict(record)), encoding="utf-8")
    except OSError:
        pass


def clear_record(download_dir: Path, key: str) -> None:
    """This QuillVille reported *key*'s action itself. Never raises."""
    try:
        _record_file(download_dir, key).unlink(missing_ok=True)
    except OSError:
        pass


def _watch_script(setup: Path) -> Path:
    return records_dir(setup.parent) / f"{setup.name}.watch.ps1"


def read_outcomes(download_dir: Path, *, now: float | None = None) -> list[Outcome]:
    """Every record a previous QuillVille left, each removed as it is read.

    A finished installer's record carries its exit code; a record whose
    installer never ran (it was waiting its turn when QuillVille closed) has
    none. A record whose installer is still running is left for later --
    QuillVille may have been reopened by hand while it runs. Stale or damaged
    records are dropped without a word. Never raises.
    """
    folder = records_dir(download_dir)
    moment = time.time() if now is None else now
    outcomes: list[Outcome] = []
    try:
        files = sorted(folder.glob("*.json"))
    except OSError:
        return []
    for path in files:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            record = InstallRecord(**{k: data[k] for k in InstallRecord.__dataclass_fields__})
        except (OSError, ValueError, TypeError, KeyError):
            path.unlink(missing_ok=True)
            continue
        fresh = moment - float(record.created) <= _FRESH_SECONDS
        code: int | None = None
        if record.asset_name:
            setup = download_dir / Path(record.asset_name).name
            if fresh and _watch_script(setup).exists():
                continue  # its installer is still running
            code_file = _code_file(setup)
            try:
                text = code_file.read_text(encoding="ascii").strip()
                code = int(text) if text.lstrip("-").isdigit() else None
            except OSError:
                code = None
            for leftover in (code_file, _watch_script(setup), setup):
                try:
                    leftover.unlink(missing_ok=True)
                except OSError:
                    pass
        path.unlink(missing_ok=True)
        if fresh:
            outcomes.append(Outcome(record, code))
    return outcomes


def outcome_sentence(outcome: Outcome) -> str:
    """The sentence for a finished installer, as :func:`actions.install_app` says it."""
    record = outcome.record
    verb = {"install": "installed", "update": "updated", "repair": "repaired"}.get(
        record.action, record.action
    )
    if outcome.code == 0:
        return f"{record.name} {record.version} is {verb}."
    if outcome.code in (2, 5):
        return f"The {record.name} installer was cancelled."
    return f"The {record.name} installer stopped before it finished (code {outcome.code})."
