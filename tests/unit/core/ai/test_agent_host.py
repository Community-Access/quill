"""Actual shared TaskManager worker lifecycle, with no model/provider/network calls."""

from __future__ import annotations

import threading
import time
from datetime import UTC, datetime, timedelta

import pytest

from quill.core.ai.agent_host import AgentHost, TaskView, WorkerOutcome, WorkerRecord
from quill.core.ai.agent_lifecycle import TaskGroup
from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session, SessionState

_NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)


def _pump_until(host, condition):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        host.drain()
        if condition():
            return
        time.sleep(0.001)
    raise AssertionError("The worker did not reach the expected state.")


def _new_task(host, title="Project", close_idle=lambda: None):
    model = ConversationModel(Session(title=title))
    key = host.register(model, close_idle=close_idle)
    return model, host.attach(key)


def test_work_and_same_model_survive_view_detachment():
    host = AgentHost()
    model, view = _new_task(host)
    started, release = threading.Event(), threading.Event()
    owner = threading.get_ident()
    notices = []
    view.subscribe(notices.append)

    def worker(token, publish):
        assert threading.get_ident() != owner
        publish(WorkerRecord(RecordKind.STEP, "First step"))
        started.set()
        assert release.wait(5)
        token.raise_if_cancelled()
        publish(WorkerRecord(RecordKind.ANSWER, "Finished while detached"))
        return WorkerOutcome("completed")

    try:
        with pytest.raises(PermissionError):
            host.start(view.session_id, "Work", worker, owner_confirmed=False)
        assert not started.is_set()
        host.start(view.session_id, "Work", worker, owner_confirmed=True)
        assert started.wait(5)
        host.drain()
        parked = view.snapshot().turns[0].records[0].id
        with pytest.raises(ValueError):
            host.start(view.session_id, "Duplicate", worker, owner_confirmed=True)
        with pytest.raises(RuntimeError):
            host.close()
        with pytest.raises(ValueError):
            host.settle(view.session_id)
        with pytest.raises(ValueError):
            host.snooze(view.session_id, _NOW + timedelta(hours=1), now=_NOW)
        view.close()
        prior_count = len(notices)
        with pytest.raises(PermissionError):
            view.snapshot()
        with pytest.raises(PermissionError):
            TaskView(host, view.session_id).snapshot()
        release.set()
        _pump_until(host, lambda: model.session.state == SessionState.DONE)
        reopened = host.attach(view.session_id)
        snap = reopened.snapshot()
        assert not snap.running
        assert snap.session.id == view.session_id
        assert snap.turns[0].records[0].id == parked
        assert snap.turns[0].records[-1].full_text == "Finished while detached"
        assert snap.turns == model.turns
        assert len(notices) == prior_count
    finally:
        release.set()
        _pump_until(host, lambda: model.session.state != SessionState.WORKING)
        host.close()


def test_read_capability_scoped_and_owner_thread_only():
    host = AgentHost()
    _, first = _new_task(host)
    _, second = _new_task(host)
    errors = []

    def misuse():
        try:
            first.snapshot()
        except Exception as error:
            errors.append(error)

    thread = threading.Thread(target=misuse)
    thread.start()
    thread.join(5)
    assert not thread.is_alive()
    assert len(errors) == 1 and isinstance(errors[0], RuntimeError)
    assert first.session_id != second.session_id
    with pytest.raises(PermissionError):
        TaskView(host, second.session_id).snapshot()
    host.close()


def test_cooperative_stop_and_unsafe_write_finish_truthfully():
    host = AgentHost()
    _, view = _new_task(host)
    started, release = threading.Event(), threading.Event()

    def worker(token, _publish):
        started.set()
        assert release.wait(5)
        token.raise_if_cancelled()
        return WorkerOutcome("completed")

    key = view.session_id
    try:
        host.start(key, "Cancelable", worker, owner_confirmed=True)
        assert started.wait(5)
        with pytest.raises(PermissionError):
            host.stop(key, owner_confirmed=False)
        assert host.stop(key, owner_confirmed=True)
        assert view.snapshot().running
        release.set()
        _pump_until(host, lambda: not view.snapshot().running)
        assert view.snapshot().session.state == SessionState.STOPPED
        started.clear()
        release.clear()
        host.start(key, "Atomic write", worker, owner_confirmed=True, safe_to_cancel=False)
        assert started.wait(5)
        assert not host.stop(key, owner_confirmed=True)
        release.set()
        _pump_until(host, lambda: not view.snapshot().running)
        assert view.snapshot().session.state == SessionState.DONE
    finally:
        release.set()
        _pump_until(host, lambda: not view.snapshot().running)
        host.close()


