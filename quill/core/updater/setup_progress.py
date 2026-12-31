"""What a quiet setup is doing, in words: its stages, its percentage, and how it ended.

Every install and update QuillVille or an app starts runs **quietly** (owner
decision, 2026-12-29: "quiet by default for everyone"): Inno Setup's own
switches for no windows, no message boxes and no restart, and a log. Nobody
then sees the wizard, so the family says what the setup is doing instead --
QuillVille's download window (:mod:`quill.apps.quillville_progress`) and the
in-app update window (:mod:`quill.apps.quillville_update_window`) both read it
from here. wx-free and strict-typed; nothing here starts anything.

**Two sources, best first.**

* **The progress file.** Each installer built from 2026-12-29 includes
  ``installer/progress-report.isi``: given ``/PROGRESSFILE="<path>"`` it
  writes its stage and percentage to that file, replaced whole each time
  (:func:`parse_progress_file`), so the row can say "Installing Quill Radio:
  60 percent".
* **The setup log**, for every installer already published (none of them has
  the include). Inno writes a line as it reaches each stage, so the log is read
  as it grows (:class:`LogTail`, :func:`stage_for_line`): "Shutting down
  applications using our files" is Restart Manager closing programs, a ``Dest filename`` under
  ``QuillVille\\Runtime`` is the shared runtime, any other is the app, "Saving
  uninstall information." is the finish. The samples the tests read are real
  logs from Quill Weather 3.2.0's launch day, trimmed.

The progress file's stage wins; the log still says *which* part is being
installed, the shared runtime or the app, because only the log names the files.

**The ending** (:func:`exit_sentence`): one sentence from the setup's exit code
and what its log says, naming the cause when the log has one -- a file in use,
a full disk -- and where the log is, for support. In a quiet setup nobody can
press Cancel, so exit code 5 is never "you cancelled": it is Inno answering
Abort to an error box nobody was shown, and the log says which.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "APP",
    "CLOSING",
    "DONE",
    "FINISHING",
    "PREPARING",
    "RUNTIME",
    "STAGE_ORDER",
    "SetupState",
    "SetupWatch",
    "StageSpeech",
    "LogTail",
    "ProgressReport",
    "cause_from_log",
    "exit_sentence",
    "parse_progress_file",
    "quiet_arguments",
    "stage_for_line",
    "stage_line",
]

PREPARING = "preparing"
CLOSING = "closing"
RUNTIME = "runtime"
APP = "app"
FINISHING = "finishing"
DONE = "done"
#: The stages in the order a setup goes through them.
STAGE_ORDER: tuple[str, ...] = (PREPARING, CLOSING, RUNTIME, APP, FINISHING, DONE)
#: What the progress file may call the file-copying stage before the log says which part.
_INSTALLING = "installing"

#: Speech for a stage change at most this often, when it is said at all.
STAGE_SPEECH_SECONDS = 30.0

_TIMESTAMP = re.compile(r"^\ufeff?\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d+\s+")
_RUNTIME_PATH = re.compile(r"\\QuillVille\\Runtime\\", re.IGNORECASE)


def stage_line(stage: str, app_name: str, percent: int = -1) -> str:
    """The window's line for *stage*: "Installing Quill Radio: 60 percent"."""
    words = {
        PREPARING: "Preparing to install",
        CLOSING: "Closing programs that use the files being replaced",
        RUNTIME: "Installing the shared runtime",
        APP: f"Installing {app_name}",
        _INSTALLING: f"Installing {app_name}",
        FINISHING: "Finishing",
        DONE: "Finishing",
    }.get(stage, "Preparing to install")
    if 0 <= percent <= 100 and stage in (RUNTIME, APP, _INSTALLING):
        return f"{words}: {percent} percent"
    return words


# -- the log ------------------------------------------------------------------------


def stage_for_line(line: str) -> str | None:
    """The stage one Inno log line puts the setup in, or None for a line that says nothing new."""
    text = _TIMESTAMP.sub("", line).strip()
    if text.startswith("Dest filename:"):
        return RUNTIME if _RUNTIME_PATH.search(text) else APP
    # Restart Manager finds the programs before the install starts, and closes
    # them just after "Starting the installation process."
    if text.startswith("Shutting down applications using our files"):
        return CLOSING
    if text.startswith(("Saving uninstall information", "Installation process succeeded")):
        return FINISHING
    if text.startswith("Log closed"):
        return DONE
    if text.startswith(("Log opened", "Setup version", "Created temporary directory")):
        return PREPARING
    return None


