"""A retained fake local harness must not receive new work after revocation."""

from types import SimpleNamespace

import pytest

from quill.core.ai.connection_caps import AGENT_TOOLS, OWN_KEY
from quill.core.ai.connection_choice import ConnectionFacts
from quill.ui.agent_runtime_window import AgentRuntimeMixin
from quill.ui.agent_task_authorization import REFUSED, TaskAuthorization
from quill.ui.agent_task_send import send_task_instruction
from quill.ui.hosted_ai_route_guard import RouteGuardMixin
from tests.unit.ui.test_agent_native_draft import actor


class Service(RouteGuardMixin):
    connection = OWN_KEY
    route = OWN_KEY
    own_key_provider = "claude"
    model = "local-fixture"
    signed_in = True

    def connection_model(self, connection):
        assert connection == OWN_KEY
        return self.model

    def release_facts(self):
        pass

    def connection_facts(self):
        return ConnectionFacts(stored=self.connection, own_key_ready=self.signed_in)

    def can_do(self, capability, route):
        return capability == AGENT_TOOLS and route == OWN_KEY

    def route_names(self):
        return ("Local fixture",)


def _lease(monkeypatch):
    monkeypatch.setattr("quill.core.ai.own_key_providers.host_for", lambda _: "local-fixture")
    service = Service()
    host = SimpleNamespace(ai_service=service, enabled=True)
    host.feature_enabled = lambda name: host.enabled
    owner = SimpleNamespace(host=host, safe=False)
    owner._ai_host = lambda: owner.host
    owner._ai_safe_mode = lambda: owner.safe
    lease = TaskAuthorization(owner, service, OWN_KEY)
    assert lease.current()
    return owner, host, service, lease


@pytest.mark.parametrize(
    "change", ["route", "account", "provider", "model", "feature", "safe", "owner"]
)
def test_actual_send_refuses_stale_retained_route_and_preserves_draft(monkeypatch, change):
    owner, host, service, lease = _lease(monkeypatch)
    window, calls, notices = actor()
    window._hooks.authorization = lease
    control = window.instruction
    control.SetSelection(2, 5)
    before = control.GetValue(), control.GetSelection()
    if change == "route":
        service.route_chosen()
    elif change == "account":
        service.signed_in = False
    elif change == "provider":
        service.own_key_provider = "other"
    elif change == "model":
        service.model = "other"
    elif change == "feature":
        host.enabled = False
    elif change == "safe":
        owner.safe = True
    else:
        owner.host = SimpleNamespace()
    send_task_instruction(window)
    assert not calls and REFUSED in notices
    assert (control.GetValue(), control.GetSelection()) == before
    assert lease.revoked and not lease.current()


def _revoke_by(change, owner, host, service):
    """The three ways a cached task loses its permission while it is open."""
    if change == "route":
        service.route_chosen()
    elif change == "feature":
        host.enabled = False  # the AI feature or its route switched off
    else:
        owner.safe = True  # Safe Mode


_REVOCATIONS = pytest.mark.parametrize("change", ["route", "feature", "safe"])


@_REVOCATIONS
def test_scheduled_effect_rechecks_exact_route_before_worker(monkeypatch, change):
    owner, host, service, lease = _lease(monkeypatch)
    pending = []
    effects = []
    window = SimpleNamespace(
        _hooks=SimpleNamespace(authorization=lease, submit=None),
        _host_bridge=SimpleNamespace(call=lambda callback, **kw: callback()),
        _task_worker_authorized=lambda: lease.current(),
    )
    AgentRuntimeMixin._submit_prepared_runtime(
        window,
        "fake task",
        lambda: effects.append("retained fake harness call"),
        on_success=lambda _: None,
        fallback_submit=lambda _name, work, **_: pending.append(work),
        on_failure=lambda _: None,
    )
    _revoke_by(change, owner, host, service)
    with pytest.raises(RuntimeError, match="permission changed"):
        pending[0]()
    assert effects == []


@_REVOCATIONS
def test_revoked_queue_cannot_feed_or_steer_and_keeps_waiting_text(monkeypatch, change):
    """No automatic follow-up send once revoked; the waiting message stays."""
    from quill.ui.agent_window_queue import AgentQueueMixin

    owner, host, service, lease = _lease(monkeypatch)
    window, calls, notices = actor()
    window._hooks.authorization = lease
    window._queue_feeds_engine = lambda: True
    window._steer_outcome = lambda *_: None
    window._host_bridge = SimpleNamespace(call=lambda callback, **kw: callback())
    session = SimpleNamespace(follow_up_source=None, steer_listener=None)
    AgentQueueMixin._attach_queue(window, session)
    window._queue.add("waiting")
    window._running = True
    window._runner = object()
    _revoke_by(change, owner, host, service)
    assert session.follow_up_source() is None
    AgentQueueMixin.steer(window)
    assert window.instruction.GetValue() == "Keep this instruction"
    assert not calls and REFUSED in notices
    assert [item.text for item in window._queue.items()] == ["waiting"]


def test_explicit_route_change_latches_before_deferred_stop(monkeypatch, wx_call_after):
    _, _, service, lease = _lease(monkeypatch)
    events = []

    class Window(AgentRuntimeMixin):
        def __init__(self):
            self._hooks = SimpleNamespace(authorization=lease)
            self._running = True

        def IsBeingDeleted(self):
            return False

        def _restore_unsent_authorization(self):
            events.append("restore")

        def _hold_queue(self):
            events.append("hold")

        def _stop_runtime(self):
            events.append("stop")

    window = Window()
    queue = []
    wx_call_after(queue.append)
    lease.bind(window._on_task_authorization_revoked)
    service.route_chosen()
    assert lease.revoked and not events and len(queue) == 1
    queue[0]()
    assert events == ["restore", "hold", "stop"]


