"""Reuse Cast's profile-local app IPC for one strictly validated episode URL."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from quill.core.ipc import OpenRequest
from quill.core.podcasts.cast_episode_links import parse_link

SLOT = "cast"
ACTION = "cast-episode-link"
_MAX_ENCODED = 160  # 2x the maximum ASCII URI length, with a small margin.


def forward(link: str) -> bool:
    if parse_link(link) is None:
        return False
    from quill.core.ipc import enqueue_open_request

    try:
        enqueue_open_request(Path(link.encode("ascii").hex()), action=ACTION, slot=SLOT)
    except OSError:
        return False
    return True


def last_valid_link(requests: Sequence[OpenRequest | None]) -> str:
    """Never open a filesystem object or an unvalidated message from IPC."""
    for request in reversed(requests):
        if request is None or request.action != ACTION:
            continue
        raw = str(request.path)
        if len(raw) > _MAX_ENCODED or not raw.isascii() or not raw.isalnum():
            continue
        try:
            link = bytes.fromhex(raw).decode("ascii")
        except (ValueError, UnicodeDecodeError):
            continue
        if parse_link(link):
            return link
    return ""


def start_poll(host: Any) -> Any:
    import wx

    from quill.core.ipc import drain_open_requests
    from quill.ui.podcasts.episode_link_window import open_episode_link

    def poll(_event: object) -> None:
        link = last_valid_link(drain_open_requests(slot=SLOT))
        if link:
            host._restore_from_tray()
            open_episode_link(host, link=link)

    from quill.ui.surface_lifetime import stop_timer_on_destroy

    timer = wx.Timer(host.frame)
    host.frame.Bind(wx.EVT_TIMER, poll, timer)
    # Stopped when the frame is destroyed, not when MainLoop returns: the loop
    # runs on after the frame goes, and a tick in between sent its timer event
    # to the freed frame -- QUILL Cast's exit crash (0xC0000374, heap
    # corruption, about one run in two). The frame owns the timer, so the
    # frame's destroy is what ends it.
    stop_timer_on_destroy(host.frame, timer)
    timer.Start(500)
    return timer
