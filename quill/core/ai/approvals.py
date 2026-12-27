"""Approvals for agent tool calls (codex.md 5.3) -- wx-free.

Every engine ends in the same place when a tool call needs the person's
say-so: the Copilot permission callback, a Codex approval request, and the
broker's "ask" all reach one :class:`Approver`. The UI implements it once
(the approval dialog, through ``_show_modal_dialog``: Allow once, Allow for
this task, Don't allow; Enter is once, Escape is don't); tests implement it
with a lambda.

Three pieces live here:

- :class:`Approver` -- the protocol: ``ask(tool, summary)`` answers
  :class:`ApprovalChoice` ``ONCE``, ``TASK`` or ``DENY``.
- :class:`ApprovalGate` -- the per-task policy over an approver. Reads inside
  the app's own scope are allowed without a question; writes, recordings,
  sends, deletions and scheduling ask every time unless the person chose
  "for this task". :meth:`ApprovalGate.begin_task` and
  :meth:`ApprovalGate.end_task` clear every task grant, so nothing carries
  over between tasks.
- :class:`UiThreadBridge` / :class:`UiApprovalBridge` -- the threading
  helper. A tool handler runs on a worker thread; the question must be asked
  on the UI thread. The bridge posts the question with the UI's ``post``
  (``wx.CallAfter`` in the app) and waits on a future; :meth:`cancel`
  unblocks every waiter, answering ``DENY``, so Stop never hangs behind an
  open dialog.

:class:`ApprovingEditorHost` routes the editor gateway's own ``confirm`` (the
broker's "ask" for editor tools) through the gate, so an editor tool is asked
about once, by the same dialog, with the same task grants.
"""

from __future__ import annotations

import threading
import time
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import Future
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Any, Protocol, TypeVar, runtime_checkable

from quill.core.ai.approval_evidence import ApprovalBoundary, ApprovalEvidence, evidence_for
from quill.core.ai.permission_rules import ACTION_TOOL, Effect, Rule, evaluate, tighten
from quill.core.ai.permissions import PermissionCategory, PermissionResult

if TYPE_CHECKING:
    from quill.core.ai.family_tools import FamilyTool

__all__ = [
    "ApprovalChoice",
    "Approver",
    "UserInputAnswer",
    "ApprovalRequest",
    "ApprovalEvidence",
    "ApprovalBoundary",
    "ApprovalGate",
    "TaskGrant",
    "ApprovingEditorHost",
    "UiThreadBridge",
    "UiApprovalBridge",
    "READ_CATEGORIES",
    "is_read_tool",
]

T = TypeVar("T")

#: Categories that only read. A tool in one of these, inside the app's own
#: scope, is allowed without a question (5.3); the broker can still deny it.
READ_CATEGORIES: frozenset[PermissionCategory] = frozenset({
    PermissionCategory.READ_SELECTION,
    PermissionCategory.READ_DOCUMENT,
    PermissionCategory.READ_WORKSPACE,
})


class ApprovalChoice(StrEnum):
    """The three answers the approval dialog offers."""

    ONCE = "once"
    TASK = "task"
    DENY = "deny"


@runtime_checkable
class Approver(Protocol):
    """Asks the person whether one tool call may run.

    ``summary`` is one plain sentence on what will happen ("Replace the whole
    document with the reviewed text."). Called on a worker thread; a UI
    implementation marshals through :class:`UiApprovalBridge`.
    """

    def ask(self, tool: FamilyTool, summary: str) -> ApprovalChoice: ...


@dataclass(frozen=True, slots=True)
class UserInputAnswer:
    """One user-provided answer, or a distinguishable cancellation."""

    answer: str
    was_freeform: bool


@dataclass(frozen=True, slots=True)
class TaskGrant:
    """One "Allow for this task": which tool, the step it was said about, and when."""

    tool_name: str
    #: The sentence the approval dialog showed when the person chose it.
    summary: str
    #: When it was granted, as seconds since the epoch.
    granted_at: float


def is_read_tool(tool: FamilyTool) -> bool:
    """True when the tool only reads."""
    return tool.category in READ_CATEGORIES


