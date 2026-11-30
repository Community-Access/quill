"""The SAPI self-voice's bounded announcement queue (split from prism_bridge, GATE-11)."""

from __future__ import annotations

import queue as _queue

# Bound the queue so a wedged/slow SAPI worker cannot let announcements pile up
# without limit (each is a live document-derived string). When full we drop the
# oldest queued announcement rather than block the UI thread — the newest status
# is the one worth speaking.
_TTS_QUEUE_MAXSIZE = 128
# SVSFPurgeBeforeSpeak: cut off whatever is still being spoken first.
_SVSF_PURGE_BEFORE_SPEAK = 2
# Routine status is stale within a second or two, so only this many may wait
# behind the one being spoken: arrow-keying quickly must not queue 128 readings.
_TTS_ROUTINE_BACKLOG = 3
_tts_queue: _queue.Queue[tuple[str, bool] | None] = _queue.Queue(maxsize=_TTS_QUEUE_MAXSIZE)


def _enqueue_tts(message: str, urgent: bool = False) -> None:
    """Queue *message* for the worker.

    ``urgent`` (force_speech: the QUILL-key prefix, an error) discards every
    queued item and is spoken with a purge, so it is never behind stale text.
    A routine message drops the oldest routine items beyond a small backlog.
    """
    if urgent:
        _drop_queued(0)
    else:
        _drop_queued(_TTS_ROUTINE_BACKLOG - 1)
    while True:
        try:
            _tts_queue.put_nowait((message, urgent))
            return
        except _queue.Full:
            if not _drop_queued(_TTS_QUEUE_MAXSIZE - 1):
                continue


def _drop_queued(keep: int) -> bool:
    """Drop the oldest queued items until at most *keep* remain."""
    dropped = False
    while _tts_queue.qsize() > keep:
        try:
            item = _tts_queue.get_nowait()
        except _queue.Empty:
            break
        _tts_queue.task_done()
        if item is None:
            # Never swallow the shutdown sentinel.
            _tts_queue.put_nowait(None)
            break
        dropped = True
    return dropped
