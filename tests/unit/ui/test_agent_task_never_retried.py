"""An agent task is never retried automatically (#2527, codex.md 10A.15, decision 15).

A task may already have carried out an approved step before it failed, and a
blind user cannot see that a silent second run doubled it. The engines each
have their own one-attempt test (``test_codex_engine``, ``test_copilot_tool_session``,
``test_project_engines``); these pin the rule one level up, where QUILL and
QUILL Lite both stand: the three task runners in the shared task windows.

Whatever way the engine's one run ends badly -- an error, a network failure, a
provider's limit, a decline, a crash in the worker -- the window starts no
second session, submits no second job, and says what happened exactly once.
"""

from __future__ import annotations

import ast
import importlib
import inspect
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.activity_log import ActivityLog  # noqa: E402
from quill.core.ai.harness import HarnessCapabilities, HarnessResult  # noqa: E402
from quill.core.ai.permissions import PermissionBroker  # noqa: E402


class _Session:
    def __init__(self, tools: Any, approver: Any, ending: Any) -> None:
        self.tools, self.approver, self.ending = tools, approver, ending
        self.runs = 0

    session_id = "fake"

    def run(self) -> HarnessResult:
        self.runs += 1
        self.tools.gate.begin_task(self.approver)
        try:
            if isinstance(self.ending, BaseException):
                raise self.ending
            return self.ending
        finally:
            self.tools.gate.end_task()

    def cancel(self) -> None: ...

    def send(self, _text: str) -> None: ...

    def end(self) -> None: ...


class _FailingHarness:
    """An engine whose one run ends the scripted way, and counts every start."""

    id = "copilot"
    display_name = "GitHub Copilot"

    def __init__(self, ending: Any) -> None:
        self.ending = ending
        self.sessions: list[_Session] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw) -> _Session:
        session = _Session(tools, approver, self.ending)
        self.sessions.append(session)
        return session


def _endings() -> list[Any]:
    from quill.core.ai.chatgpt_errors import ChatGptLimitError
    from quill.core.ai.copilot_chat_parts import CopilotSignInEnded
    from quill.core.ai.task_failures import TASK_NETWORK

    return [
        pytest.param(HarnessResult("error", error="The model is overloaded."), id="provider-error"),
        pytest.param(
            HarnessResult("error", error="Connection reset.", error_code=TASK_NETWORK),
            id="network",
        ),
        pytest.param(
            HarnessResult("error", error=str(CopilotSignInEnded("401"))), id="sign-in-ended"
        ),
        pytest.param(
            HarnessResult("error", error=str(ChatGptLimitError("Plan used."))), id="limit"
        ),
        pytest.param(
            HarnessResult("completed", "I'm sorry, but I can't help with that."), id="declined"
        ),
        pytest.param(RuntimeError("the worker itself broke"), id="worker-crash"),
    ]


def _document_window(tmp_path: Path, harness: Any, said: list[str], jobs: list[Any]) -> Any:
    from quill.core.ai.document_task import DocumentTaskRunner
    from quill.ui.agent_task_host import AgentTaskHost
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    frame = wx.Frame(None)
    editor = wx.TextCtrl(frame, value="Hello world.", style=wx.TE_MULTILINE)
    hooks = AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda approver, host: DocumentTaskRunner(
            harness=harness,
            host=host,
            approver=approver,
            broker=PermissionBroker(),
            activity=ActivityLog(tmp_path / "activity.json"),
        ),
        make_host=lambda bridge, note: AgentTaskHost(
            bridge,
            control=lambda: editor,
            parent=lambda: frame,
            note=note,
            run_command=lambda _c: None,
        ),
        submit=_inline(jobs),
    )
    window = AgentWindow(frame, hooks)
    window._test_owner = frame
    return window


def _app_window(tmp_path: Path, harness: Any, said: list[str], jobs: list[Any]) -> Any:
    from quill.core.ai.app_task import AppTaskRunner, AppTaskSpec
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    spec = AppTaskSpec(app="radio", agent_id="radio-find", title="Find and Record", instructions="")
    hooks = AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda approver, _ctx: AppTaskRunner(
            harness=harness, approver=approver, spec=spec, tools=lambda: []
        ),
        make_host=lambda _bridge, _note: None,
        title=spec.title,
        submit=_inline(jobs),
    )
    return AgentWindow(None, hooks)


