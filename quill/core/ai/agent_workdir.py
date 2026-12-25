"""Per-app engine folders, normally emptied after every task (codex.md 8).

Each app's agent engine gets its own folder under
``app_data_dir()/ai/<engine>/<slug>``: Copilot's empty ``working_directory``
and its session state (``COPILOT_HOME``), and later Codex's ``CODEX_HOME``.
By default, nothing in it outlives a task. It is swept when the task ends, on
Stop, and again at the next start. A user may explicitly retain a Copilot
session's ``home`` for resumption; its temporary ``work`` directory is still
cleared every time.

Two subfolders, so the engine's own built-in read tools -- were one ever to
slip through the allowlist -- would find nothing to read:

- ``work`` -- the session's working directory, always empty;
- ``home`` -- the engine's state (threads, session files, logs).

**One request, one folder.** An app runs more than one request at a time: a
question in Ask while a task works, a list of saved sessions while either
runs. They used to share ``<slug>/work`` and ``<slug>/home``, so each one's
start and end swept the other's state out from under it (#4711 B07). Now every
:func:`agent_folders` call names its own run under ``<slug>/runs/<run>``, and
a sweep removes only what no running request holds: this request's own run
when it ends, and runs left by a process that is gone at the next start. A
retained ``home`` is the one deliberately shared place -- it is the person's
kept sessions -- and it is never swept while a request that retains it runs.
"""

from __future__ import annotations

import os
import re
import shutil
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path

from quill.core.paths import app_data_dir

__all__ = ["AgentFolders", "agent_slug", "agent_folders", "sweep"]

_SLUG_STRIP = re.compile(r"[^a-z0-9]+")
_RUNS = "runs"

# Folders a request in this process is using right now, with how many hold each.
_LOCK = threading.Lock()
_HELD: dict[str, int] = {}


def _key(path: Path) -> str:
    return os.path.normcase(str(path))


def _hold(path: Path) -> None:
    key = _key(path)
    _HELD[key] = _HELD.get(key, 0) + 1


def _release(path: Path) -> None:
    key = _key(path)
    left = _HELD.get(key, 0) - 1
    if left > 0:
        _HELD[key] = left
    else:
        _HELD.pop(key, None)


def _is_held(path: Path) -> bool:
    return _HELD.get(_key(path), 0) > 0


def agent_slug(agent_name: str) -> str:
    """A filesystem-safe slug for an app's agent name ("QUILL Lite" -> "quill-lite")."""
    slug = _SLUG_STRIP.sub("-", agent_name.strip().lower()).strip("-")
    return slug or "quill"


@dataclass(frozen=True, slots=True)
class AgentFolders:
    """The folders one app's engine uses for one task."""

    root: Path
    retain_home: bool = False
    #: This request's own name under ``root/runs``. Empty for folders built
    #: directly on a root, which then is the request's own folder.
    run: str = ""

    @property
    def own(self) -> Path:
        """The folder only this request uses."""
        return self.root / _RUNS / self.run if self.run else self.root

    @property
    def work(self) -> Path:
        return self.own / "work"

    @property
    def home(self) -> Path:
        # A retained home is the person's kept sessions: one place, on purpose.
        return self.root / "home" if self.retain_home else self.own / "home"

    def prepare(self) -> AgentFolders:
        """Sweep what no running request holds, then make both folders empty."""
        with _LOCK:
            self._sweep_idle()
            if self.retain_home:
                sweep(self.work)
            else:
                sweep(self.own if self.run else self.work)
                if not self.run and not _is_held(self.root / "home"):
                    sweep(self.root / "home")
            _hold(self.own)
            _hold(self.home)
            self.work.mkdir(parents=True, exist_ok=True)
            self.home.mkdir(parents=True, exist_ok=True)
        return self

    def clear(self) -> None:
        """Delete this request's folders (task end, Stop); never another's."""
        with _LOCK:
            _release(self.own)
            _release(self.home)
            if self.run:
                if not _is_held(self.own):
                    sweep(self.own)
            else:
                sweep(self.work)
                if not self.retain_home and not _is_held(self.home):
                    sweep(self.home)
            self._sweep_idle()
            # Nothing outlives the last task: not even the empty folders.
            for emptied in (self.root / _RUNS, self.root):
                try:
                    emptied.rmdir()  # refuses a folder with anything left in it
                except OSError:
                    break

    def _sweep_idle(self) -> None:
        """Remove what an earlier run left behind and nothing is using.

        Runs of this process that are still going, and runs whose process is
        still alive, are left alone. So is a retained home, unless this
        request does not retain it and nobody else is in it -- turning
        retention off still empties the store at the next start.
        """
        runs = self.root / _RUNS
        any_live = False
        if runs.is_dir():
            for entry in runs.iterdir():
                if _is_held(entry) or _other_process_owns(entry.name):
                    any_live = True
                    continue
                sweep(entry)
        if not self.run:
            return
        kept_home = self.root / "home"
        if not self.retain_home and not _is_held(kept_home) and not any_live:
            sweep(kept_home)
        # ``work`` beside ``home`` is where every request used to run.
        if not _is_held(self.root):
            sweep(self.root / "work")


def agent_folders(
    engine: str,
    agent_name: str,
    *,
    base: Path | None = None,
    retain_home: bool = False,
) -> AgentFolders:
    """New folders for one request to ``engine`` ("copilot", "codex") in ``agent_name``."""
    root_base = base if base is not None else app_data_dir() / "ai"
    return AgentFolders(
        root=root_base / agent_slug(engine) / agent_slug(agent_name),
        retain_home=retain_home,
        run=f"{os.getpid()}-{uuid.uuid4().hex[:12]}",
    )


def _other_process_owns(run: str) -> bool:
    """True when *run* was named by another process that is still running."""
    pid_text = run.split("-", 1)[0]
    if not pid_text.isdigit():
        return False
    pid = int(pid_text)
    if pid == os.getpid():
        return False  # ours, and not held: a run this process finished or lost
    return _process_alive(pid)


def _process_alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            return True  # it exists; it is simply not ours to signal
        return True
    import ctypes

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not handle:
        return False
    try:
        return bool(kernel32.WaitForSingleObject(handle, 0) == 0x102)  # WAIT_TIMEOUT
    finally:
        kernel32.CloseHandle(handle)


def sweep(root: Path) -> None:
    """Remove ``root`` and everything under it; a missing folder is fine.

    Best effort: a file another process still holds is left for the next
    sweep rather than failing the task.
    """
    if not root.exists():
        return
    shutil.rmtree(root, ignore_errors=True)
