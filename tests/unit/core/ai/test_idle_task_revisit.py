"""Real AgentHost registration and exact existing-view leases, without a provider."""

from threading import Event

from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session

from quill.core.ai.agent_host import AgentHost, WorkerOutcome
from quill.core.ai.idle_task_revisit import IdleTaskRevisit


def make_task(host, registry, name, seen, available=lambda: True):
    model = ConversationModel(Session(title=name))
    host.register(model, close_idle=lambda: None)
    registry.register(
        model,
        available=available,
        focus_existing=lambda: seen.append(model.session.id) or True,
    )
    return model


def test_same_owner_exact_idle_revisit_only_explicit_and_never_starts_work():
    host = AgentHost()
    registry = IdleTaskRevisit(host)
    seen = []
    try:
        origin = make_task(host, registry, "First", seen)
        target = make_task(host, registry, "Second", seen)
        choices = registry.choices(origin)
        assert len(choices) == 1 and choices[0].target == target.session.id
        assert not seen
        assert not registry.revisit(origin, choices[0], owner_confirmed=False)
        assert not seen
        assert registry.revisit(origin, choices[0], owner_confirmed=True)
        assert seen == [target.session.id]
        assert not origin.turns and not target.turns
        view = host.attach(target.session.id)
        assert not view.snapshot().running
        view.close()
    finally:
        host.close()


def test_pending_new_turn_stale_registration_cross_owner_and_native_refusal():
    host = AgentHost()
    other = AgentHost()
    registry = IdleTaskRevisit(host)
    other_registry = IdleTaskRevisit(other)
    seen = []
    allowed = [True]
    try:
        origin = make_task(host, registry, "First", seen)
        target = make_task(host, registry, "Second", seen, lambda: allowed[0])
        foreign = make_task(other, other_registry, "Foreign", seen)
        choice = registry.choices(origin)[0]
        assert not registry.revisit(foreign, choice, owner_confirmed=True)
        assert not other_registry.revisit(foreign, choice, owner_confirmed=True)
        allowed[0] = False
        assert not registry.revisit(origin, choice, owner_confirmed=True)
        assert not registry.choices(origin)
        allowed[0] = True
        target.open_request(RecordKind.APPROVAL, "Waiting")
        assert not registry.choices(origin)
        assert not registry.revisit(origin, choice, owner_confirmed=True)
        target.finish("cancelled")
        choice = registry.choices(origin)[0]
        target.start_turn("A different turn")
        assert not registry.revisit(origin, choice, owner_confirmed=True)
        choice = registry.choices(origin)[0]
        registry.release(target.session.id)
        host.release(target.session.id)
        assert not registry.revisit(origin, choice, owner_confirmed=True)
        assert not seen
    finally:
        other.close()
        host.close()


def test_real_prepared_running_worker_is_not_revisitable():
    host = AgentHost()
    registry = IdleTaskRevisit(host)
    seen = []
    wait = Event()
    try:
        origin = make_task(host, registry, "First", seen)
        target = make_task(host, registry, "Second", seen)
        choice = registry.choices(origin)[0]

        def worker(_token, _publish):
            wait.wait(2)
            return WorkerOutcome("completed")

        host.start(target.session.id, "Synthetic local test", worker, owner_confirmed=True)
        assert not registry.choices(origin)
        assert not registry.revisit(origin, choice, owner_confirmed=True)
        assert not seen
    finally:
        wait.set()
        host.shutdown_application()
