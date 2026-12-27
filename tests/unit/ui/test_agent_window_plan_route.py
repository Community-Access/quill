"""Run the actual task window launch/review routing with fake workers, no provider."""

from types import SimpleNamespace

import pytest

from quill.core.ai.activity_stream import PendingQueue
from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.core.ai.plan_first import PlanChoice, PlanFirst
from quill.core.ai.task_messages import QueuedMessages
from quill.ui import agent_window_plan
from quill.ui.agent_plan_review import PlanReviewResult
from quill.ui.agent_window import AgentWindow
from quill.ui.agent_window_queue import AgentQueueMixin
from quill.ui.project_restore_window import ProjectRestoreWindowMixin
from quill.ui.project_task_window import ProjectTaskWindow


class FakeRunner:
    def __init__(self):
        self.plan_first = PlanFirst()
        self.calls = []

    def start_plan(self, instruction):
        self.calls.append(("plan", instruction))
        self.plan_first.begin(instruction)
        return object()

    def start(self, instruction, **kwargs):
        self.calls.append(("ordinary", instruction, kwargs))
        return object()

    def start_approved_plan(self, approved):
        self.calls.append(("approved", self.plan_first.consume(approved)))
        return object()


class FakeHost(ProjectRestoreWindowMixin, agent_window_plan.AgentPlanFirstMixin):
    def __init__(self):
        self._model = ConversationModel()
        self._runner = FakeRunner()
        self._approval = SimpleNamespace(reset=lambda: None)
        self._host_bridge = SimpleNamespace(reset=lambda: None)
        self._plan_checkbox = SimpleNamespace(GetValue=lambda: True)
        self._plan_review_button = SimpleNamespace(Enable=lambda: None, Disable=lambda: None)
        self.stop_button = self._plan_review_button
        self._plan_pending_item = None
        self._plan_running = False
        self._plan_protected = False
        self._running = False
        self._last_instruction = ""
        self._hooks = SimpleNamespace(
            make_runner=lambda *_: self._runner,
            make_host=lambda *_: object(),
            announce=lambda message: self.said.append(message),
            submit=lambda *args, **kwargs: self.jobs.append((args, kwargs)),
        )
        self._queue = QueuedMessages()
        self.pending = PendingQueue()
        self.jobs = []
        self.said = []
        self.records = {}
        self.written = []
        self.launched = []
        self.ui = SimpleNamespace(reset=lambda: None)
        self.coach = SimpleNamespace(GetValue=lambda: False)

    def _pending_add(self, text):
        item = self.pending.add(text)
        record = self._model.open_request(RecordKind.APPROVAL, text)
        self.records[item.id] = record.id
        return item

    def _pending_done(self, item, outcome, *, withdrawn, accepted):
        self.pending.resolve(item, outcome, withdrawn=withdrawn)
        self._model.resolve_request(self.records[item.id], accepted=accepted)

    def _notice_answered(self):
        pass

    def _write(self, text, **kwargs):
        self.written.append((text, kwargs))

    def _write_message(self, speaker, text):
        self.written.append((speaker, text))

    def _set_status(self, _text):
        pass

    def _tell(self, text):
        self.said.append(text)

    def _watch_usage(self, _runner):
        pass

    def _attach_queue(self, _session):
        pass

    def _stream_begin(self, _instruction):
        pass

    def _new_budget(self):
        return object()

    def _emit(self, _event):
        pass

    def _bypass_on(self):
        return False

    def _launch(self, session):
        self.launched.append(session)

    def _start(self, instruction, **kwargs):
        AgentWindow._start(self, instruction, **kwargs)


