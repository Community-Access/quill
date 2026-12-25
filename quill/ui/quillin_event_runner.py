"""Run a Quillin event/timer handler on a bounded set of daemon threads.

Extracted from ``main_frame_quillins`` (GATE-11). Each run spawns one
out-of-process worker; without a bound a handler that hangs (or a timer that
ticks faster than the handler finishes) piles up threads and python children
(#2658). Two limits apply: at most :data:`MAX_CONCURRENT_RUNS` runs at once,
and a timer tick is skipped while the previous run of the same handler is
still alive. The host's own read deadline (``ExtensionHost``) is what ends a
hung run, so a skipped tick is only ever skipped for a bounded time.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.error_codes import user_facing_message
from quill.core.quillins import ExtensionManifest
from quill.core.quillins.command_runs import CommandRuns
from quill.core.quillins.host import ExtensionHost
from quill.core.quillins.trust import effective_granted_capabilities
from quill.ui.main_frame_quillins_host import _EditorHostServices
from quill.ui.quillin_ui_bridge import run_in_background

#: Most handler workers allowed to be running at the same moment.
MAX_CONCURRENT_RUNS = 8

#: Events where only the latest one matters: a burst of tab switches runs the
#: handler once now and once more with the last tab, never once per switch (#2712).
COALESCED_EVENTS: frozenset[str] = frozenset({"document.activated"})

_lock = threading.Lock()
_running: set[tuple[str, str]] = set()
_pending: dict[tuple[str, str], dict] = {}
_active = 0


def make_editor_host(
    frame: Any,
    manifest: ExtensionManifest,
    directory: Path,
    storage: dict[str, str],
    *,
    services: Any = None,
    **timeouts: float,
) -> ExtensionHost:
    """The editor's worker for ``manifest``, limited to its stored grants (#2490).

    ``frame._quillin_grants`` is filled when contributions load; a Quillin the
    frame has no record of gets only what the consent prompt can still refuse.
    *services* replaces the live-editor services (a closing document's
    snapshot, #2703); *timeouts* are ``load_timeout`` / ``invoke_timeout``.
    """

    grants = getattr(frame, "_quillin_grants", {}).get(manifest.id, ())
    return ExtensionHost(
        manifest,
        directory,
        services if services is not None else _EditorHostServices(frame),
        consent=frame._quillin_consent,
        granted_capabilities=effective_granted_capabilities(manifest, grants),
        storage=storage,
        **timeouts,
    )


def announce_on_ui(frame: Any, message: str) -> None:
    """Announce *message* on the UI thread, from whichever thread is calling."""

    _EditorHostServices(frame).announce(message)


def run_command_async(frame: Any, command_id: str, title: str, work: Callable[[], None]) -> None:
    """Run an editor handler command on the task manager (#3274, as Cast/Radio).

    The same :class:`CommandRuns` the companion apps use: a second press while
    it runs says "<title> is still running." once; the handler's effects reach
    the editor through the marshalled host services and consent dialog.
    """

    runs = getattr(frame, "_quillin_command_runs", None)
    if runs is None:
        runs = frame._quillin_command_runs = CommandRuns()
    runs.run(
        command_id,
        title,
        work,
        background=lambda name, job: run_in_background(frame, name, job),
        announce=lambda message: announce_on_ui(frame, message),
    )


def run_event_handler_async(
    frame: Any,
    manifest: ExtensionManifest,
    directory: Path,
    handler_name: str,
    context: dict,
    *,
    skip_if_running: bool = False,
    coalesce: bool = False,
    services: Any = None,
) -> bool:
    """Start the handler on a daemon thread. Returns False when it was skipped.

    Storage is acquired before the thread starts (the dict is shared, but the
    thread only reads/writes its own string-valued entries, which is safe).
    Errors are marshalled back onto the UI thread.
    """

    global _active
    key = (manifest.id, handler_name)
    with _lock:
        if coalesce and key in _running:
            _pending[key] = dict(context)  # the latest wins; the running worker picks it up
            return True
        if _active >= MAX_CONCURRENT_RUNS or (skip_if_running and key in _running):
            return False
        _active += 1
        _running.add(key)

    if not hasattr(frame, "_quillin_storage_data"):
        frame._quillin_storage_data = {}
    storage = frame._quillin_storage_data.setdefault(manifest.id, {})
    wx = frame._wx

    def _run_once(payload: dict) -> None:
        host = make_editor_host(frame, manifest, directory, storage, services=services)
        try:
            host.start()
            host.load()
            host.invoke_event(handler_name, payload)
        except Exception as error:  # never crash; report on the UI thread
            call_after = getattr(wx, "CallAfter", None)
            if callable(call_after):
                call_after(frame._set_status, f"Quillin event error: {user_facing_message(error)}")
        finally:
            host.close()

    def _worker() -> None:
        global _active
        payload: dict | None = dict(context)
        while payload is not None:
            _run_once(payload)
            with _lock:  # a coalesced event that arrived meanwhile runs next, here
                payload = _pending.pop(key, None) if coalesce else None
                if payload is None:
                    _active -= 1
                    _running.discard(key)

    thread = threading.Thread(  # GATE-40-OK: ad-hoc one-shot Quillin event/timer dispatch
        target=_worker, daemon=True
    )
    # A daemon thread is required so a slow out-of-process worker never blocks
    # the UI; the worker is killed when its ExtensionHost closes (or times out)
    # and the thread is daemonic (abandoned on shutdown).
    thread.start()
    return True
