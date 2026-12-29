"""How QuillVille runs one setup: quietly, or as the full wizard, telling the window as it goes.

Split from :mod:`quill.core.quillville.actions` (GATE-11). The setup runs under
the watcher of :mod:`.install_handoff`, with the switches of
:func:`quill.core.updater.setup_progress.quiet_arguments` -- quiet by default
for everyone (owner, 2026-12-29), the full wizard brought to the front only
when Options, Show Each Installer's Full Setup Window, is on -- and while it
waits, the setup's progress file and log are read
(:class:`~quill.core.updater.setup_progress.SetupWatch`) and every change is
handed to the caller. The ending is one sentence
(:func:`~quill.core.updater.setup_progress.exit_sentence`) naming the cause
and, on a failure, where the log is. wx-free and strict-typed.
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.quillville.install_handoff import SetupRun
from quill.core.updater.setup_progress import SetupState

__all__ = ["run_installer", "run_setup", "wants_wizard"]


def run_installer(path: Path, run: SetupRun) -> int | None:
    """Run an installer outside QuillVille's job and wait (:mod:`.install_handoff`)."""
    from quill.core.quillville.install_handoff import run_installer_outside_job

    return run_installer_outside_job(path, run)


def wants_wizard() -> bool:
    from quill.core.install_preferences import show_setup_window

    return show_setup_window()


def run_setup(
    env: Any,
    app: Any,
    release: Any,
    setup: Path,
    action: str,
    verb: str,
    on_setup: Callable[[SetupState], None] | None,
) -> tuple[int | None, str]:
    """Run *setup* quietly (or as the full wizard), reporting its stages; its code and sentence."""
    from quill.core.quillville.install_handoff import log_path_for, progress_path_for
    from quill.core.updater.setup_progress import SetupWatch, exit_sentence, quiet_arguments

    wizard = False
    with contextlib.suppress(Exception):
        wizard = bool(env.show_setup_window())
    log = log_path_for(setup)
    progress = progress_path_for(setup)
    for stale in (log, progress, Path(f"{progress}.cancel")):
        _quietly(stale)
    with contextlib.suppress(OSError):
        log.parent.mkdir(parents=True, exist_ok=True)
        progress.parent.mkdir(parents=True, exist_ok=True)
    watch = SetupWatch(log, progress)
    last: list[SetupState] = []

    def poll() -> None:
        state = watch.poll()
        if on_setup is not None and (not last or last[-1] != state):
            last[:] = [state]
            on_setup(state)

    args = quiet_arguments(
        log=log, progress=progress, first_install=action == "install", show_wizard=wizard
    )
    code = env.run_installer(setup, SetupRun(args=tuple(args), bring_to_front=wizard, on_poll=poll))
    sentence = exit_sentence(
        app.name,
        release.version,
        code,
        verb=verb,
        log_lines=watch.log_lines() if code else (),
        log_path=log if code and log.is_file() else None,
        quiet=not wizard,
    )
    _quietly(progress)
    return code, sentence


def _quietly(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink(missing_ok=True)