def test_actual_document_plan_start_and_approved_start_use_real_runner_route(monkeypatch):
    host = FakeHost()
    host._model.start_turn("Inspect")
    AgentWindow._start(host, "Inspect")
    assert host._runner.calls == [("plan", "Inspect")]
    assert host._plan_protected and len(host.jobs) == 1
    host._running = False
    snapshot = host._runner.plan_first.settle(completed=True, text="# Plan\n1. Read")
    assert snapshot
    assert host._review_pending_plan(SimpleNamespace(status="completed"))
    assert host._model.session.state is SessionState.NEEDS_YOU
    assert len(host.pending.waiting()) == 1
    assert host._plan_review_waiting()
    # Answer later leaves the actual pending queue, draft, and worker unchanged.
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *args, **kwargs: PlanReviewResult(PlanChoice.ANSWER_LATER, snapshot),
    )
    host.review_plan()
    assert len(host.jobs) == 1 and host.pending.waiting()
    edited = host._runner.plan_first.edit(snapshot, "# Plan\n1. Keep first heading")
    token = host._runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *args, **kwargs: PlanReviewResult(PlanChoice.APPROVE_START, edited, token),
    )
    host.answer_pending(host.pending.waiting()[0])
    assert host._runner.calls[-1][0] == "approved"
    assert edited.text in host._runner.calls[-1][1]
    assert len(host.jobs) == 2 and not host.pending.waiting()
    assert not host._plan_review_waiting()


