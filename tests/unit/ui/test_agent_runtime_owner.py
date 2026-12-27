"""Real TaskManager and application owner pump, with no GUI/display or provider."""

from __future__ import annotations

import threading
from queue import SimpleQueue
from types import SimpleNamespace

from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.ui.agent_runtime_owner import AgentRuntimeOwner
from quill.ui.agent_runtime_window import AgentRuntimeMixin


class Controller(AgentRuntimeMixin):
    def __init__(self, owner):
        self._model = ConversationModel()
        self._hooks = SimpleNamespace(runtime_owner=owner, submit=None)
        self.halt_calls = 0
        self._register_runtime()

    def _halt(self):
        self.halt_calls += 1


def test_existing_prepared_turn_runs_once_and_app_pump_orders_real_completion():
    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    controller = Controller(owner)
    model = controller._model
    original = model.start_turn("Existing instruction", classic_text="You: Existing instruction")
    model.set_state(SessionState.WORKING)
    result = object()
    owner_thread = threading.get_ident()
    delivered = []

    def work():
        assert threading.get_ident() != owner_thread
        # This is the real pattern used by the current runner's wx.CallAfter.
        posts.put(lambda: model.append(RecordKind.ANSWER, "Final streamed event"))
        return result

    def settle(value):
        assert threading.get_ident() == owner_thread
        assert model.records[-1].full_text == "Final streamed event"
        delivered.append(value)
        model.finish("completed")

    def unexpected(*_args, **_kwargs):
        raise AssertionError("The app owner route must not use the fallback or fail.")

    try:
        controller._submit_prepared_runtime(
            "real-prepared-task",
            work,
            on_success=settle,
            on_failure=unexpected,
            fallback_submit=unexpected,
        )
        posts.get(timeout=5)()  # prior real model event
        posts.get(timeout=5)()  # completion pump
        assert delivered == [result]
        assert len(model.turns) == 1 and model.turns[0].records[0].id == original.id
        assert model.session.state is SessionState.DONE
        controller._release_runtime()
    finally:
        owner.close()


def test_explicit_stop_and_destroyed_controller_drop_late_completion():
    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    controller = Controller(owner)
    model = controller._model
    model.start_turn("Existing instruction")
    model.set_state(SessionState.WORKING)
    started, release = threading.Event(), threading.Event()
    delivered = []

    def work():
        started.set()
        assert release.wait(5)
        return "late result"

    try:
        controller._submit_prepared_runtime(
            "real-prepared-task",
            work,
            on_success=delivered.append,
            on_failure=delivered.append,
            fallback_submit=lambda *_: None,
        )
        assert started.wait(5)
        controller._stop_runtime()
        assert controller.halt_calls == 1
        controller._release_runtime()
        release.set()
        posts.get(timeout=5)()
        assert delivered == []
    finally:
        release.set()
        owner.close()


def test_application_shutdown_and_existing_custom_scheduler_are_safe():
    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    controller = Controller(owner)
    model = controller._model
    model.start_turn("Existing instruction")
    model.set_state(SessionState.WORKING)
    started, release = threading.Event(), threading.Event()
    delivered = []

    def work():
        started.set()
        assert release.wait(5)
        return "late result"

    try:
        controller._submit_prepared_runtime(
            "real-prepared-task",
            work,
            on_success=delivered.append,
            on_failure=delivered.append,
            fallback_submit=lambda *_: None,
        )
        assert started.wait(5)
        owner.close()  # actual app shutdown, nonblocking
        assert controller.halt_calls == 1
        assert not owner.stop(controller._runtime_key)
        assert delivered == []
    finally:
        release.set()
        owner.close()


def test_fast_next_prepared_turn_waits_for_its_own_posted_stream_event():
    posts = SimpleQueue()
    owner = AgentRuntimeOwner(posts.put)
    controller = Controller(owner)
    model = controller._model
    model.start_turn("One")
    model.set_state(SessionState.WORKING)
    second_returned = threading.Event()
    delivered = []

    def unexpected(*_args, **_kwargs):
        raise AssertionError("Unexpected fallback or failure")

    def finish_second(_result):
        assert model.records[-1].full_text == "Second streamed event"
        delivered.append("second")
        model.finish("completed")

    def work_second():
        posts.put(lambda: model.append(RecordKind.ANSWER, "Second streamed event"))
        second_returned.set()
        return "second result"

    def finish_first(_result):
        delivered.append("first")
        model.finish("completed")
        model.start_turn("Two")
        model.set_state(SessionState.WORKING)
        controller._submit_prepared_runtime(
            "next",
            work_second,
            on_success=finish_second,
            on_failure=unexpected,
            fallback_submit=unexpected,
        )
        assert second_returned.wait(5)

    try:
        controller._submit_prepared_runtime(
            "first",
            lambda: "first result",
            on_success=finish_first,
            on_failure=unexpected,
            fallback_submit=unexpected,
        )
        posts.get(timeout=5)()
        assert delivered == ["first"]
        posts.get(timeout=5)()
        posts.get(timeout=5)()
        assert delivered == ["first", "second"]
        assert len(model.turns) == 2 and model.session.state is SessionState.DONE
    finally:
        controller._release_runtime()
        owner.close()


def test_actual_parent_registration_is_shared_and_ignores_child_destroy():
    from quill.ui.agent_runtime_owner import runtime_for

    class Parent:
        def __init__(self):
            self.handlers = []

        def Bind(self, _event, handler):
            self.handlers.append(handler)

    parent = Parent()
    owner = runtime_for(parent)
    assert runtime_for(parent) is owner and len(parent.handlers) == 1
    skipped = []
    parent.handlers[0](
        SimpleNamespace(GetEventObject=lambda: object(), Skip=lambda: skipped.append(1))
    )
    assert not owner._closed
    parent.handlers[0](
        SimpleNamespace(GetEventObject=lambda: parent, Skip=lambda: skipped.append(1))
    )
    assert owner._closed and skipped == [1, 1]
