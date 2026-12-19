"""How the watch queue bounds its own persistence (#4694 row 15).

Two pieces :class:`quill.core.watch_queue.WatchQueue` uses: a ceiling on the
finished items its list keeps, and a per-thread save deferral so a poller's
folder scan writes the queue once rather than once per file found. Kept apart
from the queue so that module stays under its size cap (GATE-11).

UI-framework-agnostic: no ``wx`` imports.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager

__all__ = ["MAX_FINISHED_ITEMS", "SaveDeferral", "oldest_finished"]

#: How many finished (done or skipped) items the list keeps; the oldest go
#: first. The processed record, not the list, is what stops a re-run, so a
#: pruned item is never actioned again -- but without a ceiling a busy folder
#: grew the list, and the file rewritten on every change, without end.
MAX_FINISHED_ITEMS = 1_000


def oldest_finished(
    order: Iterable[str], is_finished: Callable[[str], bool], *, keep: int | None = None
) -> set[str]:
    """The ids of the oldest finished items past *keep* (default the ceiling)."""
    ceiling = MAX_FINISHED_ITEMS if keep is None else keep
    finished = [item_id for item_id in order if is_finished(item_id)]
    overflow = len(finished) - ceiling
    return set(finished[:overflow]) if overflow > 0 else set()


class SaveDeferral:
    """Defers saves made on one thread inside :meth:`block` to its end.

    Per thread, so one poller's scan never holds back the worker's own writes;
    and since every write saves the whole queue, any write from anywhere
    carries the deferred changes with it.
    """

    def __init__(self) -> None:
        self._local = threading.local()
        self._dirty = False

    def defer(self) -> bool:
        """True (and the queue marked dirty) when this thread is deferring."""
        if getattr(self._local, "depth", 0):
            self._dirty = True
            return True
        self._dirty = False
        return False

    @contextmanager
    def block(self, lock: threading.RLock, flush: Callable[[], None]) -> Iterator[None]:
        """Run the block, then *flush* under *lock* once if anything was deferred."""
        depth = int(getattr(self._local, "depth", 0))
        self._local.depth = depth + 1
        try:
            yield
        finally:
            self._local.depth = depth
            if depth == 0:
                with lock:
                    if self._dirty:
                        flush()