def test_actual_project_start_uses_read_only_plan_then_approved_route():
    host = FakeHost()
    host._runner.turns = [object()]
    ProjectTaskWindow._start(host, "Inspect project")
    assert host._runner.calls == [("plan", "Inspect project")]
    assert len(host.launched) == 1
    snapshot = host._runner.plan_first.settle(completed=True, text="1. Read")
    assert snapshot
    token = host._runner.plan_first.decide(snapshot, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    ProjectTaskWindow._start(host, "Start reviewed plan", approved=token)
    assert host._runner.calls[-1][0] == "approved"
    assert len(host.launched) == 2


def test_protected_boundary_keeps_queue_when_completed():
    host = FakeHost()
    host._queue.add("Don't auto-run this")
    host._plan_protected = True
    AgentQueueMixin._after_turn(host, SimpleNamespace(status="completed"))
    assert [item.text for item in host._queue.items()] == ["Don't auto-run this"]
    assert not host._plan_protected
    assert not host.jobs


def test_approve_without_start_and_keep_planning_are_distinct(monkeypatch):
    for choice in (PlanChoice.APPROVE_DONT_START, PlanChoice.KEEP_PLANNING):
        host = FakeHost()
        AgentWindow._start(host, "Inspect")
        host._running = False
        snapshot = host._runner.plan_first.settle(completed=True, text="# Plan\n1. Read")
        assert snapshot and host._review_pending_plan(SimpleNamespace(status="completed"))
        monkeypatch.setattr(
            agent_window_plan,
            "show_agent_plan_review",
            lambda *args, choice=choice, snapshot=snapshot, **kwargs: PlanReviewResult(
                choice, snapshot, note="Keep headings"
            ),
        )
        host.review_plan()
        if choice is PlanChoice.APPROVE_DONT_START:
            assert len(host.jobs) == 1
            assert host._runner.calls == [("plan", "Inspect")]
        else:
            assert len(host.jobs) == 2
            assert host._runner.calls[-1][0] == "plan"
            assert "Keep headings" in host._runner.calls[-1][1]
        assert not host.pending.waiting()


def test_queued_send_now_refuses_pending_plan_without_deleting_row():
    host = FakeHost()
    host._queue.add("Keep me")
    host._plan_pending_item = host.pending.add("Review")
    host._selected_ident = lambda: host._queue.items()[0].ident
    AgentQueueMixin.send_queued_now(host)
    assert [item.text for item in host._queue.items()] == ["Keep me"]
    assert not host.jobs


@pytest.mark.parametrize("plan_checked", [False, True])
def test_actual_project_send_plan_review_and_execution_use_attachment_once(
    tmp_path, monkeypatch, plan_checked
):
    from quill.core.ai.harness import HarnessResult
    from quill.core.ai.project import Project
    from quill.core.ai.project_context_draft import ProjectContextDraft
    from quill.ui.agent_context_controls import review_prepared_context
    from quill.ui.project_task_commands import ProjectTaskMixin

    marker = "Private request-local context prose."
    root = tmp_path / "project"
    root.mkdir()
    (root / "notes.txt").write_text(marker, encoding="utf-8")
    project = Project(root)
    draft = ProjectContextDraft(project)
    draft.add_file(project, "notes.txt", pinned=True)
    host = FakeHost()
    host._plan_checkbox.GetValue = lambda: plan_checked
    host._runner = None
    host._start = lambda text, **kwargs: ProjectTaskWindow._start(host, text, **kwargs)
    host._launch = lambda session: (host.launched.append(session), setattr(host, "_running", True))
    host._release_hold = lambda: None
    value = ["Inspect project"]
    host.instruction = SimpleNamespace(
        GetValue=lambda: value[0],
        Clear=lambda: value.__setitem__(0, ""),
        ChangeValue=lambda text: value.__setitem__(0, text),
    )
    host._write_message = lambda speaker, text, **kwargs: host._model.start_turn(
        text, attachments=kwargs.get("attachments", ())
    )
    confirmed = []

    def review(_text):
        prepared = draft.prepare(project)
        return review_prepared_context(
            draft, project, prepared, lambda preview: confirmed.append(preview) or True
        )

    host._context_owner = SimpleNamespace(
        draft=draft,
        review=review,
        submitted=lambda prepared: draft.submitted(project, prepared),
    )
    owner = SimpleNamespace(
        _project_data_dir=lambda: tmp_path / "data",
        _ai_task_budgets=lambda: {},
    )
    requests = []

    def start_session(_agent, ctx, registry, *_args, **_kwargs):
        session = SimpleNamespace(
            run=lambda: HarnessResult("completed", "1. Inspect the source"),
            cancel=lambda: None,
        )
        requests.append((session, ctx, registry))
        return session

    harness = SimpleNamespace(id="test", start_tool_session=start_session)
    host._hooks.make_runner = lambda approval, ui: ProjectTaskMixin._project_runner(
        owner, harness, approval, ui, project
    )

    from tests.unit.ui.agent_native_draft_fixtures import bind_draft

    bind_draft(host)
    AgentWindow.send(host)
    assert host._last_instruction == "Inspect project" and len(confirmed) == 1
    assert requests[0][1].prompt == "Inspect project"
    assert marker in requests[0][1].context_text
    assert marker not in host._model.turns[0].instruction
    assert host._model.turns[0].attachments == draft.prepare(project).labels
    assert marker not in host._runner.transcript_markdown()
    assert host._plan_running and host._plan_protected
    outcome = host._runner.finish(requests[0][0].run())
    host._running = False
    assert host._review_pending_plan(outcome)
    host._queue.add("Keep queued")
    value[0] = "Keep draft"
    AgentQueueMixin._after_turn(host, outcome)
    first_review = host._runner.plan_first.review
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *_a, **_k: PlanReviewResult(
            PlanChoice.KEEP_PLANNING, first_review, note="Read only"
        ),
    )
    host.review_plan()
    assert len(requests) == 2 and len(confirmed) == 1
    assert marker not in requests[1][1].prompt and marker not in requests[1][1].context_text
    assert [row.text for row in host._queue.items()] == ["Keep queued"]
    assert value == ["Keep draft"]
    outcome = host._runner.finish(requests[1][0].run())
    host._running = False
    assert host._review_pending_plan(outcome)
    second_review = host._runner.plan_first.review
    edited = host._runner.plan_first.edit(second_review, "# Plan\n1. Preserve files")
    token = host._runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *_a, **_k: PlanReviewResult(PlanChoice.APPROVE_START, edited, token),
    )
    host.review_plan()
    assert len(requests) == 3 and len(confirmed) == 1
    assert edited.text in requests[2][1].prompt
    assert requests[2][2].gate.supervised
    assert marker not in requests[2][1].prompt and marker not in requests[2][1].context_text
    assert marker not in host._runner.transcript_markdown()
    assert value == ["Keep draft"]
    assert [row.text for row in host._queue.items()] == ["Keep queued"]


