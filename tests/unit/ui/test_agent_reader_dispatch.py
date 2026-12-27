"""Reader lifetimes must survive actual model callback reentrancy."""

from quill.core.ai.conversation_model import ConversationModel, EventKind, ModelEvent, RecordKind
from quill.ui.agent_views_host import AgentViewsHost, ReaderDispatch, ViewPosition


def _answer(model, text):
    return model.append(RecordKind.ANSWER, text, classic_text=text)


def test_detached_subscriber_in_actual_model_notification_snapshot_cannot_run():
    model = ConversationModel()
    dispatch = ReaderDispatch(model)
    delivered = []

    def earlier(_event):
        detach()

    unsubscribe = model.subscribe(earlier)
    _, detach = dispatch.subscribe(delivered.append)
    _answer(model, "Late")
    assert not delivered
    assert len(model._subscribers) == 1
    unsubscribe()
    _, detach = dispatch.subscribe(delivered.append)
    current = _answer(model, "Current")
    assert delivered[-1].record_ids == (current.id,)
    detach()
    dispatch.close()
    assert not model._subscribers


def test_reinitialized_host_cannot_receive_old_classic_or_panel_callback():
    old, new = ConversationModel(), ConversationModel()
    classic, panels = [], []
    host = None

    def reset(_event):
        host.close()
        host.__init__(new, classic.append)

    unsubscribe = old.subscribe(reset)
    host = AgentViewsHost(old, classic.append)
    host.attach(panels.append)
    panels.clear()
    _answer(old, "Old, now retired")
    assert not classic and not panels
    assert len(old._subscribers) == 1
    unsubscribe()
    new_record = _answer(new, "Current")
    assert classic == [new_record]
    host.close()
    assert not new._subscribers


def test_close_inside_classic_batch_cannot_render_later_records():
    model = ConversationModel()
    first = _answer(model, "First")
    second = _answer(model, "Second")
    shown = []
    host = None

    def classic(record):
        shown.append(record)
        host.close()

    host = AgentViewsHost(model, classic)
    model._notify(ModelEvent(EventKind.APPENDED, (first.id, second.id)))
    assert shown == [first]
    assert not model._subscribers


def test_close_during_replay_prevents_state_replay_and_restore():
    model = ConversationModel()
    host = AgentViewsHost(model, lambda _record: None)
    events = []
    restored = []

    def show(event):
        events.append(event)
        host.close()

    host.switch_view(show, capture=ViewPosition, restore=restored.append)
    assert [event.kind for event in events] == [EventKind.APPENDED]
    assert not restored
    assert not model._subscribers
    host.attach(events.append)
    _answer(model, "Late")
    assert len(events) == 1


def test_ordinary_switch_retains_position_and_only_current_reader_updates():
    model = ConversationModel()
    host = AgentViewsHost(model, lambda _record: None)
    first, second, restored = [], [], []
    position = ViewPosition("record", "messages", 3, (1, 3))
    host.switch_view(first.append, capture=lambda: position, restore=restored.append)
    host.switch_view(second.append, capture=ViewPosition, restore=restored.append)
    assert restored[-1] == position
    old_count = len(first)
    answer = _answer(model, "Current")
    assert len(first) == old_count
    assert second[-1].record_ids == (answer.id,)
    assert len(model._subscribers) == 2
    host.close()
    assert not model._subscribers


def test_reentrant_real_look_switch_retires_old_panel_dispatch():
    model = ConversationModel()
    old, new = [], []
    host = AgentViewsHost(model, lambda _record: None)

    def switch(_event):
        host.switch_view(new.append, capture=ViewPosition, restore=lambda _position: None)

    unsubscribe = model.subscribe(switch)
    host.switch_view(old.append, capture=ViewPosition, restore=lambda _position: None)
    old_count = len(old)
    record = _answer(model, "Switch during notification")
    assert len(old) == old_count
    assert new[0].record_ids == (record.id,)
    assert [event.kind for event in new] == [EventKind.APPENDED, EventKind.STATE_CHANGED]
    unsubscribe()
    host.close()
    assert not model._subscribers
