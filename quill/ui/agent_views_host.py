"""The shared agent views host (#5209), independent of concrete controls.

Classic receives only the text it historically showed, one append at a time.
Other looks can attach to the same model, with an initial replay and then
record-level events; they never need a second copy of a conversation.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from weakref import WeakValueDictionary

from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent, Record

# A single weak registry, shared with the native views. It holds no permission,
# runner or persisted session state. Queries never open or focus a window.
LIVE_AGENT_VIEWS: WeakValueDictionary[str, Any] = WeakValueDictionary()


def register_live_agent_view(view: Any) -> None:
    LIVE_AGENT_VIEWS[view.model.session.id] = view


def unregister_live_agent_view(view: Any) -> None:
    identity = view.model.session.id
    if LIVE_AGENT_VIEWS.get(identity) is view:
        del LIVE_AGENT_VIEWS[identity]


def agent_window_is_live(window: Any, view: Any = None) -> bool:
    """A destroyed native wrapper or a closed reader is never a candidate."""
    if not window or getattr(
        view if view is not None else getattr(window, "_views", None), "_closed", False
    ):
        return False
    deleting = getattr(window, "IsBeingDeleted", None)
    try:
        return not (callable(deleting) and deleting())
    except RuntimeError:
        return False  # a wx wrapper whose native window was destroyed


def live_agent_windows() -> tuple[Any, ...]:
    """Snapshot the actual registered readers, without changing focus."""
    return tuple(
        view.window
        for view in list(LIVE_AGENT_VIEWS.values())
        if agent_window_is_live(view.window, view)
    )


@dataclass(frozen=True, slots=True)
class ViewPosition:
    """View-local wayfinding expressed in stable model identities."""

    record_id: str = ""
    pane: str = ""
    caret: int = 0
    selection: tuple[int, int] = (0, 0)


class AgentViewsHost:
    def __init__(self, model: ConversationModel, show_classic: Callable[[Record], None]) -> None:
        self.model = model
        self._show_classic = show_classic
        self._detach = model.subscribe(self._classic_event)
        self._active: Callable[[], None] | None = None
        self._capture: Callable[[], ViewPosition] | None = None

    def _classic_event(self, event: ModelEvent) -> None:
        if event.kind == EventKind.APPENDED:
            for record_id in event.record_ids:
                record = self.model.record(record_id)
                if record.classic_text is not None:
                    self._show_classic(record)

    def attach(self, show: Callable[[ModelEvent], None]) -> Callable[[], None]:
        """Attach another formatter to the same records; return its detach."""
        detach = self.model.subscribe(show)
        try:
            show(ModelEvent(EventKind.APPENDED, tuple(r.id for r in self.model.records)))
            show(ModelEvent(EventKind.STATE_CHANGED))
        except BaseException:
            detach()
            raise
        return detach

    def switch_view(
        self,
        show: Callable[[ModelEvent], None],
        *,
        capture: Callable[[], ViewPosition],
        restore: Callable[[ViewPosition], None],
        initial: ViewPosition = ViewPosition(),
    ) -> None:
        """Switch additional views without reconstructing the conversation.

        The caller owns the native widgets and deliberate focus move. The
        composer, runner, queued messages and permissions are owned by the
        window, not by a look. Only record-relative wayfinding crosses here.
        """
        position = self._capture() if self._capture is not None else initial
        detach = self.attach(show)
        try:
            restore(position)
        except BaseException:
            detach()
            raise
        if self._active is not None:
            self._active()
        self._active, self._capture = detach, capture

    def close(self) -> None:
        self._detach()
        if self._active is not None:
            self._active()
        self._active = self._capture = None