class LogTail:
    """Reads what has been added to a growing log since the last read. Never raises.

    Inno writes the log in UTF-8 with a byte-order mark; a line still being
    written (no line break yet) waits for the next read.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._offset = 0
        self._partial = b""

    def read(self) -> list[str]:
        try:
            with self.path.open("rb") as handle:
                handle.seek(self._offset)
                data = handle.read()
        except OSError:
            return []
        if not data:
            return []
        self._offset += len(data)
        data = self._partial + data
        *complete, self._partial = data.split(b"\n")
        return [
            raw.decode("utf-8", errors="replace").lstrip("\ufeff").rstrip("\r") for raw in complete
        ]


# -- the progress file ------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ProgressReport:
    """What ``installer/progress-report.isi`` last wrote."""

    stage: str
    #: 0 to 100; -1 when the stage has no percentage.
    percent: int = -1
    #: True while stopping now would change nothing (before any file is replaced).
    cancellable: bool = False


def parse_progress_file(text: str) -> ProgressReport | None:
    """``stage=app`` / ``percent=60`` / ``cancel=no`` lines; None when it says nothing usable."""
    values: dict[str, str] = {}
    for line in text.lstrip("\ufeff").splitlines():
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip().lower()] = value.strip().lower()
    stage = values.get("stage", "")
    if stage not in (*STAGE_ORDER, _INSTALLING):
        return None
    try:
        percent = int(values.get("percent", "-1"))
    except ValueError:
        percent = -1
    if not 0 <= percent <= 100:
        percent = -1
    return ProgressReport(stage, percent, values.get("cancel", "no") == "yes")


# -- both, watched together --------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SetupState:
    """Where a running setup has got, for one repaint."""

    stage: str
    percent: int = -1
    #: The installer reports progress itself (it has ``progress-report.isi``).
    reported: bool = False
    cancellable: bool = False

    def line(self, app_name: str) -> str:
        return stage_line(self.stage, app_name, self.percent)


@dataclass(slots=True)
class SetupWatch:
    """Watches one setup's progress file and log; :meth:`poll` says where it has got."""

    log_path: Path
    progress_path: Path | None = None
    #: The log's lines worth keeping for the ending (the tail, and every error box).
    _tail: list[str] = field(default_factory=list)
    _log: LogTail | None = None
    _log_stage: str = PREPARING

    def __post_init__(self) -> None:
        self._log = LogTail(self.log_path)

    def poll(self) -> SetupState:
        assert self._log is not None
        for line in self._log.read():
            self._keep(line)
            stage = stage_for_line(line)
            if stage is not None and _later_or_install(stage, self._log_stage):
                self._log_stage = stage
        report = self._report()
        if report is None:
            return SetupState(self._log_stage)
        stage = report.stage
        if stage in (_INSTALLING, APP, RUNTIME) and self._log_stage in (RUNTIME, APP):
            stage = self._log_stage  # only the log knows which part
        elif stage == _INSTALLING:
            stage = APP
        return SetupState(stage, report.percent, reported=True, cancellable=report.cancellable)

    def _report(self) -> ProgressReport | None:
        if self.progress_path is None:
            return None
        try:
            return parse_progress_file(self.progress_path.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError):
            return None

    def _keep(self, line: str) -> None:
        self._tail.append(line)
        if len(self._tail) > 400:
            # Keep every error box; drop the oldest ordinary line.
            for index, old in enumerate(self._tail):
                if "suppressed message box" not in old and "failed" not in old.lower():
                    del self._tail[index]
                    break
            else:
                del self._tail[0]

    def log_lines(self) -> list[str]:
        """What the log said, as far as it was read (read the rest first)."""
        self.poll()
        return list(self._tail)


def _later_or_install(new: str, old: str) -> bool:
    """A stage moves forward, except that runtime and app may take turns while files copy."""
    if new in (RUNTIME, APP) and old in (RUNTIME, APP):
        return True
    return STAGE_ORDER.index(new) >= STAGE_ORDER.index(old)


# -- speech ---------------------------------------------------------------------------------


class StageSpeech:
    """A stage change is said at most every thirty seconds (the download's slow-line rule)."""

    def __init__(self, name: str, *, clock: Callable[[], float] = time.monotonic) -> None:
        self.name = name
        self._clock = clock
        self._last_said = float("-inf")
        self._last_line = ""

    def said_elsewhere(self) -> None:
        """Something else was just said (a download quarter): the clock starts again."""
        self._last_said = self._clock()

    def hear(self, line: str) -> str:
        """What to say for *line* now: "" when it is the same stage or too soon."""
        stage_words = line.split(":", 1)[0]
        if stage_words == self._last_line:
            return ""
        now = self._clock()
        if now - self._last_said < STAGE_SPEECH_SECONDS:
            return ""
        self._last_line = stage_words
        self._last_said = now
        return f"{self.name}: {line}."


