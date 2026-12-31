"""The update helper's portable swap and health check, as batch lines (plan 6.6).

:func:`quill.core.self_update.build_apply_update_script` writes the helper; these
are the pieces release channels added to it, kept here so the helper's own
module stays small and each piece is tested -- as text, and by running the
batch for real against temp folders and stand-in processes
(``tests/unit/core/test_update_helper_runs.py``):

* :func:`swap_lines` -- a portable copy is updated by **swapping folders**, not
  by copying over itself: the new copy goes to ``<folder>.new``, the running
  copy is renamed ``<folder>.previous``, ``.new`` takes its place, and ``data``
  moves across. If any rename fails (a file still open), every step already
  taken is undone and the old in-place copy (``robocopy /MIR``) runs instead,
  exactly as before.
* :func:`health_lines` -- after relaunching, wait up to two minutes for the new
  version to say it started (:func:`quill.core.updater.apply.started_marker`).
  If it never does, stop whatever is still running from the app's folder and
  undo: swap the portable folders back, or run the kept installer of the
  previous version, write ``apply-result.json`` saying so, and start the
  previous version. An undo that cannot be completed puts everything back as
  it was and says so in the log; it never claims to have gone back.
* :func:`installer_lines` -- run an installer quietly and keep its exit code,
  so a failed install is reported as one instead of being "health-checked".

**Found by running it (2026-10-15).** Every portable zip ships a ``data``
folder (it is what marks the copy as portable), so moving the user's ``data``
"into" the new copy put it at ``data\\data``, where the app never looks: the
first portable update would have looked like it lost everything. The new
copy's own, empty ``data`` folder is now removed first, and the move is
checked. The installer was also started elevated (``-Verb RunAs``); every
QuillVille installer is per-user (``PrivilegesRequired=lowest``), so that
asked for an administrator for nothing, and for a standard user it installed
into the administrator's profile instead. Inno Setup elevates by itself when
the copy being updated was installed for all users.

Pure and wx-free: nothing here runs anything.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.updater.update_window_start import UpdateFiles

__all__ = [
    "cancel_check_lines",
    "cancelled_lines",
    "health_lines",
    "status_line",
    "install_failed_lines",
    "installer_lines",
    "setup_block",
    "ps_single_quoted",
    "result_json",
    "still_open_lines",
    "stop_lines",
    "swap_lines",
]

#: The batch variable :func:`installer_lines` leaves the installer's exit code in.
INSTALL_RC = "INSTALLRC"


def ps_single_quoted(value: object) -> str:
    """*value* as a PowerShell single-quoted string literal.

    Inside single quotes PowerShell treats every character literally except
    the single quote itself, which is written twice. Without that, an installer
    kept under a profile folder named ``O'Brien`` ended the string early and
    the undo never ran.
    """
    return "'" + str(value).replace("'", "''") + "'"


def installer_lines(setup: Path, args: Sequence[str], *, label: str) -> list[str]:
    """Run *setup* with *args* (PowerShell literals), wait, keep its exit code.

    Not elevated: every QuillVille installer is per-user, and Inno Setup asks
    for elevation itself when the copy it updates was installed for all users.
    The exit code lands in ``%INSTALLRC%`` (0 means installed).
    """
    return [
        f'echo [apply] running {label} "{setup}" >>"%LOG%" 2>&1',
        f"set {INSTALL_RC}=1",
        # Reading .Handle before the wait is what makes Windows PowerShell keep
        # the exit code; without it ExitCode can come back empty.
        "powershell -NoProfile -NonInteractive -Command "
        f'"$p = Start-Process -FilePath {ps_single_quoted(setup)} '
        f"-ArgumentList {','.join(args)} -PassThru -ErrorAction Stop; $null = $p.Handle; "
        # A failed launch or missing exit code must not become PowerShell's
        # default success, which would report an update that never ran.
        '$p.WaitForExit(); if ($null -eq $p.ExitCode) { exit 1 }; exit $p.ExitCode" >>"%LOG%" 2>&1',
        f"set {INSTALL_RC}=%ERRORLEVEL%",
        f'echo [apply] {label} exit code %{INSTALL_RC}% >>"%LOG%" 2>&1',
    ]


def setup_block(
    setup_exe: Path, *, channel: str, setup_log: Path | None, window: UpdateFiles | None
) -> list[str]:
    """Run the update's setup and keep its code; on a failure, go to ``:installfailed``.

    Quiet unless the person asked for each setup's full window
    (:mod:`quill.core.install_preferences`). ``channel`` becomes
    ``/CHANNEL=<channel>``; ``setup_log`` ``/LOG="<path>"``; the window's
    progress file ``/PROGRESSFILE="<path>"`` (``installer/progress-report.isi``).
    """
    quiet = window is None or window.quiet
    args = ["'/VERYSILENT'", "'/SUPPRESSMSGBOXES'", "'/NORESTART'"][0 if quiet else 2 :]
    if channel:
        args.append(f"'/CHANNEL={channel}'")
    # /LOG="<path>" with real quotes round the path, built by PowerShell from
    # [char]34: a doubled "" inside the batch line's own quotes lost the closing
    # quote on its way through powershell.exe (found running it, 2026-10-15),
    # which only worked while /LOG was the last argument.
    progress = window.progress if window is not None else None
    for switch, path in (("LOG", setup_log), ("PROGRESSFILE", progress)):
        if path is not None:
            args.append(f"('/{switch}='+[char]34+{ps_single_quoted(path)}+[char]34)")
    status = window.status if window is not None else None
    return [
        *installer_lines(setup_exe, args, label="the installer"),
        *status_line(status, f"installed %{INSTALL_RC}%"),
        # A failed install is not health-checked: the old version is still
        # there, and waiting two minutes for the new one to start would end in
        # "undoing" an update that never happened (:installfailed).
        f'if not "%{INSTALL_RC}%"=="0" goto :installfailed',
    ]


def status_line(status_file: Path | None, word: str) -> list[str]:
    """Append *word* to the update window's status file (:mod:`.update_watch`).

    The redirection comes first: ``echo installed 0>>file`` would read ``0>>``
    as a redirection of handle 0 and lose the code.
    """
    if status_file is None:
        return []
    return [f'>>"{status_file}" echo {word}']


def cancel_check_lines(cancel_file: Path | None) -> list[str]:
    """Before anything is changed: the window's Cancel asked to stop, so stop here."""
    if cancel_file is None:
        return []
    return [f'if exist "{cancel_file}" goto :cancelled']


