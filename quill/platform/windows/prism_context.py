"""The one Prism ``Context`` a process uses, kept until the process exits.

A Prism ``Backend`` borrows from the ``Context`` that made it:
``Backend.__del__`` calls ``prism_backend_free``, which reaches into that
context, so a backend freed after its context has been shut down
(``Context.__del__`` calls ``prism_shutdown``) works on freed memory. Nothing
made the engine release them in a safe order. An
``AnnouncementEngine`` that holds them usually lives in a reference cycle (the
window that owns it, its bound-method event handlers), and when the garbage
collector frees a cycle it runs the finalizer of everything the cycle alone
kept alive -- the backend and the context included -- in no defined order.
Whenever the context went first, the backend's free ran on freed memory: an
access violation in ``prism/core.py`` ``Backend.__del__``, or quiet heap
damage that surfaced later. Reproduced (2026-12-13) with
``e = AnnouncementEngine("prism"); e.cycle = e; del e; gc.collect()``, and
with a bare ``AnnouncementEngine("prism")`` dropped as a temporary.

Keeping one context for the whole process removes the ordering altogether:
every backend may be freed at any time, by refcount or by the collector, on
any thread, because its context is never freed under it. At interpreter exit
Prism's own ``__del__`` methods skip their native calls
(``sys.is_finalizing()``), so nothing is freed out of order then either.
Backends are still acquired afresh by every probe, so a screen reader that
starts or stops is found by the next one exactly as before.
"""

from __future__ import annotations

import threading
from typing import Any

#: id(prism module) -> (the module, its one Context). The module is held beside
#: its context so that its id cannot be reused by another object.
_contexts: dict[int, tuple[Any, Any]] = {}
_lock = threading.Lock()


def shared_prism_context(prism_module: Any) -> Any:
    """Return *prism_module*'s process-wide ``Context``, creating it on first use.

    Raises whatever ``Context()`` raises; a failed creation is not remembered,
    so the next call tries again.
    """
    key = id(prism_module)
    with _lock:
        held = _contexts.get(key)
        if held is None:
            held = (prism_module, prism_module.Context())
            _contexts[key] = held
        return held[1]