def _project_window(tmp_path: Path, harness: Any, said: list[str], jobs: list[Any]) -> Any:
    from quill.core.ai.project import Project
    from quill.core.ai.project_task import ProjectTaskRunner
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    root = tmp_path / "proj"
    root.mkdir()
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda approver, ui: ProjectTaskRunner(
            harness=harness,
            approver=approver,
            project=Project(root),
            ui=ui,
            data_dir=tmp_path / "data",
        ),
        make_host=lambda _bridge, _note: None,
        project="proj",
        submit=_inline(jobs),
    )
    return ProjectTaskWindow(None, hooks)


def _inline(jobs: list[Any]) -> Any:
    def submit(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
        jobs.append(name)
        try:
            result = work()
        except BaseException as error:  # noqa: BLE001 - as the worker would
            on_failure(name, error)
        else:
            on_success(name, result)

    return submit


_WINDOWS = [
    pytest.param(_document_window, id="document-task"),
    pytest.param(_app_window, id="app-task"),
    pytest.param(_project_window, id="project-task"),
]


@pytest.mark.parametrize("build", _WINDOWS)
@pytest.mark.parametrize("ending", _endings())
def test_a_task_that_ends_badly_is_run_once_and_said_once(
    wx_session_app: Any, wx_call_after: Any, tmp_path: Path, build: Any, ending: Any
) -> None:
    wx_call_after()  # the worker's results land inline, as the UI thread would take them
    harness = _FailingHarness(ending)
    said: list[str] = []
    jobs: list[Any] = []
    window = build(tmp_path, harness, said, jobs)
    try:
        window.instruction.SetValue("Fix the headings.")
        window.send()

        assert len(harness.sessions) == 1 and harness.sessions[0].runs == 1
        assert len(jobs) == 1  # no second job was ever submitted
        assert len(said) == 1, said  # the outcome, once
        assert not window._running
        text = window.transcript.GetValue()
        assert text.count("Fix the headings.") == 1  # the instruction was not sent again
    finally:
        owner = getattr(window, "_test_owner", None)
        window.Destroy()
        if owner is not None:
            owner.Destroy()


#: Every module an agent task runs through, in both editors and the apps. None
#: may reach the Auto retry, a provider fallback or a model substitution.
_TASK_PATH = (
    "quill.ui.agent_window",
    "quill.ui.agent_task_send",
    "quill.ui.agent_native_draft",
    "quill.ui.agent_window_queue",
    "quill.ui.agent_window_plan",
    "quill.ui.agent_window_replies",
    "quill.ui.agent_runtime_owner",
    "quill.ui.agent_runtime_window",
    "quill.ui.project_restore_window",
    "quill.ui.agent_window_notices",
    "quill.ui.project_task_window",
    "quill.ui.project_task_commands",
    "quill.ui.hosted_ai_task_commands",
    "quill.ui.agent_task_host",
    "quill.ui.app_agent_task",
    "quill.core.ai.app_task",
    "quill.core.ai.document_task",
    "quill.core.ai.project_task",
    "quill.core.ai.family_tools",
    "quill.core.ai.task_failures",
    "quill.core.ai.harness.codex",
    "quill.core.ai.harness.native",
    "quill.core.ai.harness.loop_session",
    "quill.core.ai.harness.ollama_tools",
    "quill.ai_packs.copilot_tool_session",
    "quill.ai_packs.claude_tool_session",
)
_BANNED = {
    "_auto_retry",
    "confirm_auto_retry",
    "plan_fallback",
    "plan_substitution",
    "replacement_after",
    "wait_before_retry",
}


@pytest.mark.parametrize("name", _TASK_PATH)
def test_no_module_on_the_task_path_can_reach_a_retry_or_a_fallback(name: str) -> None:
    tree = ast.parse(inspect.getsource(importlib.import_module(name)))
    used = {
        node.attr if isinstance(node, ast.Attribute) else node.id
        for node in ast.walk(tree)
        if isinstance(node, (ast.Attribute, ast.Name))
    }
    imported = {
        alias.name.rsplit(".", 1)[-1]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert not (used | imported) & _BANNED, (name, (used | imported) & _BANNED)


def _calls_in(module: Any, method: str) -> set[str]:
    """Name each function allowed to invoke one actual task-entry operation."""
    tree = ast.parse(inspect.getsource(module))
    return {
        function.name
        for function in ast.walk(tree)
        if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
        for node in ast.walk(function)
        if isinstance(node, ast.Call)
        and (
            (isinstance(node.func, ast.Attribute) and node.func.attr == method)
            or (isinstance(node.func, ast.Name) and node.func.id == method)
        )
    }


def test_resume_is_the_only_way_a_held_task_is_sent_again() -> None:
    """Trace the actual explicit Send delegate, reviewed plan and distinct queue edges."""
    from quill.ui import (
        agent_native_draft,
        agent_runtime_owner,
        agent_runtime_window,
        agent_task_host,
        agent_task_send,
        agent_window,
        agent_window_notices,
        agent_window_plan,
        agent_window_queue,
        agent_window_replies,
        app_agent_task,
        hosted_ai_task_commands,
        project_restore_window,
        project_task_commands,
        project_task_window,
    )

    paths = (
        (agent_window, {"resume"}),
        (agent_task_send, {"send_task_instruction"}),
        (agent_window_plan, {"review_plan"}),
        (agent_window_queue, {"_start_queued"}),
        (project_restore_window, {"_start_direct_restore"}),
        (project_task_window, set()),
        (agent_native_draft, set()),
        (agent_runtime_owner, set()),
        (agent_runtime_window, set()),
        (agent_window_notices, set()),
        (agent_window_replies, set()),
        (project_task_commands, set()),
        (hosted_ai_task_commands, set()),
        (agent_task_host, set()),
        (app_agent_task, set()),
    )
    for module, allowed in paths:
        assert _calls_in(module, "_start") == allowed, module.__name__
        assert _calls_in(module, "send_task_instruction") == (
            {"send"} if module is agent_window else set()
        ), module.__name__
        assert _calls_in(module, "_start_queued") == (
            {"send_queued_now", "_after_turn"} if module is agent_window_queue else set()
        ), module.__name__
        # The direct project receipt wrapper is acquired via getattr by the
        # explicit Send only, never by a worker callback, queue or resume.
        assert not _calls_in(module, "_start_direct_restore"), module.__name__
        tree = ast.parse(inspect.getsource(module))
        lookups = {
            function.name
            for function in ast.walk(tree)
            if isinstance(function, ast.FunctionDef)
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "getattr"
            and len(node.args) >= 2
            and isinstance(node.args[1], ast.Constant)
            and node.args[1].value == "_start_direct_restore"
        }
        assert lookups == ({"send_task_instruction"} if module is agent_task_send else set()), (
            module.__name__
        )
        assert _calls_in(module, "start_direct") == (
            {"send_task_instruction"} if module is agent_task_send else set()
        ), module.__name__

    # This must be the actual user's Send on this same native host, not a
    # completion callback, stale snapshot or alternate draft writer.
    send = ast.parse(inspect.getsource(agent_window)).body
    window_class = next(
        node for node in send if isinstance(node, ast.ClassDef) and node.name == "AgentWindow"
    )
    send_method = next(
        node
        for node in window_class.body
        if isinstance(node, ast.FunctionDef) and node.name == "send"
    )
    entries = [node for node in ast.walk(send_method) if isinstance(node, ast.Call)]
    assert len(entries) == 1
    assert ast.unparse(entries[0]) == "send_task_instruction(self)"


def test_real_send_receipt_and_callbacks_do_not_replay_a_held_task(monkeypatch) -> None:
    """Actual public Send, queue, returned Steer, pause and Resume, with no provider."""
    from types import SimpleNamespace

    from quill.core.ai.conversation_model import ConversationModel
    from quill.core.ai.document_task import DocumentTaskOutcome
    from quill.core.ai.task_messages import QueuedMessages
    from quill.ui import agent_window
    from quill.ui.agent_runtime_owner import AgentRuntimeOwner
    from quill.ui.agent_window_queue import AgentQueueMixin
    from tests.unit.ui.agent_native_draft_fixtures import DraftControl, bind_draft

    starts, submitted, notices = [], [], []
    model = ConversationModel()
    owner = AgentRuntimeOwner(lambda callback: callback())
    no_op = lambda *args, **kw: None  # noqa: E731 - inert UI-only callbacks
    window = SimpleNamespace(
        instruction=DraftControl("Original reviewed instruction"),
        _model=model,
        _plan_review_waiting=lambda: False,
        _views=None,
        _running=False,
        _runner=object(),
        _hooks=SimpleNamespace(announce=notices.append),
        _queue=QueuedMessages(),
        _turn_is_stopping=lambda: False,
        _write=no_op,
        _tell=notices.append,
        _refresh_queue=no_op,
        _forget_questions=no_op,
        _stream_outcome=no_op,
        _stream_failed=no_op,
        _plan_launch_failed=no_op,
        _flush_reply=no_op,
        _write_usage=no_op,
        _set_status=no_op,
        _log_result=no_op,
        _review_pending_plan=lambda _outcome: False,
        _notify=no_op,
        _with_reply=lambda summary, _outcome: summary,
        _outcome_words=lambda summary, _outcome: summary,
        resume_button=SimpleNamespace(Enable=no_op, Disable=no_op),
        stop_button=SimpleNamespace(Enable=no_op, Disable=no_op),
        _last_plan_mode=False,
        _plan_protected=False,
    )
    window._runtime_owner = owner
    window._runtime_key = owner.register(model, close_idle=no_op, request_stop=no_op)
    lease = bind_draft(window)
    owner.retain_draft(window._runtime_key, model, lease)
    window._release_hold = lambda: agent_window.AgentWindow._release_hold(window)
    window._queue_message = lambda text: AgentQueueMixin._queue_message(window, text)
    window._send_while_running = lambda text, **kw: AgentQueueMixin._send_while_running(
        window, text, **kw
    )
    window._after_turn = lambda outcome: AgentQueueMixin._after_turn(window, outcome)
    window._start_queued = lambda text: AgentQueueMixin._start_queued(window, text)
    window._write_message = lambda speaker, text, **kwargs: model.start_turn(
        text, attachments=kwargs.get("attachments", ())
    )

    def start(text, **kw):
        starts.append((text, kw))
        window._running = True

    window._start = start
    prepared = SimpleNamespace(labels=("Reviewed file",))

    def review(_text):
        # A nested event during the actual attached-context modal cannot
        # start a second instruction with the same native one-shot receipt.
        agent_window.AgentWindow.send(window)
        return prepared

    window._context_owner = SimpleNamespace(
        draft=SimpleNamespace(items=(object(),)), review=review, submitted=submitted.append
    )
    monkeypatch.setattr(agent_window, "speak_task_outcome", no_op)  # no audio output
    try:
        agent_window.AgentWindow.send(window)
        original = "Original reviewed instruction"
        assert starts == [(original, {"reviewed_context": prepared})]
        assert submitted == [prepared] and lease.capture().text == ""
        window._context_owner.draft.items = ()
        window.instruction.ChangeValue("Distinct queued follow-up")
        agent_window.AgentWindow.send(window)  # existing running-task Send queues only
        window.instruction.ChangeValue("New unsent draft")
        AgentQueueMixin._steer_settled(window, "returned", "Returned steer")
        queued = ["Returned steer", "Distinct queued follow-up"]
        assert [item.text for item in window._queue.items()] == queued
        assert len(starts) == 1 and window.instruction.GetValue() == "New unsent draft"

        # The actual native completion and the queue boundary retain the
        # paused original with no new job, including a late returned steer.
        agent_window.AgentWindow._finished(window, DocumentTaskOutcome("paused", "At limit."))
        assert window._held == original and not window._running
        assert len(starts) == 1
        assert [item.text for item in window._queue.items()] == queued
        AgentQueueMixin._after_turn(window, None)  # error/abandoned completion
        assert len(starts) == 1 and window._held == original
        assert window.instruction.GetValue() == "New unsent draft"

        agent_window.AgentWindow.resume(window)
        assert starts == [(original, {"reviewed_context": prepared}), (original, {})]
        assert submitted == [prepared]  # one-Send context was not silently replayed
        assert window._held == "" and window.instruction.GetValue() == "New unsent draft"
        agent_window.AgentWindow.resume(window)  # already running, no second resume
        assert len(starts) == 2
        assert [item.text for item in window._queue.items()] == queued
        # A real worker-exception callback also settles without a retry:
        # neither the formerly held instruction nor distinct queued messages.
        agent_window.AgentWindow._failed(window, RuntimeError("Worker failed."))
        assert not window._running and window._held == ""
        assert len(starts) == 2 and submitted == [prepared]
        assert window.instruction.GetValue() == "New unsent draft"
        assert [item.text for item in window._queue.items()] == queued
    finally:
        owner.close()
