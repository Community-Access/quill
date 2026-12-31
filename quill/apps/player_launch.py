"""Player launch and single-instance IPC, extracted from the frame module."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import wx

from quill.apps.player_address import hand_over, launch_arguments


def launch(frame_factory: Any, *, slot: str, optional_components: tuple[str, ...]) -> int:
    from quill.core.data_location import apply_pending_at_launch

    apply_pending_at_launch()  # queued Data Folder move, before any data read
    from quill.stability.safe_mode import should_enable_safe_mode

    safe_mode = should_enable_safe_mode(sys.argv[1:], os.environ)
    start_in_tray = "--tray" in sys.argv
    from quill.core.media import player_explorer

    try:
        explorer_request = player_explorer.parse_args(sys.argv[1:])
    except ValueError:
        # A malformed explicit verb cannot fall through into ordinary playback.
        return 2
    initial_paths: list[Path | str] = (
        [] if explorer_request else list(launch_arguments(sys.argv[1:]))
    )
    if explorer_request is not None:
        start_in_tray = False
    from quill.core.ipc import (
        enqueue_open_request,
        release_primary_instance,
        try_claim_primary_instance,
    )

    if not try_claim_primary_instance(slot=slot):
        if explorer_request is not None:
            enqueue_open_request(
                player_explorer.encode(explorer_request),
                action=player_explorer.IPC_ACTION,
                slot=slot,
            )
        else:
            hand_over(launch_arguments(sys.argv[1:]), enqueue_open_request, slot=slot)
        return 0

    from quill.core import components

    components.register_running_app("player", optional_components)

    from quill.core.paths import app_data_dir
    from quill.stability.logging_config import configure_logging

    log_listener = configure_logging(app_data_dir() / "logs")
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    enable_dpi_awareness()  # before the first window, or Windows stretches it (#1702)
    app = wx.App()
    frame = frame_factory(
        safe_mode=safe_mode,
        initial_paths=initial_paths,
        explorer_request=explorer_request,
    )
    frame._log_listener = log_listener
    if start_in_tray:
        frame.toggle_window_to_tray()
    else:
        frame.frame.Show()
        frame.frame.Raise()
        wx.CallAfter(frame._focus_initial_control)
    try:
        app.MainLoop()
    finally:
        release_primary_instance(slot=slot)
        log_listener.stop()
    return 0
