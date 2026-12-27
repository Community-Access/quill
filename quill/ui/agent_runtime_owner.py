"""Application-owned scheduling of already prepared native agent runners.

This is the first real registration slice of the Agent Host. The native
controller still owns its broker presentations and explicitly stops on Close.
No hidden-window continuation, socket, or durable task restore is claimed.
Completion is queued through the app's existing wx.CallAfter, after worker
events that were already posted there; no competing timer can move a result
ahead of a final streamed event.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from quill.core.ai.agent_host import AgentHost
from quill.core.ai.agent_prepared_work import PreparedCallbacks
from quill.core.ai.conversation_model import ConversationModel
from quill.core.ai.idle_task_revisit import IdleTaskRevisit
from quill.core.ai.parked_presentations import ParkedPresentations
from quill.ui.surface_lifetime import destroy_event_matches, window_is_going


class AgentRuntimeOwner:
    def __init__(self, post: Callable[[Callable[[], None]], None], *, parent: Any = None) -> None:
        self._post = post
        self._parent = parent
        self._lock = threading.Lock()
        self._posted = False
        self._closed = False
        self.host = AgentHost(notify_ready=self._wake)
        self.idle_revisit = IdleTaskRevisit(self.host)
        self._parked: dict[str, ParkedPresentations] = {}
        self._drafts: dict[str, Any] = {}

    def _wake(self) -> None:
        """Worker-safe signal only; the app thread owns all model delivery."""
        with self._lock:
            if self._closed or self._posted:
                return
            self._posted = True
        try:
            self._post(self._pump)
        except Exception:  # noqa: BLE001 - wx can reject posts during app shutdown
            with self._lock:
                self._posted = False

    def _pump(self) -> None:
        with self._lock:
            self._posted = False
            if self._closed:
                return
        if self._parent is not None and window_is_going(self._parent):
            self.close()
            return
        try:
            # One prepared completion at a time: its callback may queue the next
            # real runner, whose wx.CallAfter events must get their own UI turn.
            self.host.drain(max_deliveries=1)
        finally:
            if not self._closed and self.host.has_pending_delivery():
                self._wake()

    def register(
        self,
        model: ConversationModel,
        *,
        close_idle: Callable[[], None],
        request_stop: Callable[[], None],
    ) -> str:
        return self.host.register(model, close_idle=close_idle, request_stop=request_stop)

    def submit(
        self,
        session_id: str,
        name: str,
        work: Callable[[], Any],
        *,
        on_success: Callable[[Any], None],
        on_failure: Callable[[BaseException], None],
    ) -> None:
        self.host.submit_prepared(
            session_id,
            name,
            work,
            callbacks=PreparedCallbacks(on_success, on_failure),
            owner_confirmed=True,
        )

    def stop(self, session_id: str) -> bool:
        return not self._closed and self.host.stop(session_id, owner_confirmed=True)

    def retain_presentations(self, session_id: str, parked: ParkedPresentations) -> None:
        """Retain the native controller's sole existing presentation queue."""
        self._parked[session_id] = parked

    def retain_draft(self, session_id: str, model: ConversationModel, lease: Any) -> None:
        """The app owner retains exactly one native composer lease for this model."""
        if self._closed or not self.host.owns_registered_model(session_id, model):
            raise ValueError("This task draft is not registered to this owner.")
        if session_id in self._drafts and self._drafts[session_id] is not lease:
            raise ValueError("This task already has its native draft.")
        lease.bind_owner(self, session_id)
        self._drafts[session_id] = lease

    def owns_draft(self, session_id: str, model: ConversationModel, lease: Any) -> bool:
        return bool(
            not self._closed
            and (self._parent is None or not window_is_going(self._parent))
            and self._drafts.get(session_id) is lease
            and self.host.owns_registered_model(session_id, model)
        )

    def release(self, session_id: str) -> None:
        draft = self._drafts.pop(session_id, None)
        if draft is not None:
            draft.close()
        self.idle_revisit.release(session_id)
        parked = self._parked.pop(session_id, None)
        if parked is not None:
            parked.clear()
        if not self._closed:
            self.host.release(session_id)

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
        self.idle_revisit.clear()
        for draft in self._drafts.values():
            draft.close()
        self._drafts.clear()
        self.host.shutdown_application()
        for parked in self._parked.values():
            parked.clear()
        self._parked.clear()
        self._parent = None


def runtime_for(parent: Any) -> AgentRuntimeOwner | None:
    """One real owner retained by the editor/app top-level parent until destruction."""
    if not callable(getattr(parent, "Bind", None)):
        return None
    import wx

    owner = getattr(parent, "_quill_agent_runtime_owner", None)
    if owner is None:
        owner = AgentRuntimeOwner(wx.CallAfter, parent=parent)
        get_id = getattr(parent, "GetId", None)
        parent_id = get_id() if callable(get_id) else None
        parent._quill_agent_runtime_owner = owner

        def destroyed(event: Any) -> None:
            if destroy_event_matches(event, parent, parent_id):
                owner.close()
            event.Skip()

        parent.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
    return owner
