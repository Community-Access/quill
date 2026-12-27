"""The approval contract for agent tasks, and the dialog that asks (#2541, codex.md 5.3).

A screen-reader user presses Enter to read. A step that changes a document,
runs a command or writes files must never happen from that habit, and it must
never happen because a question was closed or left waiting. Every dialog that
asks an agent task's question -- Allow This Step?, Run This Command? and Review
Changes -- keeps the same four rules, and
``tests/unit/ui/test_approval_dialog_contract.py`` holds each of them to it:

1. **Enter in a read-only field never answers.** Focus opens on the read-only
   sentence that says what will happen. Enter there presses nothing: it says
   where to go ("Tab to Allow once or Don't allow. Escape answers later.").
   An answer is given only on its own button (:func:`guard_read_only_enter`).
2. **Escape means answer later.** Escape, the window's close box and the Answer
   later button all leave the question open: nothing is allowed and nothing is
   refused. The task waits, its status line says so, and **Answer Question** in
   the task window asks again. Stop, or closing the task window, answers every
   waiting question Don't allow.
3. **Waiting never approves, and the default is never the dangerous answer.**
   No answer is taken on a timer; the default button is Don't allow (or, in
   Review Changes, nothing at all), never an Allow.
4. **Every answer has its own key.** Each answer button carries an access key,
   so no answer depends on arrowing or on Enter.

There is no secret field in any of these dialogs, so the family rule that
Shift+Enter in a secret field never sends has nothing to guard here; the
contract test asserts that absence, so one added later fails until it is.

Shared by QUILL and QUILL Lite: both open these same dialogs from the shared
task windows.

Idea informed by Kelly Ford's The Chat Place ("Permissions and questions";
MIT) and Blind Pilot (serrebidev, MIT: closing never allows). Re-implemented;
no code copied.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Future
from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai.activity_stream import PendingItem
from quill.core.ai.approvals import ApprovalChoice, ApprovalRequest
from quill.core.ai.parked_presentations import ParkedPresentation, ParkedPresentations
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_approval_presentation import ApprovalPresentationLease, deny_pending_future
from quill.ui.agent_presenting_output import REVIEW_HELD
from quill.ui.conversation_read_privacy import owner_protected
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

__all__ = [
    "LATER",
    "AgentApprovalsMixin",
    "ApprovalDialog",
    "ask_approval",
    "guard_read_only_enter",
    "is_read_only_field",
]

_PAD = 8

#: The answer that is no answer: the question stays open (rule 2).
LATER = "later"

_ENTER_KEYS = (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER)


def is_read_only_field(window: Any) -> bool:
    """Whether *window* is a text field the person can read but not change."""
    return isinstance(window, wx.TextCtrl) and not window.IsEditable()


def guard_read_only_enter(
    dialog: Any, hint: str, announce: Callable[[str], None] | None = None
) -> None:
    """Rule 1: Enter (with or without Shift or Ctrl) in a read-only field says *hint*.

    The key is consumed, so wx never passes it to the default button. Bound on
    the dialog's ``EVT_CHAR_HOOK``, which every key reaches before any control.
    """
    say = announce or (lambda _text: None)

    def _on_char_hook(event: Any) -> None:
        if event.GetKeyCode() in _ENTER_KEYS and is_read_only_field(event.GetEventObject()):
            say(hint)
            return  # not skipped: nothing is pressed
        event.Skip()

    dialog.Bind(wx.EVT_CHAR_HOOK, _on_char_hook)


class ApprovalDialog(wx.Dialog):
    """One step, one sentence, and four answers each on its own button."""

    def __init__(
        self,
        parent: Any,
        summary: str,
        announce: Callable[[str], None] | None = None,
        *,
        logical_owner: Any = None,
    ) -> None:
        super().__init__(parent, title="Allow This Step?")  # words.APPROVAL_TITLE
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        label = wx.StaticText(self, label="What will happen")
        # Single-line and read-only: the reader says the sentence as focus lands
        # here. Enter here answers nothing (rule 1).
        self.summary = wx.TextCtrl(self, value=summary, style=wx.TE_READONLY)
        set_accessible_name(self.summary, "What will happen")
        self.summary.SetHelpText(
            "What the task wants to do next, in one sentence. Enter here answers "
            "nothing: Tab to the answer you want. Escape leaves the question for later."
        )
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.summary, 0, wx.EXPAND | wx.ALL, _PAD)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer(1)
        self.once = wx.Button(self, wx.ID_OK, "Allow &once")
        self.once.SetHelpText("Lets this one step happen. The next step asks again.")
        self.task = wx.Button(self, wx.ID_YES, "Allow for this &task")
        self.task.SetHelpText(
            "Lets steps like this one happen until this task ends, without asking "
            "again. The next task asks afresh."
        )
        self.task.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_YES))
        from quill.ui.agent_guided_host import guided_selected

        owner = parent if logical_owner is None else logical_owner
        if guided_selected(owner):
            self.task.Disable()
        self.deny = wx.Button(self, wx.ID_NO, "&Don't allow")
        self.deny.SetHelpText("Stops this step. The task carries on without it, or ends.")
        self.deny.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_NO))
        self.later = wx.Button(self, wx.ID_CANCEL, "Answer &later")
        self.later.SetHelpText(
            "Closes this question without answering it. Nothing is allowed or "
            "refused; the task waits, and Answer Question in the task window asks "
            "again. Escape does the same."
        )
        for button in (self.once, self.task, self.deny, self.later):
            row.Add(button, 0, wx.LEFT, _PAD)
        sizer.Add(row, 0, wx.EXPAND | wx.ALL, _PAD)
        self.deny.SetDefault()  # rule 3: the default is never an Allow
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Allow &once",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Answer &later",
        )
        guard_read_only_enter(self, words.APPROVAL_ENTER_HINT, announce)
        self.SetInitialSize(dip_size(self, 640, 160))
        self.Centre()
        self.summary.SetFocus()


def ask_approval(parent: Any, summary: str, *, logical_owner: Any = None) -> ApprovalChoice | str:
    """Show the native dialog; supervision belongs to the task, not the visual parent."""
    from quill.ui.agent_guided_host import guided_selected

    owner = parent if logical_owner is None else logical_owner
    guided = guided_selected(owner)
    dialog = ApprovalDialog(parent, summary, getattr(owner, "announce", None), logical_owner=owner)
    try:
        result = show_modal_dialog(dialog, words.APPROVAL_TITLE)
    finally:
        dialog.Destroy()
    if result == wx.ID_OK:
        return ApprovalChoice.ONCE
    if result == wx.ID_YES:
        return ApprovalChoice.DENY if guided or guided_selected(owner) else ApprovalChoice.TASK
    if result == wx.ID_NO:
        return ApprovalChoice.DENY
    return LATER  # Escape, the close box, Answer later: no answer at all


class AgentApprovalsMixin:
    """The task window's side of the contract: asking, and keeping a question for later."""

    _hooks: Any
    _running: bool
    answer_button: Any

    def announce(self, text: str) -> None:
        """Say *text* through the editor's announcement service (spoken and brailled)."""
        self._hooks.announce(text)

    def _present(self, request: ApprovalRequest) -> None:
        """On the UI thread: ask, and answer the waiting worker unless it is kept for later."""
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        registered = bool(getattr(self, "_runtime_key", ""))
        future = self.__dict__.get("_pending_request_futures", {}).get(id(request))
        if registered and (
            not isinstance(future, Future) or getattr(request, "_future", None) is not future
        ):
            # The original row's waiter must not be confused with a replacement
            # future, even while it was parked before opening the modal.
            deny_pending_future(future)
            return
        if request.answered:
            return  # Stop answered it first: it never opens (#2622)
        if not AgentRuntimeMixin._task_authorized(self, announce=False):
            request.answer(ApprovalChoice.DENY)
            return
        item = self.__dict__.get("_pending_requests", {}).get(id(request))
        done = future.done if registered else lambda: request.answered
        if self and not self._can_present_now(item):
            self._notify_needs_you()  # type: ignore[attr-defined]
            self._park(lambda: self._present(request), item=item, done=done)
            return
        choice: Any = ApprovalChoice.DENY
        lease = (
            ApprovalPresentationLease.capture(self, request, item, future) if registered else None
        )
        # A registered execution path must never fall back to unowned approval.
        if registered and lease is None:
            deny_pending_future(future)
            return
        stale = False
        try:
            if self:
                self._notify_needs_you()  # type: ignore[attr-defined]
                from quill.ui import agent_window

                if lease is None:
                    # Preserve explicitly injected/legacy native scheduler behavior.
                    choice = agent_window.ask_approval(self, request.summary)
                elif not lease.identity_current():
                    stale = True
                elif not lease.policy_current():
                    choice = LATER
                else:
                    choice = agent_window.ask_approval(
                        lease.parent, request.summary, logical_owner=lease.task
                    )
                    if not lease.identity_current():
                        stale = True
                    elif not lease.policy_current():
                        choice = LATER
                    else:
                        from quill.ui.agent_guided_host import guided_selected

                        if choice is ApprovalChoice.TASK and guided_selected(lease.task):
                            choice = ApprovalChoice.DENY
                        lease.restore_focus()
        finally:
            if lease is not None:
                if stale or not lease.identity_current():
                    lease.deny_original()
                    stale = True
                elif not lease.policy_current():
                    choice = LATER
                lease.close()
            if not stale:
                if not AgentRuntimeMixin._task_authorized(self, announce=False):
                    choice = ApprovalChoice.DENY
                if choice == LATER and self and self._running:
                    self._park(lambda: self._present(request), item=item, done=done)
                else:
                    request.answer(ApprovalChoice.DENY if choice == LATER else choice)
                    self._notice_answered()  # type: ignore[attr-defined]
        if not stale and choice is ApprovalChoice.TASK and self:
            # A broader mode names its scope and stays in sight all turn (#2578).
            self._granted = True
            self._write(words.task_grant_note(request.summary))  # type: ignore[attr-defined]
            self._set_status(words.WORKING)  # type: ignore[attr-defined]

    def _can_present_now(self, item: PendingItem | None = None) -> bool:
        # Legacy/custom schedulers retain their existing synchronous contract.
        # Actual app-owned tasks park while another window/app owns focus.
        if owner_protected(self):
            return False  # never authorize from a masked executable request
        if not getattr(self, "_runtime_key", ""):
            return True
        explicit = getattr(self, "_explicit_presenting", None)
        if explicit is not None:
            return item is not None and item is explicit
        return bool(self and self.IsShown() and self.IsActive())  # type: ignore[attr-defined]

    def _park(
        self,
        ask_again: Callable[[], None],
        *,
        item: PendingItem | None = None,
        done: Callable[[], bool] = lambda: False,
        announce_kept: bool = True,
    ) -> None:
        """Keep the actual request for later; no approval or denial is synthesized."""
        self._parked.park(ParkedPresentation(item, ask_again, done))
        self.answer_button.Enable(bool(self._parked))
        self._set_status(words.QUESTION_WAITING_STATUS)  # type: ignore[attr-defined]
        say = (
            getattr(self, "_say_in_front", self.announce)
            if getattr(self, "_runtime_key", "")
            else self.announce
        )
        if announce_kept:
            say(words.QUESTION_KEPT)

    def _answer_parked(self, item: PendingItem | None = None) -> bool:
        if owner_protected(self) and self._parked:
            self.announce(REVIEW_HELD)
            return True  # do not consume or replace the exact pending request
        entry = self._parked.take(item)
        self.answer_button.Enable(bool(self._parked))
        if entry is None:
            return False
        if self._running:
            self._set_status(words.WORKING)  # type: ignore[attr-defined]
        previous = getattr(self, "_explicit_presenting", None)
        self._explicit_presenting = entry.item
        try:
            if not entry.done():
                entry.ask()
        finally:
            self._explicit_presenting = previous
        return True

    def answer_question(self) -> None:
        """Answer Question: ask the oldest existing parked request again."""
        if not self._answer_parked():
            self.announce(words.NO_QUESTION_WAITING)

    def _forget_questions(self) -> None:
        """Stop or task completion has answered the actual bridge futures."""
        self._parked.clear()
        if self:
            self.answer_button.Disable()

    _parked: ParkedPresentations
    _granted: bool
