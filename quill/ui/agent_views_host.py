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


class ReaderDispatch:
    """Revocable model subscriptions; old dispatch snapshots cannot revive them.

    ConversationModel notifies a tuple of subscribers. Unsubscribing alone
    does not revoke a callback already copied into that tuple. Each wrapper
    checks its own lifetime, even when a host has since been reinitialized.
    """

    def __init__(self, model: ConversationModel) -> None:
        self._model = model
        self._active = True
        self._detachers: set[Callable[[], None]] = set()

    @property
    def active(self) -> bool:
        return self._active

    def subscribe(
        self, show: Callable[[ModelEvent], None]
    ) -> tuple[Callable[[ModelEvent], None], Callable[[], None]]:
        subscribed = self.active

        def guarded(event: ModelEvent) -> None:
            if subscribed and self.active:
                show(event)

        unsubscribe = self._model.subscribe(guarded) if subscribed else lambda: None

        def detach() -> None:
            nonlocal subscribed
            if subscribed:
                subscribed = False
                self._detachers.discard(detach)
                unsubscribe()

        if subscribed:
            self._detachers.add(detach)
        return guarded, detach

    def close(self) -> None:
        self._active = False
        for detach in tuple(self._detachers):
            detach()


class AgentViewsHost:
    def __init__(self, model: ConversationModel, show_classic: Callable[[Record], None]) -> None:
        self.model = model
        self._show_classic = show_classic
        self._dispatch = ReaderDispatch(model)
        _, self._detach = self._dispatch.subscribe(self._classic_event)
        self._active: Callable[[], None] | None = None
        self._capture: Callable[[], ViewPosition] | None = None

    def _classic_event(self, event: ModelEvent) -> None:
        dispatch, model, show = self._dispatch, self.model, self._show_classic
        if event.kind == EventKind.APPENDED:
            for record_id in event.record_ids:
                if not dispatch.active:
                    return
                record = model.record(record_id)
                if record.classic_text is not None:
                    show(record)

    def attach(self, show: Callable[[ModelEvent], None]) -> Callable[[], None]:
        """Attach another formatter; retirement revokes initial and later replay."""
        guarded, detach = self._dispatch.subscribe(show)
        try:
            guarded(ModelEvent(EventKind.APPENDED, tuple(r.id for r in self.model.records)))
            guarded(ModelEvent(EventKind.STATE_CHANGED))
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
        initial: ViewPosition | None = None,
    ) -> None:
        """Switch additional views without reconstructing the conversation.

        The caller owns the native widgets and deliberate focus move. The
        composer, runner, queued messages and permissions are owned by the
        window, not by a look. Only record-relative wayfinding crosses here.
        """
        dispatch = self._dispatch
        if not dispatch.active:
            return
        fallback = initial if initial is not None else ViewPosition()
        position = self._capture() if self._capture is not None else fallback
        if not dispatch.active:
            return
        detach = self.attach(show)
        try:
            if dispatch.active:
                restore(position)
        except BaseException:
            detach()
            raise
        if not dispatch.active:
            detach()
            return
        if self._active is not None:
            self._active()
        self._active, self._capture = detach, capture

    def close(self) -> None:
        self._dispatch.close()
        self._active = self._capture = None