def test_nested_plan_review_revocation_keeps_actual_pending_row(monkeypatch):
    from quill.core.ai.plan_first import PlanChoice
    from quill.ui import agent_window_plan
    from quill.ui.agent_plan_review import PlanReviewResult
    from quill.ui.agent_window import AgentWindow
    from tests.unit.ui.test_agent_window_plan_route import FakeHost

    _, _, service, lease = _lease(monkeypatch)
    host = FakeHost()
    host._model.start_turn("Inspect")
    AgentWindow._start(host, "Inspect")
    host._running = False
    snapshot = host._runner.plan_first.settle(completed=True, text="# Plan\n1. Read")
    assert snapshot
    assert host._review_pending_plan(SimpleNamespace(status="completed"))
    host._hooks.authorization = lease
    host._queue.add("Keep queued")
    host.instruction = SimpleNamespace(GetValue=lambda: "Keep draft")
    original = host.pending.waiting()[0]

    def review(_host, controller, reviewed, *_args, **kwargs):
        assert kwargs["still_current"]()
        service.route_chosen()
        assert not kwargs["still_current"]()
        # Even a stale result from the dialog cannot start execution.
        token = controller.decide(reviewed, PlanChoice.APPROVE_START, confirmed=True)
        return PlanReviewResult(PlanChoice.APPROVE_START, reviewed, token)

    monkeypatch.setattr(agent_window_plan, "show_agent_plan_review", review)
    host.review_plan()
    assert host.pending.waiting()[0] is original
    assert len(host.jobs) == 1
    assert host._runner.calls == [("plan", "Inspect")]
    assert host.instruction.GetValue() == "Keep draft"
    assert [row.text for row in host._queue.items()] == ["Keep queued"]
    assert host._runner.plan_first.review is snapshot


def test_actual_task_engine_retains_fake_harness_and_sticky_route_lease(monkeypatch):
    from quill.ui.hosted_ai_task_commands import AgentTaskMixin

    owner, _, service, _ = _lease(monkeypatch)
    effects = []
    harness = SimpleNamespace(run=lambda: effects.append("fake only"))
    service.request_connection = lambda *_: OWN_KEY
    service.agent_harness = lambda route: harness if route == OWN_KEY else None
    owner._ai_switched_on = lambda: True
    owner._ai_capable = lambda capability: capability == AGENT_TOOLS
    owner._ai_service = lambda: service
    owner._announce = lambda _: None
    assert AgentTaskMixin._ai_task_engine(owner) == (OWN_KEY, harness)
    retained = owner._selected_task_authorization
    service.route_chosen()
    assert retained.revoked and not retained.current()
    assert effects == []


@pytest.mark.parametrize("newer_draft", [False, True])
def test_revoked_before_worker_restores_reviewed_receipt_or_queues_without_overwrite(
    monkeypatch, newer_draft
):
    from quill.ui.agent_window_queue import AgentQueueMixin

    _, _, service, lease = _lease(monkeypatch)
    window, _, _ = actor()
    window._hooks.authorization = lease
    window._hold_queue = lambda: AgentQueueMixin._hold_queue(window)
    window._task_authorized = lambda **kw: AgentRuntimeMixin._task_authorized(window, **kw)
    window._restore_unsent_authorization = lambda: AgentRuntimeMixin._restore_unsent_authorization(
        window
    )
    control = window.instruction
    control.SetSelection(2, 5)
    receipt = window._draft_lease.capture()
    assert window._draft_lease.consume(receipt)
    AgentRuntimeMixin._authorization_remember(window, receipt.text, receipt=receipt)
    if newer_draft:
        control.ChangeValue("Newer draft")
    service.route_chosen()
    assert not AgentRuntimeMixin._task_worker_authorized(window)
    if newer_draft:
        assert control.GetValue() == "Newer draft"
        assert [row.text for row in window._queue.items()] == [receipt.text]
    else:
        assert control.GetValue() == receipt.text
        assert control.GetSelection() == receipt.selection
        assert not window._queue.items()


def test_explicit_revocation_closes_actual_tool_generation_before_ui_stop(monkeypatch, tmp_path):
    from quill.core.ai.family_tools import STALE_SENTENCE
    from tests.unit.core.ai.test_stale_result_guard import _Approver, _registry

    _, _, service, lease = _lease(monkeypatch)
    ran = []
    registry, log = _registry(tmp_path, ran)
    approver = _Approver()
    registry.gate.begin_task(approver)
    pending = []
    window = SimpleNamespace(
        _hooks=SimpleNamespace(authorization=lease, submit=None),
        _runner=SimpleNamespace(registry=registry),
        _host_bridge=SimpleNamespace(call=lambda callback, **kw: callback()),
        _task_worker_authorized=lambda: lease.current(),
    )
    AgentRuntimeMixin._submit_prepared_runtime(
        window,
        "fake task",
        lambda: None,
        on_success=lambda _: None,
        fallback_submit=lambda _name, work, **_: pending.append(work),
        on_failure=lambda _: None,
    )
    assert not registry.guard.closed
    assert registry.call("radio_schedule", {}).ok
    assert ran == ["scheduled"]
    before = registry.guard.generation
    service.route_chosen()
    assert registry.guard.closed and registry.guard.generation == before + 1
    assert registry.authorize("radio_schedule", {}) == (False, STALE_SENTENCE)
    result = registry.call("radio_schedule", {})
    assert not result.ok and result.text == STALE_SENTENCE
    assert ran == ["scheduled"]
    assert len([row for row in log.all() if row.kind == "stale_result_discarded"]) == 2
    with pytest.raises(RuntimeError, match="permission changed"):
        pending[0]()
    registry.gate.end_task()
