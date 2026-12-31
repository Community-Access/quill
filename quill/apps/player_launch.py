"""Player launch and single-instance IPC, extracted from the frame module."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import wx

from quill.apps.player_address import hand_over, launch_arguments
from quill.core.media import player_explorer


@dataclass(frozen=True)
class LaunchRequest:
    start_in_tray: bool
    initial_paths: list[Path | str]
    explorer_request: player_explorer.Request | None


def prepare(*, slot: str) -> LaunchRequest | int:
    """Validate and claim the primary instance, or hand off and return an exit code."""
    start_in_tray = "--tray" in sys.argv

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

    return LaunchRequest(start_in_tray, initial_paths, explorer_request)


def run(
    app: Any, frame_factory: Any, launch: LaunchRequest, *, safe_mode: bool, log_listener: Any
) -> None:
    frame = frame_factory(
        safe_mode=safe_mode,
        initial_paths=launch.initial_paths,
        explorer_request=launch.explorer_request,
    )
    frame._log_listener = log_listener
    if launch.start_in_tray:
        frame.toggle_window_to_tray()
    else:
        frame.frame.Show()
        frame.frame.Raise()
        wx.CallAfter(frame._focus_initial_control)
    app.MainLoop()
