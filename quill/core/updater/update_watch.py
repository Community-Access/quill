"""What the in-app update window shows, says and offers (owner, 2026-12-29).

Until now an app's Check for Updates closed the app and its helper ran the
setup with nobody told anything until the app came back -- or did not. Now the
app starts a small window before it closes (:mod:`quill.apps.quillville_update_window`),
and the window reads three files the update writes as it goes:

* **the helper's status file** (``update-<id>.status``), one word a line,
  appended by the batch helper :func:`quill.core.self_update.build_apply_update_script`
  writes: ``waiting``, ``exited``, ``installing``, ``installed <code>``,
  ``relaunched``, then ``healthy``, ``rolled_back``, ``cannot_undo``,
  ``install_failed``, ``still_open`` or ``cancelled``, and ``done``;
* **the setup's progress file and log** while it runs
  (:class:`quill.core.updater.setup_progress.SetupWatch`).

**Why the window watches the helper instead of replacing it.** The batch
helper is the part that must survive: it waits for the app to close, runs the
setup, health-checks the new version and undoes the update when it does not
start -- all tested by running it for real (``test_update_helper_runs.py``).
It runs from ``cmd.exe``, outside the shared runtime. The window is a Python
program, so it runs *in* the shared runtime, and when an update replaces the
runtime, Restart Manager closes every program using it -- the 2026-12-24
launch-day bug in another form. Had the window been the one running the
setup, that would have stopped the update half-way; as a watcher, only the
words stop, the update finishes, and the app comes back and says how it went.

**Cancel, only where it is safe** (owner: "Be very friendly and offer Cancel
where it is safe and makes sense"). It is offered while the app is closing and
the update is getting ready, and -- for a setup that reports its progress
(``installer/progress-report.isi``) -- while the setup itself is still
preparing, before it closes a program or copies a file. Cancel leaves a file
beside the progress file; the helper checks for it before it starts the
setup, and the setup checks for it at Preparing to Install. Once files are
being replaced it is gone, and one plain sentence says why.

wx-free and strict-typed.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.updater.setup_progress import SetupWatch, exit_sentence

__all__ = [
    "NOT_SAFE_NOW",
    "UpdateView",
    "UpdateWatch",
    "cancel_path",
    "status_words",
]

#: Said once, when Cancel goes away because cancelling is no longer safe.
NOT_SAFE_NOW = (
    "Cancel is no longer offered: the update is replacing files now, and stopping "
    "part-way could leave the app broken. Close only hides this window; the update keeps going."
)


#: Seconds a setup has to write its first progress line before it is taken to be
#: one that cannot report (built before ``progress-report.isi``).
START_GRACE = 10.0


def cancel_path(progress: Path) -> Path:
    """The file whose presence asks the helper, and the setup, to stop before changing anything."""
    return progress.with_name(progress.name + ".cancel")


def status_words(path: Path) -> list[str]:
    """The helper's status lines so far. Never raises."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [line.strip() for line in text.splitlines() if line.strip()]


@dataclass(frozen=True, slots=True)
class UpdateView:
    """One repaint of the update window."""

    line: str
    #: 0 to 100; -1 when unknown (the bar pulses).
    percent: int = -1
    can_cancel: bool = False
    #: The update has ended, one way or the other.
    finished: bool = False
    #: It ended with the new version installed and running.
    ok: bool = False
    #: Said once, when Cancel was just taken away (:data:`NOT_SAFE_NOW`), else "".
    cancel_gone: str = ""
    #: The app opens again and says how it ended itself; False when nothing will.
    app_says: bool = True