class ApprovalGate:
    """The per-task approval policy over an :class:`Approver`. Thread-safe.

    The gate also carries the *current* tool for the calling thread (set by
    the registry around a handler) so that a confirm raised deep inside the
    editor gateway is attributed to the right tool, and one-shot *passes*: a
    tool approved by an engine's own permission callback (Copilot asks before
    it calls) is not asked about a second time inside the handler.
    """

    def __init__(
        self,
        approver: Approver | None = None,
        *,
        app_scope: str = "",
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._approver = approver
        self._app_scope = app_scope
        self._clock = clock
        self._lock = threading.Lock()
        self._task_grants: dict[str, TaskGrant] = {}
        self._supervised = False
        #: ``() -> rules``: the person's ``tool`` rules for this project, and
        #: the organization's (#2616). A ``deny`` refuses the tool without a
        #: question; an ``ask`` asks every time, whatever was granted; the
        #: policy can only tighten. None means no rules apply.
        self.rules: Callable[[], Sequence[Rule]] | None = None
        self.policy_rules: Sequence[Rule] = ()
        # One-shot passes keyed by (tool name, engine call id).
        self._passes: Counter[tuple[str, str]] = Counter()
        self._local = threading.local()

    @property
    def app_scope(self) -> str:
        return self._app_scope

    def set_supervised(self, supervised: bool) -> None:
        """Set for the next turn; any prior broad grants must not carry into Guided."""
        with self._lock:
            self._supervised = supervised
            if supervised:
                self._task_grants.clear()

    @property
    def supervised(self) -> bool:
        with self._lock:
            return self._supervised

    def begin_task(self, approver: Approver | None = None) -> None:
        """Start a task: optionally swap the approver, and clear every grant."""
        with self._lock:
            if approver is not None:
                self._approver = approver
            self._task_grants.clear()
            self._passes.clear()

    def end_task(self) -> None:
        """End a task: nothing granted "for this task" survives it."""
        with self._lock:
            self._task_grants.clear()
            self._passes.clear()

    def revoke_task_grants(self) -> bool:
        """Ask First again, mid-task (#2578): drop every "for this task" grant.

        True when there was a grant to drop. One-shot passes are left alone:
        each is a single step the person has already allowed.
        """
        with self._lock:
            had = bool(self._task_grants)
            self._task_grants.clear()
        return had

    def granted_for_task(self, tool_name: str) -> bool:
        with self._lock:
            return tool_name in self._task_grants

    def grants(self) -> list[TaskGrant]:
        """What "Allow for this task" has granted so far, oldest first (#2540)."""
        with self._lock:
            return sorted(self._task_grants.values(), key=lambda g: g.granted_at)

    def revoke(self, tool_name: str) -> bool:
        """Take one grant back; the tool asks again from its next step (#2540).

        True when there was such a grant. A step already running is not
        stopped, and a one-shot pass for a step already allowed is left alone.
        """
        with self._lock:
            return self._task_grants.pop(tool_name, None) is not None

    def rule_effect(self, tool: FamilyTool) -> Effect | None:
        """What the permission rules say about *tool*: deny, ask, or None for nothing."""
        person: Effect | None = None
        source = self.rules
        if source is not None:
            try:
                found = evaluate(source(), ACTION_TOOL, tool.name)
            except Exception:  # noqa: BLE001 - unreadable rules ask, never allow
                return Effect.ASK
            person = found.effect if found.rule is not None else None
        policy = evaluate(self.policy_rules, ACTION_TOOL, tool.name)
        if policy.rule is not None:
            return tighten(person or Effect.ALLOW, policy.effect) if person else policy.effect
        if person is Effect.ALLOW:
            return None  # a tool rule never allows; the parser refuses one
        return person

    # -- the current tool (per thread) ---------------------------------------

    def set_current(self, tool: FamilyTool | None, call_id: str = "") -> None:
        self._local.tool = tool
        self._local.call_id = call_id

    def current(self) -> FamilyTool | None:
        return getattr(self._local, "tool", None)

    def current_call_id(self) -> str:
        return str(getattr(self._local, "call_id", ""))

    # -- deciding -----------------------------------------------------------

    def allowed_without_asking(self, tool: FamilyTool, call_id: str | None = None) -> bool:
        """Reads in scope, a task grant, or an unspent pass for this call."""
        if self.rule_effect(tool) is not None:
            return False  # a rule says ask or deny: nothing granted skips it
        if is_read_tool(tool) and self._in_scope(tool):
            return True
        key = (tool.name, self.current_call_id() if call_id is None else call_id)
        with self._lock:
            if not self._supervised and tool.name in self._task_grants:
                return True
            if self._passes[key] > 0:
                self._passes[key] -= 1
                return True
        return False

    def check(
        self,
        tool: FamilyTool,
        summary: str,
        call_id: str | None = None,
        *,
        broker_result: PermissionResult | None = None,
    ) -> bool:
        """Decide one call: refused by a rule, allowed outright, or ask the approver."""
        effect = self.rule_effect(tool)
        if effect is Effect.DENY:
            return False  # the person's rules, or the organization's: never asked
        if effect is None and self.allowed_without_asking(tool, call_id):
            return True
        if effect is Effect.ASK and self._spend_pass(tool, call_id):
            return True  # this very step was already asked about, and allowed
        return self._ask(tool, summary, broker_result=broker_result, rule_effect=effect)

    def _spend_pass(self, tool: FamilyTool, call_id: str | None) -> bool:
        key = (tool.name, self.current_call_id() if call_id is None else call_id)
        with self._lock:
            if self._passes[key] > 0:
                self._passes[key] -= 1
                return True
        return False

    def authorize_ahead(
        self,
        tool: FamilyTool,
        summary: str,
        call_id: str = "",
        *,
        broker_result: PermissionResult | None = None,
    ) -> bool:
        """Approve a call before the engine makes it, leaving one pass.

        Used by an engine whose own permission callback runs before the tool
        handler (Copilot's ``custom-tool`` request). A yes leaves a single pass
        so the handler's own confirm does not ask again.
        """
        effect = self.rule_effect(tool)
        if effect is Effect.DENY:
            return False
        if effect is None:
            if is_read_tool(tool) and self._in_scope(tool):
                return True
            with self._lock:
                if not self._supervised and tool.name in self._task_grants:
                    return True
        if not self._ask(tool, summary, broker_result=broker_result, rule_effect=effect):
            return False
        with self._lock:
            self._passes[(tool.name, call_id)] += 1
        return True

    def _ask(
        self,
        tool: FamilyTool,
        summary: str,
        *,
        broker_result: PermissionResult | None,
        rule_effect: Effect | None,
    ) -> bool:
        approver = self._approver
        if approver is None:
            return False  # no one to ask means no
        # Only the production bridge receives new snapshot metadata. The
        # established two-argument protocol (including subclasses overriding
        # ask) must continue to behave exactly as before.
        if type(approver) is UiApprovalBridge:
            choice = approver.ask_with_evidence(tool, summary, broker_result, rule_effect)
        else:
            choice = approver.ask(tool, summary)
        if choice is ApprovalChoice.TASK:
            with self._lock:
                if self._supervised:
                    return False  # a broader/forged choice is not an explicit Allow once
                self._task_grants[tool.name] = TaskGrant(tool.name, summary, self._clock())
            return True
        return choice is ApprovalChoice.ONCE

    def _in_scope(self, tool: FamilyTool) -> bool:
        return not self._app_scope or tool.app == self._app_scope


class ApprovingEditorHost:
    """An ``EditorHost`` whose ``confirm`` goes through the gate.

    Every other attribute is the wrapped host's, so the gateway's optional
    ``getattr`` probes behave exactly as before. A confirm raised while no
    family tool is current (the gateway used outside an agent task) falls
    back to the wrapped host's own confirm.
    """

    def __init__(self, host: Any, gate: ApprovalGate) -> None:
        self._wrapped = host
        self._gate = gate

    def __getattr__(self, name: str) -> Any:
        return getattr(self._wrapped, name)

    def confirm(self, message: str) -> bool:
        tool = self._gate.current()
        if tool is None:
            return bool(self._wrapped.confirm(message))
        return self._gate.check(tool, message)


@dataclass
class ApprovalRequest:
    """One question waiting on the UI: what to show, and how to answer."""

    tool: FamilyTool
    summary: str
    _future: Future[ApprovalChoice] = field(default_factory=Future, repr=False)
    _evidence: ApprovalEvidence = field(default_factory=ApprovalEvidence, repr=False)

    @property
    def evidence(self) -> ApprovalEvidence:
        return self._evidence

    def answer(self, choice: ApprovalChoice) -> None:
        """Answer from the UI thread. A second answer is ignored.

        Only a real :class:`ApprovalChoice` approves. Anything else -- a string
        that happens to read "task", a message forwarded from another AI
        (#2537) -- is the answer nobody gave, which is ``DENY``.
        """
        if not isinstance(choice, ApprovalChoice):
            choice = ApprovalChoice.DENY
        if not self._future.done():
            self._future.set_result(choice)

    @property
    def answered(self) -> bool:
        return self._future.done()


class UiThreadBridge:
    """Run a callable on the UI thread from a worker thread, and wait.

    ``post`` schedules a zero-argument callable on the UI thread
    (``wx.CallAfter``). :meth:`call` blocks the worker until the callable has
    run, then returns its value; :meth:`cancel` releases every waiter with its
    default, so a closing window or Stop never strands a worker. The UI side
    uses this for anything the gateway's host must do on the UI thread, such
    as showing a diff review.
    """

    def __init__(self, post: Callable[[Callable[[], None]], None]) -> None:
        self._post = post
        self._lock = threading.Lock()
        self._pending: list[tuple[Future[Any], Any]] = []
        self._cancelled = False

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def reset(self) -> None:
        """Accept calls again after a cancel (a new task)."""
        with self._lock:
            self._cancelled = False

    def call(self, fn: Callable[[], T], *, default: T) -> T:
        future: Future[Any] = Future()
        with self._lock:
            if self._cancelled:
                return default
            self._pending.append((future, default))

        def _on_ui() -> None:
            if future.done():
                return
            try:
                future.set_result(fn())
            except BaseException as exc:  # noqa: BLE001 - handed back to the worker
                future.set_exception(exc)

        try:
            self._post(_on_ui)
            result: T = future.result()
            return result
        finally:
            with self._lock:
                self._pending = [p for p in self._pending if p[0] is not future]

    def call_with_answer(self, present: Callable[[Future[T]], None], *, default: T) -> T:
        """Post ``present(future)``; the UI answers later by resolving the future.

        For a modeless question: the UI shows it and calls
        ``future.set_result`` whenever the person answers.
        """
        future: Future[Any] = Future()
        with self._lock:
            if self._cancelled:
                return default
            self._pending.append((future, default))

        def _on_ui() -> None:
            if future.done():
                return  # Stop answered it while this was queued: it never opens (#2622)
            try:
                present(future)
            except BaseException:  # noqa: BLE001 - a broken dialog answers the default
                if not future.done():
                    future.set_result(default)
                raise

        try:
            self._post(_on_ui)
            result: T = future.result()
            return result
        finally:
            with self._lock:
                self._pending = [p for p in self._pending if p[0] is not future]

    def cancel(self) -> None:
        """Release every waiter with its default and refuse new calls."""
        with self._lock:
            self._cancelled = True
            pending = list(self._pending)
        for future, default in pending:
            if not future.done():
                future.set_result(default)


class UiApprovalBridge:
    """An :class:`Approver` that asks on the UI thread and waits.

    ``present`` runs on the UI thread with an :class:`ApprovalRequest`; the
    dialog calls ``request.answer(choice)``. :meth:`cancel` answers every
    open question ``DENY``.
    """

    def __init__(
        self,
        post: Callable[[Callable[[], None]], None],
        present: Callable[[ApprovalRequest], None],
        present_user_input: (
            Callable[[str, tuple[str, ...], bool], UserInputAnswer | None] | None
        ) = None,
        present_user_input_deferred: (
            Callable[[str, tuple[str, ...], bool, Future[UserInputAnswer | None]], None] | None
        ) = None,
    ) -> None:
        self._bridge = UiThreadBridge(post)
        self._present = present
        self._present_user_input = present_user_input
        self._present_user_input_deferred = present_user_input_deferred

    @property
    def thread_bridge(self) -> UiThreadBridge:
        return self._bridge

    def ask(self, tool: FamilyTool, summary: str) -> ApprovalChoice:
        return self._ask(tool, summary)

    def ask_with_evidence(
        self,
        tool: FamilyTool,
        summary: str,
        broker_result: PermissionResult | None,
        rule_effect: Effect | None,
    ) -> ApprovalChoice:
        """Receive the gate's observed result without changing any answer rules."""
        return self._ask(
            tool, summary, broker_result=broker_result, rule_effect=rule_effect, rule_checked=True
        )

    def _ask(
        self,
        tool: FamilyTool,
        summary: str,
        *,
        broker_result: PermissionResult | None = None,
        rule_effect: Effect | None = None,
        rule_checked: bool = False,
    ) -> ApprovalChoice:
        def _present(future: Future[ApprovalChoice]) -> None:
            # Each actual waiting Future has its own opaque identity. No raw
            # call arguments, external call IDs, or reusable grants attached.
            evidence = evidence_for(
                tool,
                broker_result,
                rule_effect,
                rule_checked=rule_checked,
                read_category=is_read_tool(tool),
            )
            request = ApprovalRequest(
                tool=tool, summary=summary, _future=future, _evidence=evidence
            )
            self._present(request)

        return self._bridge.call_with_answer(_present, default=ApprovalChoice.DENY)

    def ask_user(
        self, question: str, choices: Sequence[str], allow_freeform: bool
    ) -> UserInputAnswer | None:
        """Ask an agent's question on the UI thread; ``None`` means cancelled."""
        deferred = self._present_user_input_deferred
        if deferred is not None:

            def present(future: Future[UserInputAnswer | None]) -> None:
                deferred(question, tuple(choices), allow_freeform, future)

            return self._bridge.call_with_answer(present, default=None)
        present_user_input = self._present_user_input
        if present_user_input is None:
            raise RuntimeError("This task has no accessible user-input dialog.")
        return self._bridge.call(
            lambda: present_user_input(question, tuple(choices), allow_freeform),
            default=None,
        )

    def cancel(self) -> None:
        self._bridge.cancel()

    def reset(self) -> None:
        self._bridge.reset()
