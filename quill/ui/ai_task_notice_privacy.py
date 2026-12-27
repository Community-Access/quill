"""Owner-scoped privacy for the actual task notification routes."""

from __future__ import annotations

from typing import Any

from quill.ui.agent_presenting_output import presenting


def protected_notice(notifier: Any, window: Any = None) -> bool:
    """Inspect only the explicit originating window and its actual app owner/host."""
    if presenting(window) or presenting(notifier._owner):
        return True
    try:
        return presenting(notifier._host())
    except (AttributeError, RuntimeError):
        # An unavailable owner cannot authorize exposing a title.
        return True


def open_current_toast(notifier: Any, key: str, note: Any) -> None:
    """A stale delayed click must not activate a replacement/closed toast."""
    if note is not None and notifier._live.get(key) is note:
        notifier.open(key)


def show_task_toast(
    notifier: Any,
    key: str,
    notice: Any,
    event: str,
    window: Any,
    protected: bool,
    show: Any,
    after: Any,
) -> None:
    notifier.close(key)
    parent = notifier._main_window()
    if not protected and protected_notice(notifier, window):
        return
    note = None
    note = show(
        notice.title,
        notice.body,
        parent=parent,
        on_click=lambda: after(open_current_toast, notifier, key, note),
    )
    if note:
        notifier._live[key] = note
        if not protected:
            if protected_notice(notifier, window):
                notifier.close(key)
            else:
                notifier._cue(event)
