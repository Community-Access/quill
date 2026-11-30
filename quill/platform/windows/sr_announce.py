from __future__ import annotations

import logging
from collections import deque
from collections.abc import Callable
from pathlib import Path

AnnounceHandler = Callable[[str], None]

_handler: AnnounceHandler | None = None
_transcript_enabled = False
#: Capped: a long session with the trace left on must not grow without bound.
TRACE_MAX_BYTES = 1_000_000
_transcript: deque[str] = deque(maxlen=2000)
_transcript_path: Path | None = None


def set_announce_handler(handler: AnnounceHandler) -> None:
    global _handler
    _handler = handler


def enable_transcript_capture(enabled: bool = True) -> None:
    global _transcript_enabled
    _transcript_enabled = enabled


def clear_transcript() -> None:
    _transcript.clear()


def transcript_entries() -> list[str]:
    return list(_transcript)


def set_transcript_path(path: Path | None) -> None:
    global _transcript_path
    _transcript_path = path


def _write_trace(message: str) -> None:
    """Append *message* to the trace file; one failure turns the file off.

    The trace is a diagnostic aid and must never be able to remove speech, so a
    locked or full disk is logged once and the file is dropped for the session.
    """
    global _transcript_path
    path = _transcript_path
    if path is None:
        return
    try:
        # The trace file outlives the session: never put a secret the app
        # has been told about (a key or password the person typed) on disk.
        from quill.stability.redaction import redact_known_secrets

        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.stat().st_size > TRACE_MAX_BYTES:
                path.replace(path.with_name(path.name + ".1"))
        except FileNotFoundError:
            pass
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(f"{redact_known_secrets(message)}\n")
    except Exception as exc:  # noqa: BLE001 - tracing must never cost a user their speech
        _transcript_path = None
        logging.getLogger(__name__).warning("Announcement trace disabled: %s", exc)


def capture(message: str) -> None:
    """Record *message* in the trace buffer and file, without speaking it.

    What the Transcript sink calls: the service has already delivered the
    message to every other channel, so reaching the speech handler from here
    would say it twice. Never raises.
    """
    if not _transcript_enabled:
        return
    _transcript.append(message)
    _write_trace(message)


def announce(message: str) -> None:
    capture(message)
    if _handler is not None:
        _handler(message)
