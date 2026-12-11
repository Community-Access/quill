"""Listeners never hear a screen reader through system sound (drop.md B2).

System sound leaves out one process tree (process-loopback exclude mode), the
screen reader running when the show started. That covers a restart of the same
reader (MX-184, in ``demo_audio``), but not a second reader, or one started
after going live: those would go straight to listeners.

:class:`ReaderGuard` closes that gap, and fails closed. Twice a second it lists
the screen readers running. Any reader system sound does not leave out puts
system sound on hold at once -- out of every output, its queued sound thrown
away -- and says so once. When system sound leaves out no reader yet and one
starts, the guard reopens system sound leaving that reader out, and lets it
back. When the reader it could not leave out closes, system sound comes back.

The reader's own speech row (put in on purpose, after a question) is not
system sound, so the guard never touches it.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from dataclasses import replace
from typing import Any

from quill.core.streaming_targets import reader_name

logger = logging.getLogger(__name__)

__all__ = ["READER_POLL_S", "ReaderGuard", "running_readers"]

#: How often the running screen readers are listed (about 1 ms a look). It
#: matches the 100 ms a system-sound queue holds before the mixer reads it,
#: and holding throws that queue away: so sound captured between two looks is
#: still waiting when a new reader is found, and never reaches listeners. At
#: 0.5 s, up to 400 ms could already have gone out. A reader also takes far
#: longer than this to speak after its process starts.
READER_POLL_S = 0.1
#: The order readers are named and left out in, most likely first.
_ORDER = ("jfw.exe", "nvda.exe", "narrator.exe")

Event = Callable[[str, bool], None]


def running_readers() -> list[tuple[str, int]]:
    """Every running screen reader as ``(exe, pid)``, one per exe, most likely first."""
    from quill.platform.windows.process_loopback import READER_PROCESSES

    found: dict[str, int] = {}
    try:
        import psutil

        for process in psutil.process_iter(["pid", "name"]):
            name = str(process.info.get("name") or "").lower()
            if name in READER_PROCESSES and name not in found:
                found[name] = int(process.info["pid"])
    except Exception:  # noqa: BLE001 - no list means no reader we can name
        logger.debug("Could not list screen readers", exc_info=True)
    rank = {name: index for index, name in enumerate(_ORDER)}
    return sorted(found.items(), key=lambda item: rank.get(item[0], len(_ORDER)))


#: Recovery sentences: spoken while live, as their faults were (GATE-13).
SYSTEM_SOUND_BACK = "System sound is back for listeners."
LEAVES_IT_OUT = "leaves it out."
#: Endings of every recovery a live show can report: the reader guard's, a
#: microphone's sound returning (SilenceWatch) and a microphone reconnecting.
RECOVERED = (SYSTEM_SOUND_BACK, LEAVES_IT_OUT, "has sound again.", "reconnected and recording.")


class ReaderGuard:
    """Holds system sound back from listeners while a reader it cannot leave out runs."""

    def __init__(
        self,
        stream: Any,
        *,
        list_readers: Callable[[], list[tuple[str, int]]] = running_readers,
        poll: float = READER_POLL_S,
    ) -> None:
        self.stream = stream
        self.list_readers = list_readers
        self.poll = poll
        #: source_id -> the reader names said when it went on hold.
        self.holding: dict[str, tuple[str, ...]] = {}
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        # Before the first block is mixed, not half a second after -- and quietly:
        # the Go Live check has just warned about a second reader, so saying it
        # again as the window closes would talk over the reader's focus speech.
        self.check(quiet=True)
        self._thread = threading.Thread(target=self._run, daemon=True, name="stream-readers")
        self._thread.start()

    def _run(self) -> None:
        stop = self.stream._stop
        while not stop.wait(self.poll):
            try:
                self.check()
            except Exception:  # noqa: BLE001 - the guard keeps watching
                logger.debug("The screen-reader guard failed one look", exc_info=True)

    @staticmethod
    def _left_out(capture: Any) -> tuple[int, str]:
        source = capture.source
        return source.exclude_process_id, source.exclude_name.lower()

    def check(self, *, quiet: bool = False) -> None:
        """One look: hold, adopt or let back each system-sound source."""
        readers = self.list_readers()
        for capture in list(self.stream._captures):
            if getattr(capture.source, "kind", "") != "system":
                continue
            pid, name = self._left_out(capture)
            # A restart of the reader it leaves out is MX-184's: same name, new pid.
            strangers = [(exe, p) for exe, p in readers if p != pid and exe != name]
            source_id = capture.source.source_id
            if not strangers:
                if source_id in self.holding:
                    self._release(capture)
                continue
            self.stream.mixer.hold(source_id, True)
            if not pid and len(strangers) == 1 and self._adopt(capture, *strangers[0]):
                continue
            names = tuple(reader_name(exe) for exe, _p in strangers)
            if self.holding.get(source_id) != names:
                self.holding[source_id] = names
                if quiet:
                    continue
                left = reader_name(name) if name else ""
                who = " and ".join(names)
                one = len(names) == 1
                why = (
                    f"only {left} can be left out of it"
                    if left
                    else "only one screen reader can be left out of it"
                )
                self.stream.on_event(
                    f"System sound is silent for listeners: {who} "
                    f"{'is' if one else 'are'} running and {why}. It comes back when "
                    f"{who} {'closes' if one else 'close'}.",
                    True,
                )

    def _release(self, capture: Any) -> None:
        source_id = capture.source.source_id
        self.holding.pop(source_id, None)
        self.stream.mixer.hold(source_id, False)
        self.stream.on_event(SYSTEM_SOUND_BACK, False)

    def _adopt(self, capture: Any, exe: str, pid: int) -> bool:
        """Reopen system sound leaving *exe* out; ``True`` once it is back."""
        source_id = capture.source.source_id
        source = replace(
            capture.source,
            exclude_process_id=pid,
            exclude_name=exe,
            label="System sound, without the screen reader",
        )
        fresh = self.stream._reopen(capture, source)
        if fresh is None:
            return False
        self.holding.pop(source_id, None)
        self.stream.mixer.hold(source_id, False)
        # The hold before an adoption lasts a moment and was never said, so this
        # names the reader and the outcome, not a return nobody heard about.
        self.stream.on_event(f"{reader_name(exe)} started; system sound now {LEAVES_IT_OUT}", False)
        return True
