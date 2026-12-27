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


class AgentRuntimeOwner:
    def __init__(self, post: Callable[[Callable[[], None]], None]) -> None:
        self._post = post
        self._lock = threading.Lock()
        self._posted = False
        self._closed = False
        self.host = AgentHost(notify_ready=self._wake)
        self.idle_revisit = IdleTaskRevisit(self.host)
        self._parked: dict[str, ParkedPresentations] = {}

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

    def release(self, session_id: str) -> None:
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
        self.host.shutdown_application()
        for parked in self._parked.values():
            parked.clear()
        self._parked.clear()


def runtime_for(parent: Any) -> AgentRuntimeOwner | None:
    """One real owner retained by the editor/app top-level parent until destruction."""
    if not callable(getattr(parent, "Bind", None)):
        return None
    import wx

    owner = getattr(parent, "_quill_agent_runtime_owner", None)
    if owner is None:
        owner = AgentRuntimeOwner(wx.CallAfter)
        parent._quill_agent_runtime_owner = owner

        def destroyed(event: Any) -> None:
            if event.GetEventObject() is parent:
                owner.close()
            event.Skip()

        parent.Bind(wx.EVT_WINDOW_DESTROY, destroyed)
    return owner
