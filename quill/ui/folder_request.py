"""Only the current folder may publish rows to its picker."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

import wx

from quill.ui.surface_lifetime import window_is_going


def request_folder(
    owner: Any,
    window: Any,
    read: Callable[[], Any],
    deliver: Callable[[Any], None],
    failed: Callable[[], None],
) -> None:
    token = object()
    owner._request = token

    def finish(result: Any, error: bool) -> None:
        if owner._request is not token or window_is_going(window):
            return
        owner._request = None
        if error:
            failed()
        else:
            deliver(result)

    def worker() -> None:
        if owner._request is not token:
            return
        try:
            rows = read()
        except Exception:  # noqa: BLE001 - never include transport details or credentials
            wx.CallAfter(finish, None, True)
        else:
            wx.CallAfter(finish, rows, False)

    threading.Thread(  # GATE-40-OK: one directory listing, no polling
        target=worker, daemon=True, name="folder-listing"
    ).start()
