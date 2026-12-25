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


def test_resume_is_the_only_way_a_held_task_is_sent_again() -> None:
    """The window starts a session from Send and from Resume, and from nowhere else."""
    from quill.ui import agent_window, project_task_window

    for module, allowed in (
        (agent_window, {"send", "resume"}),
        (project_task_window, set()),
    ):
        tree = ast.parse(inspect.getsource(module))
        callers = {
            function.name
            for function in ast.walk(tree)
            if isinstance(function, ast.FunctionDef)
            for node in ast.walk(function)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "_start"
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "self"
        }
        assert callers == allowed, (module.__name__, callers)