def cancelled_lines(
    *,
    cancel_file: Path | None,
    status_file: Path | None,
    result_file: Path | None,
    from_version: str,
    to_version: str,
    relaunch: str,
) -> list[str]:
    """The ``:cancelled`` branch: nothing was changed; say so and start the app again."""
    if cancel_file is None:
        return []
    lines = [
        f"goto {APPLY_END}",
        ":cancelled",
        f"echo [apply] cancelled before anything was changed; {to_version or 'the update'} "
        'was not installed >>"%LOG%" 2>&1',
        f'del "{cancel_file}" >NUL 2>&1',
    ]
    if result_file is not None:
        lines.append(
            result_json(
                result_file, version=from_version, failed_version=to_version, kind="cancelled"
            )
        )
    lines += status_line(status_file, "cancelled")
    if relaunch:
        lines.append(relaunch)
    return lines


def staging_cleanup_lines(source_dir: Path) -> list[str]:
    """Delete the staging folder so a re-run starts clean (#2326).

    ``source_dir`` is ``updates/staging`` itself when the zip has the exe at its
    root, or ``updates/staging/<top>`` when it is wrapped. Deleting
    ``source_dir.parent`` unconditionally removed the whole updates folder in the
    first case (apply-result.json, the started marker, the rollback installers).
    Anything else is left alone rather than guessed at.
    """
    if source_dir.name == "staging":
        staging = source_dir
    elif source_dir.parent.name == "staging":
        staging = source_dir.parent
    else:
        return []
    return [f'rmdir /S /Q "{staging}" >>"%LOG%" 2>&1']


def stop_lines(install_dir: Path) -> list[str]:
    """Stop every process still running from *install_dir* (the update that hung).

    Only programs whose own file is inside the app's folder: the app's
    launcher (whose job takes the shared runtime's process with it) or a
    portable copy's own interpreter. Nothing else on the computer is touched.
    """
    prefix = ps_single_quoted(f"{install_dir}\\")
    return [
        f'echo [apply] stopping anything still running from "{install_dir}" >>"%LOG%" 2>&1',
        "powershell -NoProfile -NonInteractive -Command "
        f'"Get-Process | Where-Object {{ $_.Path -and '
        f"$_.Path.StartsWith({prefix}, [System.StringComparison]::OrdinalIgnoreCase) }} "
        f'| Stop-Process -Force -ErrorAction SilentlyContinue" >>"%LOG%" 2>&1',
        # Give Windows a moment to let go of the files.
        "ping -n 3 127.0.0.1 >NUL",
    ]


def result_json(path: Path, *, version: str, failed_version: str, kind: str) -> str:
    """The ``echo`` that writes ``apply-result.json`` (*kind*: ``rolled_back``
    or ``install_failed``), read by :func:`quill.core.updater.apply.confirm_started`."""
    return (
        f'echo {{"version": "{version}", "{kind}": true, '
        f'"failed_version": "{failed_version}"}}> "{path}"'
    )


