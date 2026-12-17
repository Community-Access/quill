"""Stream a public episode from where its redirect chain ends, when the player gave up.

libmpv and the FFmpeg relay stop after 8 redirects; Cast's own episode
connection follows 15 (see :mod:`quill.core.podcasts.stream_address`). When a
streamed episode fails to open, the player asks :func:`retry_resolved`
(after the playback-cache recovery), which follows the chain once, off the UI
thread, and loads the final address at the same position. Once per address:
if the final one fails too, the error is reported as before.

Public episodes only. A show with a saved sign-in is never resolved, and an
address with a user name in it never leaves here; normal play is unchanged,
so a healthy episode costs nothing.
"""

from __future__ import annotations

import urllib.parse
from collections.abc import Callable
from typing import Any

__all__ = ["attach", "retry_resolved"]


def attach(controller: Any, host: Any) -> None:
    """Let *controller* ask *host* whether the playing show is public, and run
    the resolve on *host*'s task manager."""
    controller._stream_redirect_host = host


def _public(host: Any, show_id: object, source: str) -> bool:
    parts = urllib.parse.urlsplit(source)
    if parts.scheme not in ("http", "https") or parts.username or parts.password:
        return False
    library = getattr(host, "_podcast_library", None)
    show = library.find_show(str(show_id)) if library is not None and show_id else None
    return show is not None and not show.is_local and not show.feed_username


def retry_resolved(
    controller: Any, message: str, *, resolve: Callable[[str], str] | None = None
) -> bool:
    """Start following the failed stream's redirect chain. Returns whether it
    started; the caller then reports nothing, because this reloads or reports."""
    host = getattr(controller, "_stream_redirect_host", None)
    source = str(getattr(controller, "_enhanced_source", "") or "")
    tried: set[str] = controller.__dict__.setdefault("_stream_redirects_tried", set())
    if host is None or not source or source in tried:
        return False
    if not _public(host, controller._state.show_id, source):
        return False
    tasks = getattr(host, "_task_manager", None)
    if tasks is None:
        return False
    tried.add(source)
    if resolve is None:
        from quill.core.podcasts.stream_address import final_address

        resolve = final_address

    def work(**_kwargs: object) -> str:
        return resolve(source)

    def done(_op: str, final: str) -> None:
        if controller._enhanced_source != source:
            return  # the listener has moved on
        if not final or final == source:
            controller._on_error(message)  # tried: reported as before
            return
        tried.add(final)
        controller._enhanced_source = final
        controller._pending_play_after_load = True
        controller._start_load(final, start_ms=controller._resume_ms)

    def failed(_op: str, _error: BaseException) -> None:
        if controller._enhanced_source == source:
            controller._on_error(message)

    tasks.submit("podcast-stream-address", work, on_success=done, on_failure=failed)
    return True