def test_needs_you_and_limit_always_visible_and_never_auto_resume():
    host = AgentHost()
    model, view = _new_task(host)
    key = view.session_id

    def limit(_token, _publish):
        return WorkerOutcome("paused")

    host.toggle_pin(key)
    host.start(key, "Ask", limit, owner_confirmed=True)
    _pump_until(host, lambda: not view.snapshot().running)
    assert model.session.state == SessionState.AT_LIMIT
    assert view.snapshot().group == TaskGroup.NEEDS_YOU
    with pytest.raises(ValueError):
        host.start(key, "Auto retry", limit, owner_confirmed=True)
    with pytest.raises(ValueError):
        host.settle(key)
    with pytest.raises(ValueError):
        host.snooze(key, _NOW + timedelta(hours=1), now=_NOW)
    assert host.due(_NOW + timedelta(days=1)) == ()
    assert model.session.state == SessionState.AT_LIMIT
    host.close()


def test_settle_snooze_pin_order_and_due_reminder_are_presentation_only():
    host = AgentHost()
    closed = []
    _, first = _new_task(host, "First", lambda: closed.append("first"))
    _, second = _new_task(host, "Second")
    _, third = _new_task(host, "Third")
    host.toggle_pin(first.session_id)
    host.toggle_pin(second.session_id)
    host.toggle_pin(third.session_id)
    assert host.ordered_group(TaskGroup.PINNED) == (
        first.session_id,
        second.session_id,
        third.session_id,
    )
    host.settle(first.session_id)
    host.settle(first.session_id)
    assert closed == ["first"]
    assert first.snapshot().group == TaskGroup.SETTLED
    host.move_pin(third.session_id, 1)
    assert host.ordered_group(TaskGroup.PINNED) == (third.session_id, second.session_id)
    assert host.undo_arrange()
    assert host.ordered_group(TaskGroup.PINNED) == (second.session_id, third.session_id)
    with pytest.raises(ValueError):
        host.snooze(second.session_id, _NOW, now=_NOW)
    until = _NOW + timedelta(hours=1)
    host.snooze(second.session_id, until, now=_NOW)
    assert second.snapshot().group == TaskGroup.SNOOZED
    assert host.due(_NOW) == ()
    assert host.due(until) == (second.session_id,)
    assert host.due(until) == ()
    assert second.snapshot().group == TaskGroup.PINNED
    assert second.snapshot().turns == ()
    assert not second.snapshot().running
    host.close()


def test_failed_cleanup_does_not_settle():
    host = AgentHost()

    def fail():
        raise OSError("Close failed")

    _, view = _new_task(host, close_idle=fail)
    with pytest.raises(OSError):
        host.settle(view.session_id)
    assert view.snapshot().group == TaskGroup.ACTIVE
    host.close()


def test_worker_records_cannot_masquerade_as_approval_requests():
    with pytest.raises(ValueError):
        WorkerRecord(RecordKind.APPROVAL, "Allowed")
    with pytest.raises(ValueError):
        WorkerRecord(RecordKind.FILE_CHANGE, "Accepted")
    with pytest.raises(ValueError):
        WorkerOutcome("invented")


def test_worker_failure_does_not_expose_raw_exception():
    host = AgentHost()
    _, view = _new_task(host)

    def worker(_token, _publish):
        raise ValueError("secret")

    host.start(view.session_id, "Work", worker, owner_confirmed=True)
    _pump_until(host, lambda: not view.snapshot().running)
    assert view.snapshot().session.state == SessionState.STOPPED
    assert view.snapshot().turns[-1].records[-1].full_text == "The task failed."
    host.close()