#: Where the helper goes once it has finished (or decided not to start).
APPLY_END = ":applyend"


def still_open_lines(
    wait_limit_seconds: int,
    *,
    result_file: Path | None,
    from_version: str,
    to_version: str,
    status_file: Path | None = None,
) -> list[str]:
    """Keep waiting up to *wait_limit_seconds*; then give up and change nothing (#3964).

    Until 2026-12 the helper waited 60 seconds and then went ahead anyway, so an
    app hidden in the tray, or held open by a question, had its files replaced
    (or Setup run) underneath it. Now an app still open at the limit means no
    update: the log says so, ``apply-result.json`` records ``still_open`` for
    the app to say on its next start, and nothing is started again -- the app
    is still running.
    """
    lines = [
        f"if %WAITED% LSS {wait_limit_seconds} goto :waitloop",
        f"echo [apply] the app was still open after {wait_limit_seconds}s; the update to "
        f"{to_version or 'the new version'} was not installed and nothing was changed "
        '>>"%LOG%" 2>&1',
    ]
    if result_file is not None:
        lines.append(
            result_json(
                result_file, version=from_version, failed_version=to_version, kind="still_open"
            )
        )
    return [*lines, *status_line(status_file, "still_open"), f"goto {APPLY_END}"]


def install_failed_lines(
    *,
    result_file: Path | None,
    from_version: str,
    to_version: str,
    relaunch: str,
    status_file: Path | None = None,
    cancel_file: Path | None = None,
) -> list[str]:
    """The ``:installfailed`` branch: the installer did not finish, so the old
    version is still installed. Say so in the log and to the app, start it again
    (when *relaunch* is a ``start`` line), and skip the health check. A setup
    that stopped because the update window's Cancel asked it to is a cancel."""
    lines = [
        "goto :installdone",
        ":installfailed",
        *cancel_check_lines(cancel_file),
        f"echo [apply] the update to {to_version or 'the new version'} was not installed; "
        'the version you had is unchanged >>"%LOG%" 2>&1',
    ]
    if result_file is not None:
        lines.append(
            result_json(
                result_file, version=from_version, failed_version=to_version, kind="install_failed"
            )
        )
    lines += status_line(status_file, "install_failed")
    if relaunch:
        lines.append(relaunch)
    return [*lines, ":installdone"]


def swap_lines(
    *, source_dir: Path, install_dir: Path, data_dirname: str, mir_fallback: str
) -> list[str]:
    """Replace *install_dir* with *source_dir*, keeping ``.previous`` for an undo.

    The labels chain downwards, so a failure at any step falls through every
    undo below it: ``:swapdataback`` puts the new copy back in ``.new``,
    ``:swapback`` puts the old copy back, ``:swapundo`` puts the new copy back
    in staging, and ``:swapfailed`` copies in place instead.
    """
    new = f"{install_dir}.new"
    old = f"{install_dir}.previous"
    data_old = f"{old}\\{data_dirname}"
    data_new = f"{install_dir}\\{data_dirname}"
    return [
        f'echo [apply] swapping "{install_dir}" for the new copy >>"%LOG%" 2>&1',
        # The update may have been queued hours before the actual shutdown.
        f'if exist "{data_old}" goto :installfailed',
        f'if exist "{new}\\{data_dirname}" goto :installfailed',
        f'if exist "{install_dir}.failed\\{data_dirname}" goto :installfailed',
        f'if exist "{new}" rmdir /S /Q "{new}" >>"%LOG%" 2>&1',
        f'if exist "{old}" rmdir /S /Q "{old}" >>"%LOG%" 2>&1',
        f'if exist "{new}" goto :installfailed',
        f'if exist "{old}" goto :installfailed',
        f'move "{source_dir}" "{new}" >>"%LOG%" 2>&1',
        "if errorlevel 1 goto :swapfailed",
        f'move "{install_dir}" "{old}" >>"%LOG%" 2>&1',
        "if errorlevel 1 goto :swapundo",
        f'move "{new}" "{install_dir}" >>"%LOG%" 2>&1',
        "if errorlevel 1 goto :swapback",
        # The user's data: replace the new copy's own (empty) data folder with
        # it. A copy with no data folder keeps the new one's, which is what
        # marks it portable.
        f'if not exist "{data_old}\\" goto :swapdone',
        f'if exist "{data_new}\\" rmdir /S /Q "{data_new}" >>"%LOG%" 2>&1',
        f'move "{data_old}" "{data_new}" >>"%LOG%" 2>&1',
        f'if exist "{data_old}\\" goto :swapdataback',
        ":swapdone",
        'echo [apply] swapped; the old copy is kept as .previous >>"%LOG%" 2>&1',
        "goto :swapped",
        ":swapdataback",
        'echo [apply] could not move your data across; putting the old copy back >>"%LOG%" 2>&1',
        f'move "{install_dir}" "{new}" >>"%LOG%" 2>&1',
        ":swapback",
        f'move "{old}" "{install_dir}" >>"%LOG%" 2>&1',
        ":swapundo",
        f'move "{new}" "{source_dir}" >>"%LOG%" 2>&1',
        ":swapfailed",
        'echo [apply] could not swap folders; copying in place instead >>"%LOG%" 2>&1',
        mir_fallback,
        ":swapped",
    ]


