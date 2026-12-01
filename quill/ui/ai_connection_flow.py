"""Preferences > AI Connection: open the connection dialog and report the outcome.

Moved out of :mod:`quill.ui.main_frame_preferences` under GATE-11 (that module
is at its ceiling, and qc.md X-01 needed room there for Find a setting). The
behaviour is unchanged: the status bar says whether the connection is ready.
"""

from __future__ import annotations

from typing import Any

__all__ = ["open_ai_connection"]


def _report(frame: Any, ok: bool, message: str) -> None:
    frame._set_ai_menu_status_badge(ok, message)
    detail = frame._compact_ai_status_detail(frame._plain_language_ai_status_detail(message))
    outcome = "Ready." if ok else "Needs attention."
    summary = f"Updated AI connection settings. {outcome} {detail}"
    frame._set_status(summary)
    frame._announce(summary)  # the check finishes after the dialog closed


def open_ai_connection(frame: Any) -> None:
    """Run the AI connection dialog on *frame* (a ``MainFrame``).

    The connection check runs off the UI thread once the dialog closes (#3593),
    so the outcome arrives through ``on_verified`` rather than on return.
    """
    from quill.ui.assistant_tools import AssistantConnectionDialog

    dialog = AssistantConnectionDialog(frame.frame)
    dialog.on_verified = lambda ok, message: _report(frame, ok, message)
    if dialog.show_modal():
        frame._set_status("Updated AI connection settings. Checking the connection...")
    else:
        frame._set_status("AI connection settings cancelled")
