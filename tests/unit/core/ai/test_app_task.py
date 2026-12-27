"""Agent tasks in the QuillVille apps: the shared runner (codex.md 6, Phase 4c)."""

from __future__ import annotations

from typing import Any

from quill.core.ai.app_task import FAMILY_TASK_RULES, AppTaskRunner, AppTaskSpec
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.family_tools import FamilyTool
from quill.core.ai.harness import HarnessCapabilities, HarnessResult
from quill.core.ai.permissions import PermissionCategory


class _Session:
    def __init__(self, registry, approver, script) -> None:
        self.registry = registry
        self.approver = approver
        self.script = script
        self.cancelled = False

    @property
    def session_id(self) -> str:
        return "s"

    def run(self) -> HarnessResult:
        self.registry.gate.begin_task(self.approver)
        try:
            for name, args in self.script:
                self.registry.call(name, args)
            return HarnessResult("completed", "All set.")
        finally:
            self.registry.gate.end_task()

    def cancel(self) -> None:
        self.cancelled = True

    def send(self, _text: str) -> None:
        pass

    def end(self) -> None:
        pass


class _Harness:
    id = "copilot"
    display_name = "GitHub Copilot"

    def __init__(self, script) -> None:
        self.script = script
        self.started: list[Any] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw):
        self.started.append((agent, ctx, tools))
        return _Session(tools, approver, self.script)


class _Approver:
    def __init__(self, choice: ApprovalChoice) -> None:
        self.choice = choice
        self.asked: list[str] = []

    def ask(self, tool, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        return self.choice


def _tools(log: list[str]) -> list[FamilyTool]:
    return [
        FamilyTool(
            name="radio.find",
            description="Find stations.",
            handler=lambda a: "1. Jazz FM",
            app="radio",
            category=PermissionCategory.READ_WORKSPACE,
        ),
        FamilyTool(
            name="radio.schedule",
            description="Schedule a recording.",
            handler=lambda a: log.append("scheduled") or "Scheduled.",
            app="radio",
            category=PermissionCategory.SCHEDULE,
            mutating=True,
            summarize=lambda a: "Record Jazz FM tonight at 8 for an hour.",
        ),
    ]


_SPEC = AppTaskSpec(
    app="radio",
    agent_id="radio-task",
    title="Find and Record",
    instructions="Help the listener find stations.",
    done_words={"radio.schedule": "Scheduled a recording"},
    noun="change",
)


def test_reads_run_without_asking_and_writes_ask_then_are_summarized() -> None:
    log: list[str] = []
    harness = _Harness([("radio_find", {}), ("radio_schedule", {})])
    approver = _Approver(ApprovalChoice.ONCE)
    runner = AppTaskRunner(harness, approver, _SPEC, tools=lambda: _tools(log))

    outcome = runner.run("Record some jazz tonight")

    assert approver.asked == ["Record Jazz FM tonight at 8 for an hour."]
    assert log == ["scheduled"]
    assert outcome.summary == "Done. 1 change made: Scheduled a recording."
    assert outcome.answer == "All set."
    agent, ctx, _tools_registry = harness.started[0]
    assert agent.system_prompt.endswith(FAMILY_TASK_RULES)
    assert "charts" in FAMILY_TASK_RULES
    assert ctx.prompt == "Record some jazz tonight"


def test_a_refused_step_never_runs_and_is_counted() -> None:
    log: list[str] = []
    harness = _Harness([("radio_schedule", {})])
    runner = AppTaskRunner(
        harness, _Approver(ApprovalChoice.DENY), _SPEC, tools=lambda: _tools(log)
    )
    outcome = runner.run("Record it")
    assert log == []
    assert outcome.summary == "Done. Nothing was changed. 1 proposed step was not taken."


def test_the_context_goes_with_the_first_instruction() -> None:
    harness = _Harness([])
    runner = AppTaskRunner(
        harness,
        _Approver(ApprovalChoice.DENY),
        _SPEC,
        tools=lambda: _tools([]),
        context=lambda: "Playing: Jazz FM",
    )
    runner.run("What is on?")
    assert harness.started[0][1].context_text == "Playing: Jazz FM"


def test_tools_are_built_afresh_for_each_task() -> None:
    built: list[int] = []

    def tools() -> list[FamilyTool]:
        built.append(1)
        return _tools([])

    runner = AppTaskRunner(_Harness([]), _Approver(ApprovalChoice.DENY), _SPEC, tools=tools)
    runner.run("one")
    runner.run("two")
    assert len(built) == 2


# -- how an app's task ends: a layer, a decline, a pause (#2612, #2617) ------------- #


class _Ending(_Harness):
    """A harness whose sessions end with the next scripted result."""

    def __init__(self, results: list[HarnessResult]) -> None:
        super().__init__([])
        self.results = results

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kw):
        session = super().start_tool_session(agent, ctx, tools, approver, emit)
        result = self.results.pop(0)
        run = session.run

        def _run() -> HarnessResult:
            run()
            return result

        session.run = _run
        return session


