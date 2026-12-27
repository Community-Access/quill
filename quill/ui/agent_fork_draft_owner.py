"""Exact owner and selected-record review before a fresh text-only draft."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.core.ai import agent_release_scope
from quill.core.ai.agent_fork import ForkContext, fork_is_current
from quill.core.ai.fork_comparison import ReviewedForkSource, capture_reviewed_source
from quill.core.ai.fork_text_draft import (
    UNAVAILABLE,
    ForkConnection,
    fork_draft_text,
    ready_fork_connections,
)
from quill.ui.agent_presenting_output import presenting


def begin_fork_draft(
    window: Any,
    preview: ForkContext,
    identity: str,
    selected: Callable[[], bool],
    *,
    scope: Callable[[], bool],
    service: Any,
    consent: Callable[[], bool],
    review: Callable[[str, tuple[ForkConnection, ...], ForkContext], ForkConnection | None],
    open_draft: Callable[[ForkConnection, str, ReviewedForkSource | None], None],
) -> bool:
    """True means the review was handled; False retains the old read-only preview."""
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        return False  # the local read-only context view remains available
    announce = window._hooks.announce
    model = window._model
    source_snapshot = (model.session, model.turns, model.changes)
    owner = getattr(window, "_runtime_owner", None)
    owner_key = getattr(window, "_runtime_key", "")
    try:
        record = model.record(identity)
    except KeyError:
        return True

    def current() -> bool:
        try:
            return bool(
                window
                and not window.IsBeingDeleted()
                and not presenting(window)
                and not window._running
                and not window._held
                and not window._plan_review_waiting()
                and window._model is model
                and (model.session, model.turns, model.changes) == source_snapshot
                and getattr(window, "_runtime_owner", None) is owner
                and getattr(window, "_runtime_key", "") == owner_key
                and scope()
                and consent()
                and selected()
                and model.record(identity) is record
                and record.turn == preview.turn
                and fork_is_current(model, preview)
            )
        except Exception:  # noqa: BLE001 - stale owner or selection cannot create a draft
            return False

    if not current():
        announce("The originating task, selected turn or AI permission changed. Nothing was sent.")
        return True
    try:
        choices = ready_fork_connections(service)
    except Exception:  # noqa: BLE001 - unavailable local readiness never opens a draft
        choices = ()
    if not choices:
        announce(UNAVAILABLE)
        return False
    draft = fork_draft_text(preview)
    choice = review(draft, choices, preview)
    if choice is None:
        return True
    try:
        ready = choice in choices and choice in ready_fork_connections(service)
    except Exception:  # noqa: BLE001 - a changed connection is not substituted
        ready = False
    if not ready or not current():
        announce("The selected context or AI changed during review. No draft was opened.")
        return True
    open_draft(choice, draft, capture_reviewed_source(model, identity, preview, draft))
    return True


def bind_fork_draft(window: Any, editor: Any, *, project: Any = None) -> None:
    """Install only on actual editor-owned document or project task windows."""
    if not agent_release_scope.released(agent_release_scope.PreviewFeature.TEXT_EXCHANGE):
        return
    app = editor._ai_host()
    parent = editor._ai_parent()
    service = getattr(app, "ai_service", None)
    origin = getattr(window._hooks, "editor_origin", None)
    if service is None or (project is None and origin is None):
        return

    def consent() -> bool:
        return bool(
            editor
            and editor._ai_host() is app
            and getattr(app, "ai_service", None) is service
            and app.feature_enabled("hosted_ai")
            and not editor._ai_safe_mode()
        )

    def scope() -> bool:
        if not editor or editor._ai_parent() is not parent:
            return False
        if project is not None:
            return (
                editor._ai_project() is project
                and editor._ai_project_window() is window
                and getattr(window._runner, "project", None) is project
            )
        return bool(
            origin is getattr(window._hooks, "editor_origin", None)
            and origin.valid()
            and origin.current()
            and origin.owner() is editor
        )

    def ask(
        draft: str, choices: tuple[ForkConnection, ...], preview: ForkContext
    ) -> ForkConnection | None:
        from quill.ui.agent_fork_draft_dialog import review_fork_draft

        return review_fork_draft(window, draft, choices, preview)

    def opened(choice: ForkConnection, draft: str, reviewed: ReviewedForkSource | None) -> None:
        from quill.ui.agent_fork_draft_frame import ForkDraftFrame
        from quill.ui.live_fork_comparison import LiveForkSource

        source = LiveForkSource.capture(
            window, editor, parent, project=project, origin=origin, reviewed=reviewed
        )
        frame = ForkDraftFrame(
            parent,
            service,
            choice,
            draft,
            consent=consent,
            announce=window._hooks.announce,
            source=source,
        )
        editor._show_ai_window(frame)

    window._views.answer.set_fork_draft(
        lambda preview, identity, selected: begin_fork_draft(
            window,
            preview,
            identity,
            selected,
            scope=scope,
            service=service,
            consent=consent,
            review=ask,
            open_draft=opened,
        )
    )
