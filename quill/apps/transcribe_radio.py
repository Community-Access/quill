"""Receive the one typed Radio selection on startup or through Transcribe's window."""

from __future__ import annotations

from typing import Any

import wx

from quill.core import ipc
from quill.core.radio import recording_handoff


def open_recording(host: Any, request: ipc.OpenRequest) -> None:
    """Only prefill Transcribe a Recording. Its own dialog owns every decision."""
    if host._exit_requested or not host.frame or host.frame.IsBeingDeleted():
        return
    path = recording_handoff.resolve(request)
    if path is None:
        host._announce(
            "The Radio recording changed or is no longer available. Select it again in Radio.",
            force=True,
        )
        return
    purpose = "radio-safe" if recording_handoff.safe_request(request) else "radio"
    host.cmd_transcribe_audio_file([path], purpose=purpose)


def poll(host: Any, slot: str) -> None:
    """Wait for any current modal before draining, and restore before moving focus."""
    if host._exit_requested or not host.frame.IsEnabled():
        return
    requests = ipc.drain_open_requests(slot=slot)
    if not requests:
        return
    host._restore_from_tray()
    if None in requests:
        host.take_dictation_handoff()  # the editor's separate Dictate in Other Programs
    recordings = [item for item in requests if item is not None]

    def show() -> None:
        for request in recordings:
            open_recording(host, request)

    if recordings:
        wx.CallAfter(show)
