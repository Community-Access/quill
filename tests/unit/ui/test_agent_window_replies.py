"""The task windows' long answers, Messages, Read in QUILL and Ask Aside (#2530, #2534).

The same window as ``test_agent_window.py`` -- a real runner, registry and
host over a scripted engine -- so what is checked is what a person hears and
what the task keeps.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.aside import (
    READ_ONLY_TOOLS,
    TASK_ASIDE_FRAMING,
    AsideHistory,
    task_aside_prompt,
)
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.harness import HarnessResult
from quill.core.ai.spoken_answer import LONG_REPLY_WORDS
from quill.ui import agent_window_replies as replies
from tests.unit.ui.test_agent_window import _BOLD, _Harness, _inline, _type
from tests.unit.ui.test_agent_window import world as world  # noqa: F401, F811 - the fixture

LONG = "The headings now run in order. " + "More detail follows here. " * 30


class _LongHarness(_Harness):
    """An engine whose reply is long."""

    def __init__(self, reply: str) -> None:
        super().__init__([])
        self.reply = reply

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kwargs):
        session = super().start_tool_session(agent, ctx, tools, approver, emit)
        reply = self.reply

        def run() -> HarnessResult:
            emit(AgentEvent(AgentEventKind.AGENT_TEXT_DELTA, reply))
            return HarnessResult("completed", reply)

        session.run = run
        return session


def test_a_long_reply_is_said_as_its_first_sentence_and_length(world) -> None:
    window = world.make(_LongHarness(LONG))
    _type(window, "Fix the headings.")
    said = world.said[-1]
    assert said.startswith("Done. No changes were made to the document. ")
    assert "The headings now run in order. And " in said and said.endswith("more words.")
    assert len(said.split()) < LONG_REPLY_WORDS  # never the whole reply
    assert LONG.strip() in window.transcript.GetValue()  # the whole reply is written


def test_quiet_leaves_the_reply_unsaid(world) -> None:
    from quill.core.ai import agent_narration as narration

    window = world.make(_LongHarness("A short answer."))
    window._narration_mode = lambda: narration.QUIET  # type: ignore[method-assign]
    window._speech_budget = window._new_budget()
    window._outcome_words = lambda summary, outcome: summary  # a count would be said
    _type(window, "Fix it.")
    assert "A short answer." not in " ".join(world.said)


def test_messages_hold_each_instruction_and_whole_reply(world, monkeypatch) -> None:
    import quill.ui.ai_conversation_tools as tools_module

    window = world.make(_LongHarness(LONG))
    _type(window, "Fix the headings.")
    shown: list[Any] = []
    monkeypatch.setattr(
        tools_module,
        "show_message_list",
        lambda parent, pairs, announce, start=None: shown.append(pairs) or 1,
    )
    window.list_messages()
    assert shown == [[("You", "Fix the headings."), ("GitHub Copilot", LONG.strip())]]
    assert window._list_position == 1  # it opens on the same row next time


def test_read_in_quill_opens_the_task_as_a_document(world) -> None:
    opened: list[tuple[str, str, int]] = []

    def read_document(_window, title, markdown, caret):
        opened.append((title, markdown, caret))
        return True

    tools = SimpleNamespace(product="QUILL", read_document=read_document)
    window = world.make(_LongHarness("Short reply."), chat_tools=tools)
    labels = [button.GetLabel() for button in window.reply_buttons]
    assert labels == ["Messages...", "&Read in QUILL", "Ask Aside..."]
    window.read_in_editor()
    assert world.said == ["There is nothing in this task to read yet."]
    _type(window, "Fix the headings.")
    window.read_in_editor()
    title, markdown, caret = opened[0]
    assert title.startswith("Do a Document Task: Fix the headings.")
    assert "## Message 1 of 2, You" in markdown and "## Message 2 of 2, GitHub Copilot" in markdown
    assert markdown[caret:].startswith("## Message 2 of 2")


def test_read_in_quill_is_not_built_without_an_editor(world) -> None:
    window = world.make(_Harness([]))
    assert [b.GetLabel() for b in window.reply_buttons] == ["Messages...", "Ask Aside..."]


# -- Ask Aside in a task -------------------------------------------------------- #


def test_the_task_aside_prompt_carries_the_task_so_far() -> None:
    prompt = task_aside_prompt(" What changed? ", "You: Fix it.")
    assert prompt.startswith(TASK_ASIDE_FRAMING)
    assert "The task so far:\nYou: Fix it." in prompt
    assert prompt.endswith("The side question:\nWhat changed?")


def test_an_aside_runs_read_only_and_records_nothing(world) -> None:
    harness = _Harness(_BOLD)
    window = world.make(harness)
    world.answers.append(ApprovalChoice.ONCE)
    _type(window, "Bold the selection.")
    before = (window.transcript.GetValue(), list(window._messages))
    task_registry = window._runner.registry

    asked: list[Any] = []

    def start_tool_session(agent, ctx, tools, approver, emit, **_kw):
        asked.append((agent, ctx, tools, approver))
        return SimpleNamespace(
            run=lambda: HarnessResult("completed", "It bolded one word."), cancel=lambda: None
        )

    harness.start_tool_session = start_tool_session  # type: ignore[method-assign]
    dialog = replies.TaskAsideDialog(
        window,
        runner=lambda: window._runner,
        transcript=lambda: window.transcript.GetValue(),
        history=AsideHistory(),
        announce=world.said.append,
        submit=_inline,
    )
    try:
        dialog.question.SetValue("What did you change?")
        dialog.ask()
        agent, ctx, tools, approver = asked[0]
        assert agent.system_prompt == TASK_ASIDE_FRAMING
        assert "You: Bold the selection." in ctx.prompt
        assert set(tools.names()) <= READ_ONLY_TOOLS  # a document task has none of them
        assert tools is not task_registry and tools.vendor_tools == frozenset()
        assert str(approver.ask(None, "anything")) == "deny"
        assert dialog.answer.GetValue() == "It bolded one word."
        assert world.said[-1] == "It bolded one word."
        assert (window.transcript.GetValue(), list(window._messages)) == before
        assert dialog.earlier.GetString(0).startswith("You asked: What did you change?")
    finally:
        dialog.Destroy()


def test_the_aside_registry_keeps_only_the_three_readers() -> None:
    from quill.core.ai.activity_log import ActivityLog
    from quill.core.ai.aside import aside_registry
    from quill.core.ai.permissions import PermissionBroker

    def tool(name: str) -> Any:
        return SimpleNamespace(name=name, wire_name=name.replace(".", "_"), app="project")

    source = SimpleNamespace(
        tools=lambda: [tool(n) for n in ("project.read", "project.edit", "project.list")],
        gate=SimpleNamespace(app_scope="project"),
    )
    identity = SimpleNamespace(agent_id="a", risk=None, harness="x")
    registry = aside_registry(source, PermissionBroker(), ActivityLog(None), identity)
    assert registry.names() == ["project.read", "project.list"]
    assert aside_registry(None, PermissionBroker(), ActivityLog(None), identity).names() == []


def test_escape_stops_a_task_aside_and_keeps_nothing(world) -> None:
    window = world.make(_Harness([]))
    _type(window, "Hello.")
    cancelled: list[bool] = []
    window._runner.harness.start_tool_session = lambda *a, **k: SimpleNamespace(  # type: ignore[method-assign]
        run=lambda: HarnessResult("completed", "late"), cancel=lambda: cancelled.append(True)
    )
    pending: list[Any] = []
    dialog = replies.TaskAsideDialog(
        window,
        runner=lambda: window._runner,
        transcript=lambda: "",
        history=AsideHistory(),
        announce=world.said.append,
        submit=lambda name, work, *, on_success, on_failure: pending.append(on_success),
    )
    try:
        dialog.question.SetValue("Still there?")
        dialog.ask()
        assert dialog.busy
        dialog.stop()
        assert cancelled == [True] and not dialog.busy
        pending[0]("x", HarnessResult("completed", "late"))  # arrives anyway: dropped
        assert dialog.answer.GetValue() == ""
        assert dialog.earlier.GetString(0) == "No asides yet."
    finally:
        dialog.Destroy()


def test_an_aside_before_any_task_says_so_and_sends_nothing(world) -> None:
    window = world.make(_Harness([]))
    dialog = replies.TaskAsideDialog(
        window,
        runner=lambda: None,
        transcript=lambda: "",
        history=AsideHistory(),
        announce=world.said.append,
        submit=_inline,
    )
    try:
        dialog.question.SetValue("What happened?")
        dialog.ask()
        assert world.said[-1] == replies.NO_TASK_YET
    finally:
        dialog.Destroy()
