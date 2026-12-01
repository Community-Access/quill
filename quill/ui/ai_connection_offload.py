"""Connection checks and model discovery for the AI dialogs, off the UI thread.

``verify_assistant_connection`` and ``list_assistant_models`` are network calls
that can wait out a full timeout against an unreachable endpoint. Called from a
button handler they freeze the window and the screen reader (#3593); here they
run on a worker (``run_off_thread``) and the result is applied on the UI
thread, only while the dialog is still open.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.off_thread import run_off_thread

__all__ = ["discover_models", "verify_connection"]


def verify_connection(
    settings: Any,
    api_key: str,
    done: Callable[[bool, str], None],
    *,
    announce: Callable[[str], None] | None = None,
    alive: Callable[[], bool] | None = None,
) -> None:
    """Verify the connection on a worker; ``done(ok, message)`` runs on the UI thread."""
    from quill.ui import assistant_tools

    def failed(error: BaseException) -> None:
        done(False, f"Could not verify the connection: {error}")

    run_off_thread(
        lambda: assistant_tools.verify_assistant_connection(settings, api_key),
        lambda outcome: done(*outcome),
        failed=failed,
        name="ai-verify-connection",
        announce=announce,
        busy="Verifying the connection...",
        alive=alive,
    )


def discover_models(
    dialog: Any,
    wx: Any,
    settings: Any,
    api_key: str,
    *,
    title: str,
    empty_message: str,
    set_status: Callable[[str], None],
    chosen: Callable[[str, list[str]], None],
    announce: Callable[[str], None] | None = None,
    alive: Callable[[], bool] | None = None,
) -> None:
    """List models on a worker, then show the result or the picker on the UI thread."""
    from quill.core.assistant_ai import list_assistant_models
    from quill.ui import assistant_tools
    from quill.ui.dialog_contract import show_message_box

    def say(message: str, icon: int) -> None:
        set_status(message)
        show_message_box(message, title, icon | wx.OK, dialog, announce=announce)

    def landed(outcome: tuple[list[str], str | None]) -> None:
        models, error = outcome
        if error is not None:
            say(error, wx.ICON_WARNING)
        elif not models:
            say(empty_message, wx.ICON_INFORMATION)
        else:
            picker = assistant_tools.SearchableModelPickerDialog(dialog, models)
            selected = picker.show_modal_and_get_selection()
            if selected:
                chosen(selected, models)
            else:
                set_status("Model selection cancelled.")

    set_status("Listing models...")
    run_off_thread(
        lambda: list_assistant_models(settings, api_key),
        landed,
        failed=lambda e: say(f"Could not list models: {e}", wx.ICON_WARNING),
        name="ai-list-models",
        announce=announce,
        busy="Listing models...",
        alive=alive,
    )
