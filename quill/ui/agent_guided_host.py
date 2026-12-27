"""Guided is actual per-turn supervision, not merely a presentation mode."""

from __future__ import annotations

from typing import Any

from quill.core.ai.conversation_model import SessionState


def guided_selected(window: Any) -> bool:
    return getattr(getattr(getattr(window, "_views", None), "look", None), "look", None) == "guided"


def can_switch_guided(view: Any, requested: str) -> bool:
    current = view.look.look
    if requested == current or "guided" not in (current, requested):
        return True
    window = view.window
    state = view.model.session.state
    review = getattr(window, "_plan_review_waiting", lambda: False)
    return not (
        review()
        or getattr(window, "_running", False)
        or getattr(window, "_busy", False)
        or getattr(window, "_held", None)
        or state in (SessionState.WORKING, SessionState.NEEDS_YOU, SessionState.AT_LIMIT)
    )


def configure_supervision(window: Any, runner: Any) -> None:
    """Called before building a session; unsupported runners cannot start Guided."""
    from quill.core.ai.app_task import AppTaskRunner
    from quill.core.ai.document_task import DocumentTaskRunner
    from quill.core.ai.project_task import ProjectTaskRunner

    guided = guided_selected(window)
    if not isinstance(runner, (AppTaskRunner, DocumentTaskRunner, ProjectTaskRunner)):
        if guided:
            raise RuntimeError(
                "Guided supervision is unavailable for this task. Choose another look."
            )
        return
    runner.supervised = guided