def _end(result: HarnessResult) -> Any:
    harness = _Ending([result])
    runner = AppTaskRunner(harness, _Approver(ApprovalChoice.ONCE), _SPEC, tools=lambda: _tools([]))
    outcome = runner.run("Record some jazz tonight")
    assert len(harness.started) == 1  # one session, however it ended: never sent again
    return outcome


def test_an_app_task_that_fails_names_the_layer_and_keeps_the_raw_words_apart() -> None:
    from quill.core.ai.copilot_chat_parts import CopilotSignInEnded

    raw = str(CopilotSignInEnded("GitHub answered 401 for the token."))
    outcome = _end(HarnessResult("error", error=raw))

    assert outcome.status == "error"
    assert outcome.summary == "The task could not finish. Nothing was changed."
    assert "Your GitHub sign-in for Copilot has ended" in outcome.error  # the layer, plainly
    assert "401" not in outcome.error and "QUILL-" not in outcome.error
    assert outcome.detail == raw  # shown a line below, never spoken


def test_an_app_task_the_ai_declined_is_declined_and_not_a_failure() -> None:
    outcome = _end(HarnessResult("completed", "I'm sorry, but I can't help with that."))

    assert outcome.status == "declined"
    assert outcome.summary.startswith("Declined.")
    assert "The AI declined this request." in outcome.error
    assert outcome.detail == ""  # nothing failed, so there is no fault to show


def test_an_app_task_at_a_limit_pauses_with_the_reset_time_when_one_is_known() -> None:
    from quill.core.ai.copilot_chat_parts import CopilotLimitReached

    raw = str(CopilotLimitReached("Quota spent."))
    paused = _end(HarnessResult("error", error=raw, reset_at="2099-01-02T15:40:00+00:00"))

    assert paused.status == "paused" and paused.paused
    assert paused.summary.startswith("Paused.")
    assert "Nothing was sent again" in paused.error
    assert paused.status_text.startswith("Paused: your GitHub Copilot limit is reached")
    assert "January 2" in paused.error or "2 January" in paused.error or "Jan" in paused.error

    unknown = _end(HarnessResult("error", error=raw))  # no reset time was reported
    assert unknown.status == "paused"
    assert "QUILL cannot tell when" in unknown.error or "not say when" in unknown.error


def test_app_plan_first_uses_only_explicit_local_reads_then_fresh_supervised_tools():
    from dataclasses import replace

    import pytest

    from quill.core.ai.plan_first import PlanChoice

    log: list[str] = []
    built = []
    spec = replace(_SPEC, plan_reads=frozenset({"radio.find"}))
    harness = _Harness([("radio_find", {}), ("radio_schedule", {})])
    approver = _Approver(ApprovalChoice.ONCE)

    def tools():
        batch = _tools(log)
        built.append(batch)
        return batch

    runner = AppTaskRunner(
        harness,
        approver,
        spec,
        tools=tools,
        context=lambda: log.append("context") or "Fresh facts",
        keep_open=True,
    )
    session = runner.start_plan("Record jazz")
    old_registry = runner.registry
    assert old_registry.names() == ["radio.find"]
    assert not old_registry.vendor_tools
    assert "Do not use network searches" in harness.started[0][0].system_prompt
    assert harness.started[0][1].context_text == ""
    assert runner.finish(session.run()).status == "completed"
    assert not log and not approver.asked
    snapshot = runner.plan_first.review
    assert snapshot
    with pytest.raises(RuntimeError, match="Resolve or dismiss"):
        runner.start("Bypass review")
    assert runner.plan_first.decide(snapshot, PlanChoice.APPROVE_DONT_START, confirmed=True) is None
    assert len(built) == 1
    edit = runner.plan_first.edit(snapshot, "# Plan\n1. Record the selected jazz station at 8")
    approved = runner.plan_first.decide(edit, PlanChoice.APPROVE_START, confirmed=True)
    assert approved
    execution = runner.start_approved_plan(approved)
    assert runner.registry is not old_registry
    assert runner.registry.names() == ["radio.find", "radio.schedule"]
    assert runner.supervised
    assert "Recheck current app data" in harness.started[1][0].system_prompt
    assert edit.text in harness.started[1][1].prompt
    assert not old_registry.call("radio.find").ok
    assert log == ["context"]
    outcome = runner.finish(execution.run())
    assert outcome.changes == ("Scheduled a recording",)
    assert log == ["context", "scheduled"]
    assert len(approver.asked) == 1
    assert not runner.supervised
    with pytest.raises(ValueError):
        runner.start_approved_plan(approved)