@dataclass(slots=True)
class UpdateWatch:
    """Reads one update's status, progress and log files into :class:`UpdateView`\\ s."""

    status_path: Path
    progress_path: Path
    setup_log: Path | None
    app_name: str
    version: str
    portable: bool = False
    #: The helper waits for the new version to say it started (``started.py``).
    health_checked: bool = True
    #: The person asked for each setup's full window: it asks its own questions.
    wizard: bool = False
    clock: Callable[[], float] = time.monotonic
    _installing_since: float | None = None
    _setup: SetupWatch | None = None
    _was_cancellable: bool = False
    _cancel_asked: bool = False
    _code: int | None = None
    _said_gone: bool = False
    _last: UpdateView | None = field(default=None)

    def request_cancel(self) -> bool:
        """Ask the helper and the setup to stop; False when it is no longer safe."""
        view = self._last or self.poll()
        if not view.can_cancel:
            return False
        try:
            target = cancel_path(self.progress_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("cancel\n", encoding="ascii")
        except OSError:
            return False
        self._cancel_asked = True
        return True

    @property
    def cancel_asked(self) -> bool:
        return self._cancel_asked

    def poll(self) -> UpdateView:
        view = self._view(status_words(self.status_path))
        if self._was_cancellable and not view.can_cancel and not view.finished:
            if not self._said_gone and not self._cancel_asked:
                self._said_gone = True
                view = UpdateView(view.line, view.percent, cancel_gone=NOT_SAFE_NOW)
        self._was_cancellable = self._was_cancellable or view.can_cancel
        self._last = view
        return view

    # -- the words --------------------------------------------------------------

    def _title(self) -> str:
        return f"{self.app_name} {self.version}".strip()

    def _view(self, words: list[str]) -> UpdateView:
        app = self.app_name
        for word in words:
            if word.startswith("installed "):
                tail = word.split(" ", 1)[1].strip()
                self._code = int(tail) if tail.lstrip("-").isdigit() else -1
        last = words[-1] if words else "waiting"
        if last == "done" and len(words) > 1:
            last = words[-2]
        ending = self._ending(last)
        if ending is not None:
            return ending
        if self._cancel_asked:
            if last == "installing" and not self.portable:
                going = self._installing()
                if going.line != "Preparing to install":
                    # The helper had already started the setup, and it had
                    # begun replacing files before it could see the request.
                    return UpdateView(
                        "It was too late to cancel: the setup had already started "
                        f"replacing files, so the update will finish. {going.line}",
                        going.percent,
                    )
            return UpdateView("Cancelling the update")
        if last in ("waiting", "start"):
            return UpdateView(f"Waiting for {app} to close", can_cancel=True)
        if last == "exited":
            return UpdateView("Getting ready to update", can_cancel=True)
        if last == "installing":
            if self.portable:
                return UpdateView(f"Replacing {app}'s files")
            return self._installing()
        if last.startswith("installed"):
            return UpdateView(f"Starting {self._title()}", 100)
        if last == "relaunched":
            return UpdateView(f"Starting {self._title()}", 100)
        return UpdateView("Getting ready to update")

    def _installing(self) -> UpdateView:
        if self.wizard:
            return UpdateView(
                f"The {self.app_name} setup is open in its own window. Answer its questions there."
            )
        if self._setup is None:
            log = self.setup_log or self.progress_path.with_suffix(".log")
            self._setup = SetupWatch(log, self.progress_path)
        state = self._setup.poll()
        if self._installing_since is None:
            self._installing_since = self.clock()
        # A setup that reports itself says when stopping is still safe; an older
        # one cannot be stopped part-way, so Cancel ends when it starts -- after
        # a few seconds' grace, the time a new one takes to write its first line.
        waiting = not state.reported and self.clock() - self._installing_since < START_GRACE
        cancellable = (waiting or (state.reported and state.cancellable)) and not self._cancel_asked
        return UpdateView(state.line(self.app_name), state.percent, can_cancel=cancellable)

    def _ending(self, last: str) -> UpdateView | None:
        app, title = self.app_name, self._title()
        if last == "cancelled" or (self._cancel_asked and last == "install_failed"):
            return UpdateView(
                f"Update cancelled. Nothing was changed. {app} is opening again.",
                0,
                finished=True,
            )
        if last == "install_failed":
            lines = self._setup.log_lines() if self._setup is not None else []
            sentence = exit_sentence(
                app,
                self.version,
                self._code if self._code is not None else None,
                log_lines=lines,
                log_path=self.setup_log if self.setup_log and self.setup_log.is_file() else None,
                close_hint=app,
            )
            return UpdateView(
                f"{sentence} The version you had is unchanged, and {app} is opening again.",
                0,
                finished=True,
            )
        if last == "healthy" or (last == "relaunched" and not self.health_checked):
            return UpdateView(f"{title} is installed. {app} is open.", 100, finished=True, ok=True)
        if last == "rolled_back":
            return UpdateView(
                f"{title} did not start, so the update was undone and the version you had "
                "is back. Nothing of yours was changed.",
                0,
                finished=True,
            )
        if last == "cannot_undo":
            return UpdateView(
                f"{title} did not start, and the update could not be undone by itself. "
                f"Reinstall {app} from QuillVille or the QUILL website.",
                0,
                finished=True,
                app_says=False,
            )
        if last == "still_open":
            return UpdateView(
                f"{app} was still open five minutes later, so the update was not installed. "
                "Nothing was changed. Choose Check for Updates to try again.",
                0,
                finished=True,
                app_says=False,
            )
        return None