def test_app_plan_review_routing_with_real_app_runner_keeps_draft_and_queue(monkeypatch):
    from quill.core.ai.app_task import AppTaskRunner, AppTaskSpec
    from quill.core.ai.harness import HarnessResult

    host = FakeHost()
    starts = []
    app = AppTaskSpec(
        "radio",
        "radio-task",
        "Find and Record",
        "Record safely",
        plan_reads=frozenset({"radio.list_favorites"}),
    )

    def start_tool_session(agent, ctx, tools, *_a, **_k):
        starts.append((agent, ctx, tools))
        return SimpleNamespace(
            run=lambda: HarnessResult("completed", "1. Record the selected station")
        )

    host._runner = AppTaskRunner(
        SimpleNamespace(id="test", start_tool_session=start_tool_session),
        object(),
        app,
        tools=lambda: [],
    )
    host._model.start_turn("Record")
    AgentWindow._start(host, "Record")
    args, _callbacks = host.jobs[0]
    outcome = args[1]()
    host._running = False
    assert host._review_pending_plan(outcome)
    host.instruction = SimpleNamespace(GetValue=lambda: "Leave this draft alone")
    host._queue.add("Leave this queued")
    AgentWindow.send(host)  # must not call Clear, or launch work
    assert host.pending.waiting()
    assert host.instruction.GetValue() == "Leave this draft alone"
    AgentQueueMixin._after_turn(host, outcome)
    assert [row.text for row in host._queue.items()] == ["Leave this queued"]
    assert len(starts) == 1 and len(host.jobs) == 1
    review = host._runner.plan_first.review
    token = host._runner.plan_first.decide(review, PlanChoice.APPROVE_START, confirmed=True)
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *_a, **_k: PlanReviewResult(PlanChoice.APPROVE_START, review, token),
    )
    host.answer_pending(host.pending.waiting()[0])
    assert len(starts) == 2
    assert starts[1][2].gate.supervised
    assert host.instruction.GetValue() == "Leave this draft alone"
    assert [row.text for row in host._queue.items()] == ["Leave this queued"]


def test_actual_shared_app_opener_enables_plan_only_for_audited_apps(monkeypatch):
    from quill.ui import agent_window
    from quill.ui.audio_studio.studio_ai_task import PREFLIGHT
    from quill.ui.hosted_ai_task_commands import AgentTaskMixin
    from quill.ui.podcasts.cast_ai_task import FIND_AND_FOLLOW
    from quill.ui.radio.radio_ai_task_words import FIND_AND_RECORD

    hooks = []
    monkeypatch.setattr(agent_window, "AgentWindow", lambda _p, config: hooks.append(config))

    class Owner(AgentTaskMixin):
        def _ai_task_engine(self):
            return "fake", object()

        def _announce(self, _text):
            pass

        def _ai_parent(self):
            return None

        def _ai_task_notifier(self):
            return None

        def _ai_task_insight_for_window(self):
            return None

        def _open_ai_window(self, _name, create):
            return create()

    owner = Owner()
    for spec, supported in ((FIND_AND_RECORD, True), (FIND_AND_FOLLOW, True), (PREFLIGHT, False)):
        owner._open_app_task(spec, lambda _ctx: [], instruction_help="Test")
        assert hooks[-1].plan_first_available is supported
        assert hooks[-1].make_runner(object(), object()).spec is spec


