"""Direct status and speech boundaries for an explicitly protected owner."""

from __future__ import annotations

from typing import Any

from quill.ui.agent_presenting_output import presenting, protected_text


def owner_status_text(owner: Any, text: str) -> str:
    service = getattr(owner, "_announcement_service", None)
    protect = getattr(service, "safe_output_text", None)
    if callable(protect):
        text = protect(text)
    return protected_text(owner, text)


def lite_action_output(owner: Any, message: str, play: bool) -> tuple[str, bool]:
    return owner_status_text(owner, message), play and not presenting(owner)


def invalidate_shell_status(owner: Any) -> None:
    """Forget the same shell's old transient status on either explicit transition."""
    owner._status_message = ""
    owner._status_base = ""
    bar = owner.frame.GetStatusBar()
    if bar is not None:
        bar.SetStatusText("")


def shell_announcement_service(owner: Any) -> Any:
    service = getattr(owner, "_announcement_service", None)
    if service is None:
        from quill.ui.announce_wiring import build_announcement_service

        service = build_announcement_service(owner)
        owner._announcement_service = service
        subscribe = getattr(service, "subscribe_presentation_change", None)
        if callable(subscribe):
            subscribe(lambda: invalidate_shell_status(owner))
    return service