def test_app_planning_excludes_unaudited_tools_even_with_read_category():
    from dataclasses import replace

    from quill.core.ai.permissions import Decision, PermissionBroker, RiskLevel

    log: list[str] = []
    reads = _tools(log)[0]
    extra = [
        replace(
            reads, name="radio.network_read", handler=lambda _args: log.append("network") or ""
        ),
        replace(reads, name="radio.gateway", via_gateway=True),
        replace(reads, name="radio.ask", asks_itself=True),
        replace(reads, name="radio.risky", risk=RiskLevel.MEDIUM),
        replace(reads, name="radio.mutation", mutating=True),
        replace(reads, name="radio.capture", category=PermissionCategory.CAPTURE_SCREEN),
    ]
    spec = replace(_SPEC, plan_reads=frozenset({reads.name, *(tool.name for tool in extra[1:])}))
    runner = AppTaskRunner(
        _Harness([]),
        _Approver(ApprovalChoice.ONCE),
        spec,
        tools=lambda: [reads, *extra],
        broker=PermissionBroker(overrides={PermissionCategory.READ_WORKSPACE: Decision.DENY}),
    )
    session = runner.start_plan("Inspect")
    assert runner.registry.names() == ["radio.find"]
    assert not runner.registry.call("radio.find").ok
    for tool in extra:
        assert not runner.registry.call(tool.name).ok
    runner.finish(session.run())
    assert not log


def test_app_plan_stop_and_late_completion_never_make_a_review_token():
    from dataclasses import replace

    import pytest

    from quill.core.ai.plan_first import PlanChoice

    spec = replace(_SPEC, plan_reads=frozenset({"radio.find"}))
    runner = AppTaskRunner(
        _Harness([]), _Approver(ApprovalChoice.ONCE), spec, tools=lambda: _tools([])
    )
    session = runner.start_plan("Inspect")
    with pytest.raises(RuntimeError):
        runner.start("A racing ordinary turn")
    runner.cancel()
    runner.finish(session.run())
    assert runner.plan_first.review is None
    session = runner.start_plan("Inspect again")
    runner.finish(session.run())
    review = runner.plan_first.review
    assert review
    token = runner.plan_first.decide(review, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    runner.cancel()
    with pytest.raises(ValueError):
        runner.start_approved_plan(token)


def test_unsupported_app_cannot_start_plan():
    import pytest

    runner = AppTaskRunner(
        _Harness([]), _Approver(ApprovalChoice.ONCE), _SPEC, tools=lambda: _tools([])
    )
    with pytest.raises(ValueError, match="does not offer"):
        runner.start_plan("Inspect")
    assert runner.registry is None and runner.plan_first.instruction is None


def test_stop_racing_plan_settlement_revokes_review_before_return(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace
    from threading import Event

    spec = replace(_SPEC, plan_reads=frozenset({"radio.find"}))
    runner = AppTaskRunner(
        _Harness([]), _Approver(ApprovalChoice.ONCE), spec, tools=lambda: _tools([])
    )
    session = runner.start_plan("Inspect")
    finished = session.run()
    settle = runner.plan_first.settle
    entered, release, stopping = Event(), Event(), Event()

    def delayed_settlement(*args, **kwargs):
        entered.set()
        assert release.wait(timeout=3)
        return settle(*args, **kwargs)

    def stop():
        stopping.set()
        runner.cancel()

    monkeypatch.setattr(runner.plan_first, "settle", delayed_settlement)
    with ThreadPoolExecutor(max_workers=2) as pool:
        completion = pool.submit(runner.finish, finished)
        assert entered.wait(timeout=3)
        cancellation = pool.submit(stop)
        assert stopping.wait(timeout=3)
        release.set()
        completion.result(timeout=3)
        cancellation.result(timeout=3)
    assert runner.plan_first.review is None
    assert runner.registry.guard.closed