def test_real_classic_and_answer_readers_keep_worker_metadata_and_hidden_activity():
    from quill.core.ai.answer_list import answer_rows, review_message
    from quill.ui.agent_views_host import AgentViewsHost

    host = AgentHost()
    model, view = _new_task(host)
    classic = []
    readers = AgentViewsHost(model, lambda row: classic.append(row.classic_text))
    finished = threading.Event()

    def worker(_token, publish):
        publish(WorkerRecord(RecordKind.STEP, "Invisible trace", visible=False))
        publish(
            WorkerRecord(
                RecordKind.ANSWER,
                "**Real answer**",
                speaker="Copilot",
                classic_text="Copilot: Real answer",
            )
        )
        finished.set()
        return WorkerOutcome("completed")

    try:
        host.start(view.session_id, "Do work", worker, owner_confirmed=True)
        assert finished.wait(5)
        # An actual bounded owner pump must not process the next event yet.
        assert host.drain(max_deliveries=1) == 1
        assert all(row.kind is not RecordKind.ANSWER for row in model.records)
        _pump_until(host, lambda: not view.snapshot().running)
        assert classic == ["You: Do work", "Copilot: Real answer"]
        assert model.messages() == [("You", "Do work"), ("Copilot", "**Real answer**")]
        row = answer_rows(model)[-1]
        assert "Copilot" in row.label and "Real answer" in row.label
        assert review_message(model, row.id).plain_text == "**Real answer**"
    finally:
        readers.close()
        _pump_until(host, lambda: not view.snapshot().running)
        host.close()


def test_detached_actual_approval_bridge_waits_and_explicit_stop_releases_it():
    from queue import SimpleQueue

    from quill.core.ai.approvals import ApprovalChoice, UiApprovalBridge
    from quill.core.ai.family_tools import FamilyTool

    host = AgentHost()
    model = ConversationModel(Session(title="Approval test"))
    posts = SimpleQueue()
    requests = []
    choices = []
    stop_calls = []

    def present(request):
        row = model.open_request(RecordKind.APPROVAL, request.summary)
        requests.append((row.id, request))

    bridge = UiApprovalBridge(post=posts.put, present=present)
    tool = FamilyTool("doc.test", "Test", lambda _args: "not called")

    def request_stop():
        stop_calls.append("stop")
        bridge.cancel()

    key = host.register(model, close_idle=lambda: None, request_stop=request_stop)
    view = host.attach(key)

    def worker(token, _publish):
        choices.append(bridge.ask(tool, "Approve exact test"))
        token.raise_if_cancelled()
        return WorkerOutcome("completed")

    try:
        host.start(key, "Ask first", worker, owner_confirmed=True)
        posts.get(timeout=5)()  # actual bridge owner-thread callback
        record_id, request = requests[0]
        assert not request.answered
        view.close()
        assert not request.answered and not stop_calls
        reopened = host.attach(key)
        assert reopened.snapshot().session.state == SessionState.NEEDS_YOU
        assert reopened.snapshot().turns[-1].records[-1].id == record_id
        assert host.stop(key, owner_confirmed=True)
        assert not host.stop(key, owner_confirmed=True)  # one actual broker stop
        assert stop_calls == ["stop"]
        _pump_until(host, lambda: not reopened.snapshot().running)
        assert choices == [ApprovalChoice.DENY]
        assert model.record(record_id).state.value == "declined"
        assert reopened.snapshot().session.state == SessionState.STOPPED
    finally:
        bridge.cancel()
        _pump_until(
            host, lambda: model.session.state not in (SessionState.WORKING, SessionState.NEEDS_YOU)
        )
        host.close()


def test_only_actual_owner_can_discard_a_held_instruction():
    host = AgentHost()
    model = ConversationModel()
    held = ["Ask later"]

    def discard():
        if not held:
            return False
        held.clear()
        return True

    key = host.register(model, close_idle=lambda: None, discard_hold=discard)
    view = host.attach(key)
    try:
        host.start(
            key, "Ask later", lambda _token, _publish: WorkerOutcome("paused"), owner_confirmed=True
        )
        _pump_until(host, lambda: not view.snapshot().running)
        assert model.session.state is SessionState.AT_LIMIT
        assert host.due(_NOW + timedelta(days=1)) == ()
        assert held == ["Ask later"]
        with pytest.raises(ValueError):
            host.start(key, "Do not retry", lambda *_: WorkerOutcome("done"), owner_confirmed=True)
        with pytest.raises(PermissionError):
            host.stop(key, owner_confirmed=False)
        assert host.stop(key, owner_confirmed=True)
        assert not held and model.session.state is SessionState.STOPPED
        assert not host.stop(key, owner_confirmed=True)
    finally:
        _pump_until(host, lambda: not view.snapshot().running)
        host.close()
