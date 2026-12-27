"""Thread-stack dump, fault handler, and environment summary helpers.

Implements: ROADMAP STAB-3 (the ``dump_all_thread_stacks`` /
``setup_fault_handler`` primitives the crash-bundle builder and the
heartbeat watchdog call when the main thread appears stuck) and the
``collect_environment_info`` snapshot the About dialog and the
diagnostic bundle share.
"""

from __future__ import annotations

import faulthandler
import platform
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import TextIO

from quill.core.paths import app_data_dir, ensure_app_directories

_OPEN_HANDLES: list[TextIO] = []

# How many fault-handler logs and thread dumps survive a launch (review #2497):
# one fault log is opened per launch and one dump written per stall, and nothing
# ever removed them. An empty fault log (a session that did not crash) is dropped.
KEEP_DIAGNOSTIC_LOGS = 10


def _diagnostics_dir() -> Path:
    ensure_app_directories()
    return app_data_dir() / "diagnostics"


def close_diagnostic_handles() -> None:
    """Close all open fault-handler file handles. Call before shutdown."""
    while _OPEN_HANDLES:
        handle = _OPEN_HANDLES.pop()
        try:
            handle.close()
        except Exception:
            pass


def _prune_diagnostic_logs(diagnostics_dir: Path) -> None:
    """Drop empty fault logs and all but the newest few of each kind. Never raises."""
    for pattern in ("quill-faulthandler-*.log", "quill-thread-dump-*.log"):
        kept: list[tuple[float, str, Path]] = []
        doomed: list[Path] = []
        try:
            for path in diagnostics_dir.glob(pattern):
                stat = path.stat()
                if stat.st_size == 0 and pattern.startswith("quill-faulthandler"):
                    doomed.append(path)
                else:
                    kept.append((stat.st_mtime, path.name, path))
        except OSError:
            continue
        kept.sort(reverse=True)
        doomed += [path for _mtime, _name, path in kept[KEEP_DIAGNOSTIC_LOGS:]]
        for path in doomed:
            try:
                path.unlink()
            except OSError:
                pass  # held open by another running app of the family, or already gone


def setup_fault_handler(diagnostics_dir: Path | None = None) -> Path:
    """Send faulthandler's dumps to a log file in ``diagnostics_dir``.

    ``None`` means QUILL's own ``diagnostics`` folder. A sibling app with a store
    of its own (QUILL Lite) passes its folder, so its crashes land beside its
    logs rather than in a QUILL folder it promises never to create.

    A file rather than the console, for every app, because on Windows
    faulthandler reports *every* structured exception as it is raised -- before
    anyone has had a chance to handle it -- and calls each one "fatal". A
    first-chance exception that Windows (or a hook injected into the process)
    raises and catches itself is therefore printed exactly like a crash, while
    the process carries on unharmed. In a file it costs nothing and is still
    there for the one time it really was the crash.
    """
    if diagnostics_dir is None:
        diagnostics_dir = _diagnostics_dir()
    diagnostics_dir.mkdir(parents=True, exist_ok=True)
    if not _OPEN_HANDLES:  # once per process, before this launch's log exists
        _prune_diagnostic_logs(diagnostics_dir)
    dump_file = diagnostics_dir / f"quill-faulthandler-{int(time.time())}.log"
    # Close the previous handle before enabling a new one so handles don't
    # accumulate over the lifetime of a long-running session.
    if _OPEN_HANDLES:
        try:
            faulthandler.cancel_dump_traceback_later()
        except Exception:
            pass
        close_diagnostic_handles()
    handle = dump_file.open("a", encoding="utf-8")
    _OPEN_HANDLES.append(handle)
    faulthandler.enable(file=handle, all_threads=True)
    # No dump_traceback_later(repeat=True): it wrote every thread's stack every
    # 30 s for the whole session into a log nothing prunes (review #2497). A hang
    # is the wx heartbeat watchdog's job; a crash is faulthandler.enable's.
    return dump_file


def dump_all_thread_stacks(reason: str) -> Path:
    diagnostics_dir = _diagnostics_dir()
    diagnostics_dir.mkdir(parents=True, exist_ok=True)
    dump_file = diagnostics_dir / f"quill-thread-dump-{int(time.time())}.log"
    frames = sys._current_frames()

    with dump_file.open("w", encoding="utf-8") as handle:
        handle.write("QUILL thread dump\n")
        handle.write(f"Reason: {reason}\n")
        handle.write(f"Python: {sys.version}\n")
        handle.write(f"Platform: {platform.platform()}\n\n")
        for thread in threading.enumerate():
            handle.write("=" * 80 + "\n")
            handle.write(f"Thread: {thread.name} ident={thread.ident} daemon={thread.daemon}\n")
            # ``thread.ident`` is documented as ``int | None`` (None for
            # synthetic threads without a real OS thread id). Skip those
            # here -- the frames dict is keyed on the int ident.
            ident = thread.ident
            if ident is None:
                handle.write("No Python frame available (no OS ident).\n\n")
                continue
            frame = frames.get(ident)
            if frame is None:
                handle.write("No Python frame available.\n\n")
                continue
            handle.write("".join(traceback.format_stack(frame)))
            handle.write("\n")

    return dump_file
