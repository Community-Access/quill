"""The learner: counting phrases on its own thread, never in the keyboard hook.

Windows quietly removes a low-level keyboard hook whose procedure is slow, so
the hook does nothing here but hand over a :class:`TypedWord` -- one
``queue.put`` -- when a word ends and suggestions are on (IW-SUG-7). This
thread then:

* asks the rules (:class:`LearnRules`) whether to learn at all: suggestions on,
  not paused, and the program allowed by the per-program list (IW-SUG-4);
* turns the word into phrases (:class:`~.phrases.PhraseWindow`) and counts them
  (:class:`~.store.SuggestionStore`);
* when a phrase ends -- a sentence, a pause in the typing, focus moving -- keeps
  the longest of what was just learned and tells the caller about each new
  suggestion, on this thread (IW-SUG-5). Marshalling to the UI is the caller's.

Pure and wx-free; the thread is optional (:meth:`SuggestionLearner.handle` is
what it runs, and what the tests call).
"""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.expansion.suggestions.phrases import PhraseWindow
from quill.core.expansion.suggestions.store import Candidate, SuggestionStore

__all__ = [
    "PAUSE_SECONDS",
    "PROGRAM_MODES",
    "LearnRules",
    "SuggestionLearner",
    "TypedWord",
]

logger = logging.getLogger(__name__)

#: Pause Learning for an Hour.
PAUSE_SECONDS = 3600.0
#: "except": learn everywhere except the listed programs; "only": learn only in them.
PROGRAM_MODES: tuple[str, ...] = ("except", "only")
#: With nothing typed for this long, what was just learned is settled.
IDLE_SECONDS = 5.0
#: Words waiting for the learner beyond this are dropped rather than queued.
MAX_WAITING = 256


@dataclass(frozen=True, slots=True)
class TypedWord:
    """A word just finished, as the keyboard hook saw it. In memory only.

    *text* is the typing buffer at that moment (at most 64 characters, ending
    with the space that finished the word), *process* the program's file name
    and *window* its window handle.
    """

    text: str
    process: str
    window: int


@dataclass(frozen=True, slots=True)
class LearnRules:
    """Whether to learn from a word, and where."""

    enabled: bool = False
    mode: str = "except"
    programs: frozenset[str] = frozenset()

    def allows(self, process: str) -> bool:
        """Whether a word typed in *process* may be learned from."""
        if not self.enabled:
            return False
        name = process.strip().lower()
        if self.mode == "only":
            return bool(name) and name in self.programs
        return name not in self.programs

    @staticmethod
    def from_settings(settings: object) -> LearnRules:
        """The rules in Inkwell's settings (``typing_suggestions`` and the list)."""
        mode = str(getattr(settings, "suggestion_programs_mode", "except") or "except")
        programs = getattr(settings, "suggestion_programs", ()) or ()
        return LearnRules(
            enabled=bool(getattr(settings, "typing_suggestions", False)),
            mode=mode if mode in PROGRAM_MODES else "except",
            programs=frozenset(str(p).strip().lower() for p in programs if str(p).strip()),
        )


class SuggestionLearner:
    """Counts phrases from finished words, on a thread of its own."""

    def __init__(
        self,
        store: SuggestionStore,
        rules: Callable[[], LearnRules],
        on_new: Callable[[list[Candidate]], None],
        *,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._store = store
        self._rules = rules
        self._on_new = on_new
        self._clock = clock
        self._window = PhraseWindow()
        self._fresh: list[Candidate] = []
        self._queue: queue.Queue[TypedWord | None] = queue.Queue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    @property
    def store(self) -> SuggestionStore:
        return self._store

    # -- the thread --

    def start(self) -> None:
        """Start the learning thread. Safe to call twice."""
        if self._thread is not None:
            return
        self._thread = threading.Thread(
            target=self._run, name="quill-inkwell-suggestions", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        """Settle, save and stop. Safe to call twice."""
        thread, self._thread = self._thread, None
        if thread is not None:
            self._queue.put(None)
            thread.join(timeout=2.0)
        with self._lock:
            self._settle()
            self._window.clear()
        try:
            self._store.save()
        except Exception:  # noqa: BLE001 - shutting down: never raise
            logger.warning("Suggestions could not be saved", exc_info=True)

    def offer(self, word: TypedWord) -> None:
        """Hand over a finished word. Never blocks: called from the hook's worker."""
        if self._queue.qsize() < MAX_WAITING:
            self._queue.put_nowait(word)

    def _run(self) -> None:
        while True:
            try:
                item = self._queue.get(timeout=IDLE_SECONDS)
            except queue.Empty:
                self.idle()
                continue
            if item is None:
                return
            try:
                self.handle(item)
            except Exception:  # noqa: BLE001 - a bad word must not end learning
                logger.exception("Learning from a word failed")

    # -- the work --

    def handle(self, word: TypedWord) -> None:
        """Learn from one finished word, if the rules allow it here and now."""
        rules = self._rules()
        with self._lock:
            if not rules.enabled or self._store.paused() or not rules.allows(word.process):
                # Nothing is learned, and nothing typed here joins a phrase later.
                self._window.clear()
                return
            step = self._window.push(word.text, word.window)
            program = word.process.strip().lower()
            for words, text in step.phrases:
                candidate = self._store.see(words, text, program)
                if candidate is not None:
                    self._fresh.append(candidate)
            if step.broke:
                self._settle()

    def idle(self) -> None:
        """Nothing typed for a while: settle what was learned, and save if due."""
        with self._lock:
            self._settle()
            self._window.clear()
        try:
            self._store.save_if_due()
        except Exception:  # noqa: BLE001 - the disk may be gone for a moment
            logger.warning("Suggestions could not be saved", exc_info=True)

    def _settle(self) -> None:
        if not self._fresh:
            return
        fresh, self._fresh = self._fresh, []
        new = self._store.settle(fresh)
        if new:
            try:
                self._on_new(new)
            except Exception:  # noqa: BLE001 - telling is best effort
                logger.exception("Telling about a new suggestion failed")

    # -- control --

    def pause_for(self, seconds: float = PAUSE_SECONDS) -> float:
        """Learn nothing for *seconds*; when learning starts again."""
        until = self._clock() + seconds
        with self._lock:
            self._window.clear()
            self._fresh.clear()
        self._store.pause_until(until)
        return until

    def resume(self) -> None:
        self._store.pause_until(0.0)

    def forget_all(self) -> None:
        """Forget everything learned, in memory and on disk."""
        with self._lock:
            self._window.clear()
            self._fresh.clear()
            self._store.wipe()
