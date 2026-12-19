"""Why QUILL's announcements took the route they did (#2435).

"I heard a Windows voice on top of NVDA" is the screen-reader user's most
hated symptom, and until now a bug report could not show it: diagnostics said
which backend was active but not why, nor whether a second voice had ever
spoken while a reader was running. This module is the record the report
reads. ``prism_bridge`` notes each route as it takes it (one line per branch)
and ``diagnostics_block`` turns the record plus a fresh reader detection into
flat ``speech_route_*`` keys for the diagnostics environment.

Each distinct route and reason is also written to the log once per session
(#2588), so a log attached to a report says how announcements were spoken --
by the screen reader, by a Windows voice because none runs, or why nothing
spoke -- without one line per announcement. Neither the log line nor the
diagnostics block ever holds what was announced: only the route and the reason.

wx-free, never raises, safe to call from the SAPI worker thread.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)

_NO_ROUTE = "none yet"
_NO_REASON = "nothing has been announced this session"

_lock = threading.Lock()
_route = _NO_ROUTE
_why = _NO_REASON
_self_voice_with_reader = 0
_self_voice_total = 0
_logged: set[tuple[str, str]] = set()


def record(route: str, why: str) -> None:
    """Remember the route the latest announcement took and the reason.

    The first time a route and reason pair is seen this session it is logged;
    after that it is only remembered, so a log stays readable.
    """
    global _route, _why
    with _lock:
        _route = route
        _why = why
        first = (route, why) not in _logged
        if first:
            _logged.add((route, why))
    if first:
        logger.info("Speech route: %s (%s).", route, why)


def note_self_voice(reader_detected: bool) -> None:
    """Count one SAPI self-voice utterance; flag it when a reader was running.

    The flagged counter must stay 0: a nonzero value is the exact "Windows voice
    over NVDA" report, with the count to prove it.
    """
    global _self_voice_with_reader, _self_voice_total
    with _lock:
        _self_voice_total += 1
        if reader_detected:
            _self_voice_with_reader += 1


def reset_for_tests() -> None:
    global _route, _why, _self_voice_with_reader, _self_voice_total
    with _lock:
        _route = _NO_ROUTE
        _why = _NO_REASON
        _self_voice_with_reader = 0
        _self_voice_total = 0
        _logged.clear()


def diagnostics_block(detect: Callable[[], Any] | None = None) -> dict[str, object]:
    """Flat ``speech_route_*`` keys for the diagnostics environment."""
    reader, source = "unknown", ""
    try:
        if detect is None:
            from quill.platform.windows.sr_detect import detect_screen_reader

            detect = detect_screen_reader
        found = detect()
        reader = found.name if found.detected else "none"
        source = found.source
    except Exception:  # noqa: BLE001 - a diagnostic must degrade, never raise
        pass
    try:
        from quill.platform.windows import narrator_announce

        uia = narrator_announce.last_result or "not attempted"
    except Exception:  # noqa: BLE001
        uia = "unavailable"
    with _lock:
        return {
            "speech_route_reader": reader,
            "speech_route_reader_source": source,
            "speech_route_last_route": _route,
            "speech_route_last_reason": _why,
            "speech_route_last_uia_result": uia,
            "speech_route_self_voice_utterances": _self_voice_total,
            "speech_route_self_voice_while_reader": _self_voice_with_reader,
        }
