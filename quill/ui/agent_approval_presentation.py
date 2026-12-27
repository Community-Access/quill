"""Exact logical approval owner and its current native presentation parent.

The actual task frame is still the only visual parent. This receipt does not
create an editor dock, open a modal, answer a different question or grant any
permission. The existing ApprovalRequest and pending ledger retain authority.
"""

from __future__ import annotations

from concurrent.futures import Future, InvalidStateError
from threading import get_ident
from typing import Any

import wx

from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest
from quill.core.ai.conversation_model import RecordKind, RecordState
from quill.ui.agent_guided_host import guided_selected
from quill.ui.conversation_read_privacy import ReadReviewScope
from quill.ui.external_change_timer import modal_window_open


def deny_pending_future(future: Future[ApprovalChoice] | None) -> None:
    """Release exactly an original pending waiter, never a replacement future."""
    if isinstance(future, Future) and not future.done():
        try:
            future.set_result(ApprovalChoice.DENY)
        except InvalidStateError:
            pass


class ApprovalPresentationLease:
    """One already registered task, one unresolved request and one native parent."""

    def __init__(
        self, task: Any, request: ApprovalRequest, item: Any, future: Future[ApprovalChoice]
    ) -> None:
        self.task = task
        self.parent = task  # no alternate visual host is installed
        self._thread = get_ident()
        self._app_parent = task.GetParent()
        self._owner = task._runtime_owner
        self._key = task._runtime_key
        self._model = task._model
        self._queue = task.pending
        self._item = item
        self._request = request
        self._summary = request.summary
        self._tool = request.tool
        self._evidence = request.evidence
        self._future = future
        self._record_id = task._pending_model_ids[item.id]
        self._record = self._model.record(self._record_id)
        self._explicit = getattr(task, "_explicit_presenting", None)
        self._guided = guided_selected(task)
        self._privacy = ReadReviewScope(task)
        self._launcher = self._owned_focus()

    @classmethod
    def capture(
        cls, task: Any, request: ApprovalRequest, item: Any, future: Future[ApprovalChoice]
    ) -> ApprovalPresentationLease | None:
        try:
            lease = cls(task, request, item, future)
            if lease.identity_current():
                return lease
            lease.close()
        except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
            pass
        return None

    def identity_current(self) -> bool:
        """Exact logical request and original registered owner, not a screen label."""
        try:
            task = self.task
            return bool(
                get_ident() == self._thread
                and task
                and not task.IsBeingDeleted()
                and task.IsShown()
                and task.GetParent() is self._app_parent
                and getattr(self._app_parent, "_quill_agent_runtime_owner", None) is self._owner
                and task._runtime_owner is self._owner
                and task._runtime_key == self._key == self._model.session.id
                and task._model is self._model
                and self._owner.host.owns_registered_model(self._key, self._model)
                and task._running
                and task.pending is self._queue
                and task._pending_requests.get(id(self._request)) is self._item
                and self._item.waiting
                and any(item is self._item for item in self._queue.waiting())
                and task._pending_model_ids.get(self._item.id) == self._record_id
                and self._model.record(self._record_id) is self._record
                and self._record.kind is RecordKind.APPROVAL
                and self._record.state is RecordState.PENDING
                and self._request.summary == self._summary
                and self._request.tool is self._tool
                and self._request.evidence is self._evidence
                and self._request._future is self._future
                and not self._future.done()
                and getattr(task, "_explicit_presenting", None) is self._explicit
                and (self._explicit is None or self._explicit is self._item)
            )
        except (AttributeError, KeyError, RuntimeError, TypeError, ValueError):
            return False

    def policy_current(self) -> bool:
        try:
            return bool(
                self._privacy.valid
                and not self._privacy.protected
                and guided_selected(self.task) == self._guided
                and not modal_window_open(self.parent)
            )
        except (AttributeError, RuntimeError, TypeError, ValueError):
            return False

    def _owned_focus(self) -> Any:
        try:
            focus = wx.Window.FindFocus()
            return focus if focus and self.parent.IsDescendant(focus) else None
        except (AttributeError, RuntimeError):
            return None

    def restore_focus(self) -> None:
        """Return only to the original live child, without raising another window."""
        try:
            launcher = self._launcher
            if (
                self.identity_current()
                and self.policy_current()
                and self.parent.IsActive()
                and launcher
                and self.parent.IsDescendant(launcher)
                and launcher.IsShownOnScreen()
                and launcher.IsEnabled()
            ):
                focus = wx.Window.FindFocus()
                if focus is not launcher and (focus is None or self.parent.IsDescendant(focus)):
                    launcher.SetFocus()
        except (AttributeError, RuntimeError):
            pass

    def deny_original(self) -> None:
        """Release only the captured old waiter, never an aliased/new request future."""
        deny_pending_future(self._future)

    def close(self) -> None:
        self._privacy.close()
