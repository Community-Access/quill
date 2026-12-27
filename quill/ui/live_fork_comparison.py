"""Read-only comparison of exact related fork answers from the same live owner."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from weakref import ref

from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.fork_comparison import ForkLineage, ReviewedForkSource, compare_related_fork
from quill.stability.redaction import redact_outbound_line
from quill.ui.agent_presenting_output import presenting


class LiveForkSource:
    """Weak existing source identity, not a retained task or duplicated runner."""

    def __init__(
        self,
        window: Any,
        editor: Any,
        parent: Any,
        *,
        project: Any,
        origin: Any,
        reviewed: ReviewedForkSource,
    ) -> None:
        self.reviewed = reviewed
        self._window = ref(window)
        self._editor = ref(editor)
        self._parent = ref(parent)
        self._model = ref(window._model)
        self._owner = ref(window._runtime_owner)
        self._runner = ref(window._runner)
        self._key = window._runtime_key
        self._last_active = window._model.session.last_active
        self._project = ref(project) if project is not None else None
        self._origin = origin

    @classmethod
    def capture(
        cls,
        window: Any,
        editor: Any,
        parent: Any,
        *,
        project: Any,
        origin: Any,
        reviewed: ReviewedForkSource | None,
    ) -> LiveForkSource | None:
        """Only the explicitly reviewed actual source in its existing owner."""
        if reviewed is None:
            return None
        try:
            lease = cls(window, editor, parent, project=project, origin=origin, reviewed=reviewed)
            return lease if lease._current_source() is not None else None
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None

    def _current_source(self) -> ConversationModel | None:
        window, editor, parent = self._window(), self._editor(), self._parent()
        model, owner, runner = self._model(), self._owner(), self._runner()
        try:
            if (
                not window
                or not editor
                or not parent
                or model is None
                or owner is None
                or runner is None
                or window.IsBeingDeleted()
                or presenting(window)
                or window.GetParent() is not parent
                or editor._ai_parent() is not parent
                or getattr(parent, "_quill_agent_runtime_owner", None) is not owner
                or window._runtime_owner is not owner
                or window._runtime_key != self._key
                or window._model is not model
                or window._runner is not runner
                or model.session.id != self.reviewed.session_id
                or model.session.last_active != self._last_active
                or window._running
                or window._held
                or window._plan_review_waiting()
                or getattr(window, "_pending_model_ids", None)
                or getattr(window, "_parked", None)
                or getattr(window, "_present_next", None)
                or getattr(window, "_answering_one", False)
                or getattr(window, "_restore_review_pending", None)
                or getattr(window, "_queue", None)
            ):
                return None
            registered = getattr(owner.host, "can_revisit_idle", None)
            if not callable(registered) or not registered(self._key, model):
                return None
            if self._project is not None:
                project = self._project()
                if (
                    project is None
                    or editor._ai_project() is not project
                    or editor._ai_project_window() is not window
                    or runner.project is not project
                ):
                    return None
            else:
                origin = self._origin
                if (
                    origin is None
                    or origin is not getattr(window._hooks, "editor_origin", None)
                    or not origin.valid()
                    or not origin.current()
                    or origin.owner() is not editor
                ):
                    return None
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return None
        return model

    def source_for(self, fork_window: Any) -> ConversationModel | None:
        parent = self._parent()
        try:
            if (
                not fork_window
                or fork_window.IsBeingDeleted()
                or fork_window.GetParent() is not parent
                or presenting(fork_window)
            ):
                return None
        except (AttributeError, RuntimeError):
            return None
        return self._current_source()


def review_related_fork(
    window: Any,
    source: LiveForkSource | None,
    lineage: ForkLineage | None,
    fork_model: ConversationModel,
    *,
    announce: Callable[[str], None],
    show: Callable[[str], None],
) -> None:
    """The only UI action is opening a sanitized read-only local comparison."""
    if (
        source is None
        or lineage is None
        or not window
        or window.IsBeingDeleted()
        or window._busy
        or presenting(window)
        or window._conversation.model is not fork_model
    ):
        announce("Choose the original settled fork outside Presenting. Nothing was compared.")
        return
    model = source.source_for(window)
    if model is None or source.reviewed != lineage.source:
        announce("The exact originating task is no longer available for this comparison.")
        return
    try:
        result = compare_related_fork(model, fork_model, lineage)
    except UnicodeError:
        announce("The answer cannot be displayed safely for comparison.")
        return
    except ValueError as error:
        announce(redact_outbound_line(str(error)))
        return
    if (
        source.source_for(window) is model
        and window._conversation.model is fork_model
        and not window._busy
        and not presenting(window)
    ):
        show(result.text())
