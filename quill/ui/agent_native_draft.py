"""The single live native task composer: one revision and owner-bound ingress.

No duplicate text buffer, alternate writer, dock, or provider action is kept
here. A receipt is an ephemeral snapshot for an existing user Send/Steer.
"""

from __future__ import annotations

from dataclasses import dataclass
from threading import get_ident
from typing import Any

import wx

from quill.ui.surface_lifetime import window_is_going

DRAFT_CHANGED = "The instruction or its owner changed. Your draft was kept; review and send again."


class TaskDraftControl(wx.TextCtrl):
    """The same native multiline prompt, with a revision for all direct writes."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.draft_revision = 0
        super().__init__(*args, **kwargs)
        self.Bind(wx.EVT_TEXT, self._text_changed)

    def _bump(self) -> None:
        self.draft_revision += 1

    def _text_changed(self, event: Any) -> None:
        self._bump()
        event.Skip()

    # ChangeValue intentionally emits no EVT_TEXT. Capture its revision as
    # well as the native selection/caret setters used by local command paths.
    def ChangeValue(self, value: str) -> None:
        self._bump()
        super().ChangeValue(value)

    def SetValue(self, value: str) -> None:
        self._bump()
        super().SetValue(value)

    def SetSelection(self, start: int, end: int) -> None:
        self._bump()
        super().SetSelection(start, end)

    def SetInsertionPoint(self, position: int) -> None:
        self._bump()
        super().SetInsertionPoint(position)

    def SetInsertionPointEnd(self) -> None:
        self._bump()
        super().SetInsertionPointEnd()

    def SelectAll(self) -> None:
        self._bump()
        super().SelectAll()

    def Clear(self) -> None:
        self._bump()
        super().Clear()

    def WriteText(self, text: str) -> None:
        self._bump()
        super().WriteText(text)

    def Replace(self, start: int, end: int, text: str) -> None:
        self._bump()
        super().Replace(start, end, text)

    def AppendText(self, text: str) -> None:
        self._bump()
        super().AppendText(text)

    def Remove(self, start: int, end: int) -> None:
        self._bump()
        super().Remove(start, end)


@dataclass(frozen=True, slots=True)
class DraftReceipt:
    lease: object
    revision: int
    consumed: int
    text: str
    selection: tuple[int, int]
    caret: int


class NativeDraftLease:
    """One owner and existing control, never a second source of draft text."""

    def __init__(self, window: Any) -> None:
        self._thread = get_ident()
        self._window = window
        self._control = window.instruction
        self._model = window._model
        self._session = self._model.session.id
        self._identity = object()
        self._owner: Any = None
        self._local_owner: Any = None
        self._local_submit: Any = None
        self._consumed = 0
        self._sending = False
        self._closed = False

    def bind_owner(self, owner: Any, session_id: str) -> None:
        """Bind once to the registered owner, never to a subsequently active task."""
        if (
            self._closed
            or self._thread != get_ident()
            or self._session != session_id
            or self._window._runtime_owner is not owner
            or self._window._runtime_key != session_id
            or (self._owner is not None and self._owner is not owner)
        ):
            raise ValueError("This composer belongs to a different task owner.")
        self._owner = owner

    def bind_local_scheduler(self, owner: Any, submit: Any) -> None:
        """Keep the explicitly injected scheduler path local and exact."""
        if owner is not None and not callable(submit):
            raise ValueError("A registered task must use its own draft lease.")
        self._local_owner, self._local_submit = owner, submit

    def current(self) -> bool:
        if self._closed or get_ident() != self._thread:
            return False
        try:
            window, control = self._window, self._control
            if not (
                not window_is_going(window)
                and not window_is_going(control)
                and window.instruction is control
                and window._model is self._model
                and window._draft_lease is self
                and self._model.session.id == self._session
            ):
                return False
            key = getattr(window, "_runtime_key", "")
            owner = getattr(window, "_runtime_owner", None)
            if self._owner is None:
                # An explicitly injected scheduler has no registered task.
                return bool(
                    not key
                    and owner is self._local_owner
                    and (
                        self._local_submit is None
                        or getattr(window._hooks, "submit", None) is self._local_submit
                    )
                )
            return bool(
                owner is self._owner
                and key == self._session
                and owner.owns_draft(key, self._model, self)
            )
        except (AttributeError, RuntimeError):
            return False

    def capture(self) -> DraftReceipt | None:
        if not self.current():
            return None
        try:
            control = self._control
            return DraftReceipt(
                self._identity,
                control.draft_revision,
                self._consumed,
                control.GetValue(),
                tuple(control.GetSelection()),
                control.GetInsertionPoint(),
            )
        except (AttributeError, RuntimeError):
            return None

    def unchanged(self, receipt: DraftReceipt) -> bool:
        return self.capture() == receipt

    def _writable(self, receipt: DraftReceipt) -> bool:
        try:
            return bool(
                self.unchanged(receipt) and self._control.IsEditable() and self._control.IsEnabled()
            )
        except (AttributeError, RuntimeError):
            return False

    def consume(self, receipt: DraftReceipt) -> bool:
        """Clear only the exact reviewed draft, once, from the original widget."""
        if not self._writable(receipt):
            return False
        self._consumed += 1
        self._control.Clear()
        return True

    def restore_if_empty(self, text: str, *, prior: DraftReceipt | None = None) -> bool:
        current = self.capture()
        if current is None or not self._writable(current):
            return False
        if current.text if prior is not None else current.text.strip():
            return False
        control = self._control
        if prior is None:
            control.SetValue(text)
            control.SetInsertionPointEnd()
        else:
            control.ChangeValue(text)
            control.SetInsertionPoint(prior.caret)
            control.SetSelection(*prior.selection)
        return True

    def begin_send(self) -> bool:
        if self._sending or not self.current():
            return False
        self._sending = True
        return True

    def end_send(self) -> None:
        self._sending = False

    def close(self) -> None:
        self._closed = True
        self._window = self._control = self._model = self._owner = None
        self._local_owner = self._local_submit = None


def draft_lease(window: Any) -> NativeDraftLease | None:
    lease = getattr(window, "_draft_lease", None)
    return lease if isinstance(lease, NativeDraftLease) else None


def refuse_draft(window: Any) -> None:
    hooks = getattr(window, "_hooks", None)
    announce = getattr(hooks, "announce", None)
    if callable(announce):
        announce(DRAFT_CHANGED)
