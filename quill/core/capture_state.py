"""One word for where a QUILL Capture take stands, shared by its tray and status bar."""

from __future__ import annotations

from typing import Any

__all__ = ["state_word"]

_BUSY_WORDS = {"Save recording": "Saving", "Save": "Saving", "Start recording": "Starting"}


def state_word(owner: Any) -> str:
    """Saving, Starting, Working, Error, Ready, Paused or Active.

    *owner* is Capture's window: ``_busy``, ``_busy_task`` (the running
    operation's name), ``_session`` and ``_last_failure``, which a new
    operation clears.
    """
    if owner._busy:
        return _BUSY_WORDS.get(getattr(owner, "_busy_task", ""), "Working")
    if owner._session is None:
        return "Error" if getattr(owner, "_last_failure", "") else "Ready"
    return "Paused" if owner._session.paused else "Active"
