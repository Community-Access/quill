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


_trace_logger: logging.Logger | None = None
_trace_handler: logging.Handler | None = None
_trace_handler_path: Path | None = None
_trace_seq = 0


def _close_trace_handler() -> None:
    global _trace_handler, _trace_handler_path
    if _trace_logger is not None and _trace_handler is not None:
        _trace_logger.removeHandler(_trace_handler)
    if _trace_handler is not None:
        try:
            _trace_handler.close()
        except Exception:  # noqa: BLE001 - closing a diagnostic file must not raise
            pass
    _trace_handler = None
    _trace_handler_path = None


def _write_trace(message: str) -> None:
    """Append one metadata line about *message* to the trace file.

    The file never holds the announced words: text can carry whatever the person
    typed or heard (a key, a password, a document passage), and a diagnostic
    file outlives the session. Each line is a sequence number, the length, and
    the time, which is enough to correlate "an announcement happened here" with
    quill.log. The words themselves stay in the in-memory transcript only. One
    failure turns the file off: the trace must never cost the user their speech.
    """
    global _transcript_path, _trace_logger, _trace_handler, _trace_handler_path, _trace_seq
    path = _transcript_path
    if path is None:
        return
    try:
        if _trace_handler is None or _trace_handler_path != path:
            _close_trace_handler()
            _trace_seq = 0
            from logging.handlers import RotatingFileHandler

            path.parent.mkdir(parents=True, exist_ok=True)
            handler = RotatingFileHandler(
                path, maxBytes=TRACE_MAX_BYTES, backupCount=1, encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter("%(message)s"))
            _trace_logger = logging.getLogger("quill.announcement_trace")
            _trace_logger.propagate = False
            _trace_logger.setLevel(logging.INFO)
            _trace_logger.addHandler(handler)
            _trace_handler, _trace_handler_path = handler, path
        assert _trace_logger is not None
        _trace_seq += 1
        _trace_logger.info("announcement #%d length=%d", _trace_seq, len(message))
    except Exception as exc:  # noqa: BLE001 - tracing must never cost a user their speech
        _close_trace_handler()
        _transcript_path = None
        logging.getLogger(__name__).warning("Announcement trace disabled: %s", exc)


def capture(message: str) -> None:
    """Record *message* in the trace buffer, and a metadata line in the file.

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
