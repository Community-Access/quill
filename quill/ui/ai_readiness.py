"""Whether the local AI answers, learned off the UI thread (#3654).

With the default connection (a local Ollama, which needs no key) "is AI ready?"
is a network question: does a server answer at that address. Asking it on the
UI thread froze the window, and silenced the screen reader, for up to three
seconds every time Ask Quill was opened against an address that drops packets.

Two pieces fix that:

* :func:`defer_until_known` asks in the background and then runs the command
  again on the UI thread, by which time the answer is remembered.
* :func:`connection_ready` is ``ai_connection_ready()`` answered from what this
  window already learned, so the several places one command asks do not each
  ask the network.

What is remembered lives on the controller (one window), not in the module, and
only for a short time: an answer of "ready" for five minutes and "not ready"
for fifteen seconds, so starting Ollama and pressing the key again works.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

from quill.core.ai import local_probe
from quill.core.ai import onboarding as ob

READY_SECONDS = 300.0
NOT_READY_SECONDS = 15.0

CHECKING_MESSAGE = "Checking the AI connection..."


def _known(controller: Any, host: str) -> bool | None:
    entry = getattr(controller, "_ai_local_ready", None)
    if not entry or entry[0] != host:
        return None
    _host, ok, at = entry
    age = time.monotonic() - at
    return ok if age < (READY_SECONDS if ok else NOT_READY_SECONDS) else None


def remember(controller: Any, host: str, ok: bool) -> None:
    """Record that the server at *host* did (or did not) answer just now."""
    controller._ai_local_ready = (host, bool(ok), time.monotonic())


def forget(controller: Any) -> None:
    """Drop what was learned (the connection may just have been changed)."""
    controller._ai_local_ready = None


def connection_ready(controller: Any) -> bool:
    """``ai_connection_ready()``, from memory when this window already knows."""
    host = local_probe.local_probe_host()
    if not host:
        return ob.ai_connection_ready()
    known = _known(controller, host)
    if known is not None:
        return known
    ok = ob.ai_connection_ready()
    remember(controller, host, ok)
    return ok


def defer_until_known(controller: Any, then: Callable[[], None]) -> bool:
    """Ask in the background when the answer is a network question not yet known.

    Returns False when nothing needs asking: the caller carries on at once.
    Returns True when the check was started (or one is already running): the
    caller returns, and *then* is called on the UI thread once the answer is
    remembered. A second press while a check runs starts nothing and changes
    nothing; the first press is still the one that continues.
    """
    import wx

    from quill.ui.surface_lifetime import window_is_going

    host = local_probe.local_probe_host()
    if not host or _known(controller, host) is not None:
        return False
    if getattr(controller, "_ai_ready_check_running", False):
        return True
    controller._ai_ready_check_running = True
    controller._set_status(CHECKING_MESSAGE)

    def finish(ok: bool) -> None:
        controller._ai_ready_check_running = False
        if window_is_going(getattr(controller, "frame", None)):
            return
        remember(controller, host, ok)
        then()

    def work() -> None:
        try:
            ok = bool(ob.ai_connection_ready())
        except Exception:  # noqa: BLE001 - an unreadable connection is "not ready"
            ok = False
        wx.CallAfter(finish, ok)

    threading.Thread(target=work, daemon=True).start()  # GATE-40-OK: local AI probe.
    return True