def test_real_initial_project_plan_route_is_protected_with_checkbox_off(tmp_path, monkeypatch):
    from quill.core.ai.harness import HarnessResult
    from quill.core.ai.project import Project
    from quill.ui.project_task_commands import ProjectTaskMixin

    host = FakeHost()
    host._plan_checkbox.GetValue = lambda: False
    host._runner = None
    host._start = lambda text, **kwargs: ProjectTaskWindow._start(host, text, **kwargs)
    host._model.start_turn("Inspect project")
    owner = SimpleNamespace(
        _project_data_dir=lambda: tmp_path / "data",
        _ai_task_budgets=lambda: {},
    )
    project = Project(tmp_path)
    sessions = []

    def start_session(_agent, ctx, registry, *_args, **_kwargs):
        session = SimpleNamespace(
            run=lambda: HarnessResult("completed", "1. Inspect the source"),
            cancel=lambda: None,
        )
        sessions.append((session, ctx, registry))
        return session

    harness = SimpleNamespace(id="test", start_tool_session=start_session)
    host._hooks.make_runner = lambda approval, ui: ProjectTaskMixin._project_runner(
        owner, harness, approval, ui, project
    )
    host._start("Inspect project")
    assert host._runner.review_initial_plan and host._runner.planning_active
    assert host._plan_running and host._plan_protected
    assert host._last_plan_mode
    assert "project.run" not in sessions[0][2].names()
    assert "project.edit" not in sessions[0][2].names()
    assert len(host.launched) == 1
    host._queue.add("Queued instruction")
    host.instruction = SimpleNamespace(GetValue=lambda: "Unsent draft")
    outcome = host._runner.finish(sessions[0][0].run())
    host._running = False
    assert host._review_pending_plan(outcome)
    AgentWindow.send(host)  # a pending review blocks Send without clearing the draft
    AgentQueueMixin._after_turn(host, outcome)  # must leave queued text held
    assert host.instruction.GetValue() == "Unsent draft"
    assert [row.text for row in host._queue.items()] == ["Queued instruction"]
    assert len(sessions) == 1
    review = host._runner.plan_first.review
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *_a, **_k: PlanReviewResult(PlanChoice.ANSWER_LATER, review),
    )
    host.review_plan()
    assert host._plan_review_waiting() and len(sessions) == 1
    edited = host._runner.plan_first.edit(review, "# Plan\n1. Preserve existing files")
    token = host._runner.plan_first.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    monkeypatch.setattr(
        agent_window_plan,
        "show_agent_plan_review",
        lambda *_a, **_k: PlanReviewResult(PlanChoice.APPROVE_START, edited, token),
    )
    host.review_plan()
    assert len(sessions) == 2 and len(host.launched) == 2
    assert sessions[1][2].gate.supervised
    assert "project.edit" in sessions[1][2].names()
    assert edited.text in sessions[1][1].prompt
    assert not host._plan_review_waiting()
    assert host.instruction.GetValue() == "Unsent draft"
    assert [row.text for row in host._queue.items()] == ["Queued instruction"]


def test_actual_document_plan_launch_uses_app_owner_when_registered():
    from queue import SimpleQueue

    from quill.ui.agent_runtime_owner import AgentRuntimeOwner
    from quill.ui.agent_runtime_window import AgentRuntimeMixin

    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    host = FakeHost()
    host._hooks.submit = None
    host._hooks.runtime_owner = owner
    host._end_idle_runtime = lambda: None
    host._halt = lambda: None
    observed = []

    def start_plan(instruction):
        host._runner.calls.append(("plan", instruction))
        host._runner.plan_first.begin(instruction)
        return SimpleNamespace(run=lambda: "actual result")

    host._runner.start_plan = start_plan
    host._runner.finish = lambda result: result
    host._finished = lambda result: (observed.append(result), host._model.finish("completed"))
    host._failed = lambda error: observed.append(error)
    AgentRuntimeMixin._register_runtime(host)
    host._model.start_turn("Inspect")
    try:
        AgentWindow._start(host, "Inspect")
        posts.get(timeout=5)()
        assert observed == ["actual result"]
        assert host._runner.calls == [("plan", "Inspect")]
        assert len(host._model.turns) == 1 and not host.jobs
    finally:
        AgentRuntimeMixin._release_runtime(host)
        owner.close()


def test_actual_project_prepared_launch_uses_same_app_scheduler():
    from queue import SimpleQueue

    from quill.ui.agent_runtime_owner import AgentRuntimeOwner
    from quill.ui.agent_runtime_window import AgentRuntimeMixin

    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    host = FakeHost()
    host._hooks.submit = None
    host._hooks.runtime_owner = owner
    host._end_idle_runtime = lambda: None
    host._halt = lambda: None
    observed = []
    host._runner.finish = lambda result: result
    host._turn_finished = lambda result: (observed.append(result), host._model.finish("completed"))
    host._failed = lambda error: observed.append(error)
    AgentRuntimeMixin._register_runtime(host)
    original = host._model.start_turn("Project instruction")
    try:
        ProjectTaskWindow._launch(host, SimpleNamespace(run=lambda: "project result"))
        posts.get(timeout=5)()
        assert observed == ["project result"]
        assert len(host._model.turns) == 1
        assert host._model.turns[0].records[0].id == original.id
        assert not host.jobs
    finally:
        AgentRuntimeMixin._release_runtime(host)
        owner.close()
