"""What QuillVille's download window says, and when (QuillVille 1.1.0).

Jeff, 2026-12-26: "when downloading an update or an installer, can we show a
window to show progress of the download so that users understand what is
happening?" The window is :mod:`quill.apps.quillville_progress`; this module is
its words and its clock, wx-free so they are tested without a window:

* **The line** the window's status box shows: "Downloading the installer: 48 MB
  of 230 MB, about 1 minute left", then "Checking the download", then
  "Starting the installer" or "Installing" -- whole words, never a clock face
  (:func:`quill.core.work_progress.duration_words`, the family's Progress words).
* **At most four repaints a second** (:data:`UI_INTERVAL`): a download reports
  every 64 KB, which on a fast line is hundreds of times a second.
* **Speech at most every quarter** -- 25, 50 and 75 percent -- or, on a slow
  download that has not reached the next quarter, every :data:`SLOW_SECONDS`.
  The caller speaks only while the window does *not* have the focus: with the
  focus there the reader reads the box itself (GATE-13), and the box's text
  is kept current instead.

Cancelling is :class:`DownloadCancelled`, raised from the progress callback on
the worker: :func:`quill.core.updates.download_release_asset` deletes its
``.partial`` file on any exception, so a cancel never leaves half an installer.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.error_codes import CodedError

__all__ = [
    "CANCELLED_SENTENCE",
    "PHASE_WORDS",
    "SLOW_SECONDS",
    "SPEAK_STEP",
    "UI_INTERVAL",
    "DownloadCancelled",
    "DownloadClock",
    "Tick",
    "download_line",
    "megabytes",
]

#: The least time between two repaints of the window (seconds): about 4 a second.
UI_INTERVAL = 0.25
#: Speech marks every this many percent.
SPEAK_STEP = 25
#: A download that has not reached its next mark says where it is this often.
SLOW_SECONDS = 30.0
CANCELLED_SENTENCE = "Download cancelled."

#: What each step after the download is called, in the window and aloud.
PHASE_WORDS: dict[str, str] = {
    "verify": "Checking the download",
    "run": "Starting the installer",
    "unpack": "Installing",
}


class DownloadCancelled(CodedError):
    """The person chose Cancel in the download window."""

    code = "QUILL-QUILLVILLE-DOWNLOAD-CANCELLED"


def megabytes(count: int) -> str:
    """``48 MB``; ``1.2 GB`` past a thousand megabytes. Never ``0 MB`` for a start."""
    if count >= 1_000_000_000:
        return f"{count / 1_000_000_000:.1f} GB"
    return f"{max(0, round(count / 1_000_000)):,} MB"


def download_line(done: int, total: int, elapsed: float, *, what: str = "the installer") -> str:
    """The window's line while bytes arrive."""
    from quill.core.work_progress import duration_words, estimate_remaining

    if total <= 0:
        return f"Downloading {what}: {megabytes(done)} so far"
    percent = done * 100.0 / total
    line = f"Downloading {what}: {megabytes(done)} of {megabytes(total)}"
    left = estimate_remaining(percent, elapsed)
    if left is not None:
        line += f", about {duration_words(left)} left"
    return line


@dataclass(frozen=True, slots=True)
class Tick:
    """What one progress report asks of the window."""

    #: Repaint the box and the gauge now (False: too soon after the last).
    repaint: bool
    #: The box's line.
    line: str
    #: The gauge, 0 to 100; -1 when the size is not known (the gauge pulses).
    percent: int
    #: Said aloud when the window does not have the focus; "" for nothing.
    spoken: str = ""


class DownloadClock:
    """Turns ``(bytes done, total)`` reports into repaints and spoken marks.

    *name* is what the speech calls the download ("QUILL Scan 1.3.0"); *what*
    is what the line calls the file ("the installer", "the portable copy").
    """

    def __init__(
        self,
        name: str,
        *,
        what: str = "the installer",
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.name = name
        self.what = what
        self._clock = clock
        self._started = clock()
        self._last_paint = float("-inf")
        self._last_spoken_at = self._started
        self._last_mark = 0

    def tick(self, done: int, total: int) -> Tick:
        now = self._clock()
        elapsed = now - self._started
        percent = int(done * 100 / total) if total > 0 else -1
        line = download_line(done, total, elapsed, what=self.what)
        finished = total > 0 and done >= total
        repaint = finished or now - self._last_paint >= UI_INTERVAL
        if repaint:
            self._last_paint = now
        spoken = ""
        mark = (percent // SPEAK_STEP) * SPEAK_STEP if percent >= 0 else 0
        if 0 < mark < 100 and mark > self._last_mark:
            self._last_mark = mark
            spoken = f"{self.name}, {mark} percent."
        elif not finished and now - self._last_spoken_at >= SLOW_SECONDS:
            # Slow: no new quarter in thirty seconds, so say where it has got.
            spoken = (
                f"{self.name}, {percent} percent."
                if percent >= 0
                else f"{self.name}, {megabytes(done)} so far."
            )
        if spoken:
            self._last_spoken_at = now
        return Tick(repaint=repaint, line=line, percent=percent, spoken=spoken)