# -- the switches ---------------------------------------------------------------------------


def quiet_arguments(
    *,
    log: Path,
    progress: Path | None,
    first_install: bool,
    show_wizard: bool = False,
) -> list[str]:
    """The setup's command line, one argument each, quotes included where a path needs them.

    Quiet unless *show_wizard*: no windows, no message boxes, no restart. A
    first install also chooses what the wizard would have asked (owner, 2026-12-29:
    "desktop icon, no to documentation"): the compact type, which leaves the
    documentation out, and ``/DESKTOPICON=yes``, which installers with
    ``desktop-and-launch.isi`` from 2026-12-29 read (older ones ignore it). An
    update passes neither: a quiet Inno setup keeps the previous install's choices.
    """
    args: list[str] = []
    if not show_wizard:
        args += ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
        if first_install:
            args += ["/TYPE=compact", "/DESKTOPICON=yes"]
    args.append(f'/LOG="{log}"')
    if progress is not None:
        args.append(f'/PROGRESSFILE="{progress}"')
    return args


# -- the ending -------------------------------------------------------------------------------

_IN_USE = re.compile(
    r"appears to be in use|being used by another process|code 32\b|"
    r"(DeleteFile|MoveFile\w*|CreateFile|replace the existing file)[^\n]*code 5\b",
    re.IGNORECASE,
)
_DISK_FULL = re.compile(r"not enough space|disk is full|code 112\b", re.IGNORECASE)
_DENIED = re.compile(r"Access is denied|code 5\b", re.IGNORECASE)
_PREPARE = re.compile(r"PrepareToInstall failed:\s*(.+)", re.IGNORECASE)


def _joined(lines: Sequence[str]) -> str:
    """The log as text, continuation lines (no timestamp) joined to the line they belong to."""
    out: list[str] = []
    for line in lines:
        if out and line.strip() and not _TIMESTAMP.match(line):
            out[-1] += " " + line.strip()
        else:
            out.append(_TIMESTAMP.sub("", line).strip())
    return "\n".join(out)


def cause_from_log(lines: Sequence[str]) -> str:
    """The plain cause a log gives for a failed setup, or "" when it gives none."""
    text = _joined(lines)
    if _IN_USE.search(text):
        return "a file it needed to replace was in use"
    if _DISK_FULL.search(text):
        return "there is not enough space on the disk"
    if match := _PREPARE.search(text):
        return f"its setup said: {match.group(1).strip().rstrip('.')}"
    if "suppressed message box" in text and _DENIED.search(text):
        return "Windows did not let it change a file it needed to"
    return ""


def exit_sentence(
    name: str,
    version: str,
    code: int | None,
    *,
    verb: str = "installed",
    log_lines: Sequence[str] = (),
    log_path: Path | None = None,
    quiet: bool = True,
    cancelled: bool = False,
    close_hint: str = "",
) -> str:
    """One sentence for how a setup ended: "QUILL Cast 2.0.1 could not be installed: ...".

    *close_hint* is the program to close for a file in use ("QUILL Cast");
    *cancelled* says the person asked to cancel. A failure names where the log is.
    """
    title = f"{name} {version}".strip()
    if code == 0:
        return f"{title} is {verb}."
    if cancelled and code in (2, 5, 7, None):
        return f"{title} was not {verb}: you cancelled it before anything was changed."
    if not quiet and code in (2, 5):
        return f"The {name} installer was cancelled."
    cause = cause_from_log(log_lines)
    if not cause:
        cause = {
            None: "its setup could not be started",
            1: "its setup could not start",
            2: "its setup stopped before installing anything",
            3: "its setup stopped while getting ready to install",
            4: "its setup stopped part-way with an error",
            5: "its setup stopped at an error and put things back as they were",
            7: "its setup found it could not go ahead",
            8: "Windows needs to restart before it can be installed",
        }.get(code, f"its setup stopped with code {code}")
    sentence = f"{title} could not be {verb}: {cause}."
    if cause.startswith("a file it needed to replace was in use"):
        program = close_hint or name
        sentence += f" Close {program} and try again."
    elif code == 8:
        sentence += " Restart Windows and try again."
    if log_path is not None:
        sentence += f" The setup's log is {log_path}."
    return sentence