def health_lines(
    *,
    marker: Path,
    result_file: Path,
    from_version: str,
    to_version: str,
    relaunch: str,
    portable: bool,
    install_dir: Path,
    data_dirname: str = "data",
    rollback_setup: Path | None = None,
    setup_args: Sequence[str] = (),
    wait_seconds: int = 120,
    status_file: Path | None = None,
) -> list[str]:
    """Wait for *marker*; undo the update when it never appears.

    *relaunch* is the helper's ``start`` line for the app. An installed copy
    with no kept installer cannot be undone: it records the failure and stops.
    """
    old = f"{install_dir}.previous"
    failed = f"{install_dir}.failed"
    lines = [
        f'echo [apply] waiting up to {wait_seconds}s for {to_version} to start >>"%LOG%" 2>&1',
        "set /a HEALTH=0",
        ":healthloop",
        f'if exist "{marker}" goto :healthy',
        "ping -n 2 127.0.0.1 >NUL",
        "set /a HEALTH+=1",
        f"if %HEALTH% LSS {wait_seconds} goto :healthloop",
        f'echo [apply] {to_version} did not start in time >>"%LOG%" 2>&1',
    ]
    result = result_json(
        result_file, version=from_version, failed_version=to_version, kind="rolled_back"
    )
    if portable:
        data_failed = f"{failed}\\{data_dirname}"
        data_back = f"{install_dir}\\{data_dirname}"
        lines += [
            f'if not exist "{old}\\" goto :cannotundo',
            f'if exist "{data_failed}" goto :cannotundo',
            f'if exist "{old}\\{data_dirname}" goto :cannotundo',
            *stop_lines(install_dir),
            f'if exist "{failed}" rmdir /S /Q "{failed}" >>"%LOG%" 2>&1',
            f'if exist "{failed}" goto :cannotundo',
            f'move "{install_dir}" "{failed}" >>"%LOG%" 2>&1',
            "if errorlevel 1 goto :cannotundo",
            f'move "{old}" "{install_dir}" >>"%LOG%" 2>&1',
            "if errorlevel 1 goto :undoback",
            f'if not exist "{data_failed}\\" goto :undodone',
            f'if exist "{data_back}\\" rmdir /S /Q "{data_back}" >>"%LOG%" 2>&1',
            f'move "{data_failed}" "{data_back}" >>"%LOG%" 2>&1',
            f'if exist "{data_failed}\\" goto :undodataback',
            ":undodone",
            f'rmdir /S /Q "{failed}" >>"%LOG%" 2>&1',
            f'echo [apply] went back to {from_version} >>"%LOG%" 2>&1',
            result,
            *status_line(status_file, "rolled_back"),
            relaunch,
            "goto :healthdone",
            ":undodataback",
            "echo [apply] could not move your data back; leaving the update in place "
            '>>"%LOG%" 2>&1',
            f'move "{install_dir}" "{old}" >>"%LOG%" 2>&1',
            ":undoback",
            f'move "{failed}" "{install_dir}" >>"%LOG%" 2>&1',
            "goto :cannotundo",
        ]
    elif rollback_setup is not None:
        args = ["'/VERYSILENT'", "'/SUPPRESSMSGBOXES'", "'/NORESTART'", *setup_args]
        lines += [
            f'if not exist "{rollback_setup}" goto :cannotundo',
            *stop_lines(install_dir),
            *installer_lines(rollback_setup, args, label=f"the installer of {from_version}"),
            f'if not "%{INSTALL_RC}%"=="0" goto :cannotundo',
            f'echo [apply] reinstalled {from_version} >>"%LOG%" 2>&1',
            result,
            *status_line(status_file, "rolled_back"),
            relaunch,
            "goto :healthdone",
        ]
    lines += [
        ":cannotundo",
        'echo [apply] could not go back; leaving it as it is >>"%LOG%" 2>&1',
        *status_line(status_file, "cannot_undo"),
        "goto :healthdone",
        ":healthy",
        f'echo [apply] {to_version} started >>"%LOG%" 2>&1',
        *status_line(status_file, "healthy"),
        ":healthdone",
    ]
    return lines
