"""Actual stored-row dispatch, app-owned opt-in timer, generic notices."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest

from quill.core.ai import sessions
from quill.core.ai.agent_saved_session_index import saved_chats
from quill.ui import ai_task_notify, hosted_ai_saved_chats
from quill.ui.saved_placement_owner import SavedPlacementOwner


class Timer:
    def __init__(self, _parent):
        self.running = False
        self.starts = []

    def IsRunning(self):
        return self.running

    def Start(self, ms):
        self.running = True
        self.starts.append(ms)

    def Stop(self):
        self.running = False


def test_app_owner_timer_and_native_selected_identity_dispatch(tmp_path, monkeypatch):
    first = sessions.record_exchange(None, "First private question", "Answer", directory=tmp_path)
    second = sessions.record_exchange(None, "Second private question", "Answer", directory=tmp_path)
    assert first and second
    now = [datetime(2026, 12, 26, 20, tzinfo=UTC)]
    enabled = [False]
    opened = [frozenset()]
    notices = []
    parent = SimpleNamespace(Bind=lambda *_args: None)
    owner = SavedPlacementOwner(
        parent,
        tmp_path,
        open_ids=lambda: opened[0],
        enabled=lambda: enabled[0],
        notify=notices.append,
        clock=lambda: now[0],
        timer_factory=Timer,
        post=lambda fn, *args: fn(*args),
        submit=lambda work: work(),
    )
    assert not owner._timer.running
    with pytest.raises(PermissionError):
        owner.edit(first.session_id, "hour")
    enabled[0] = True
    owner.configure()
    assert owner._timer.starts == [60_000]
    row = next(
        row
        for row in sessions.list_sessions(directory=tmp_path)
        if row.session_id == first.session_id
    )
    changed = []
    focus = []
    announced = []

    class Choice:
        def __init__(self, _parent, _message, _title, choices):
            self.choices = choices

        def GetSelection(self):
            return self.choices.index("Snooze one hour")

        def Destroy(self):
            pass

    monkeypatch.setattr(hosted_ai_saved_chats.wx, "SingleChoiceDialog", Choice)
    monkeypatch.setattr(hosted_ai_saved_chats, "apply_modal_ids", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        hosted_ai_saved_chats, "show_modal_dialog", lambda *_: hosted_ai_saved_chats.wx.ID_OK
    )
    dialog = SimpleNamespace(
        _current=lambda: row,
        _placement_owner=owner,
        _announce=announced.append,
        _refresh=lambda **kwargs: changed.append(kwargs),
        _list=SimpleNamespace(SetFocus=lambda: focus.append(True)),
    )
    hosted_ai_saved_chats.SavedConversationsDialog._on_placement(dialog)
    assert changed == [{"identity": first.session_id}] and focus == [True]
    by_id = {item.session_id: item for item in saved_chats(tmp_path)}
    assert by_id[first.session_id].placement.snoozed_until == now[0] + timedelta(hours=1)
    assert by_id[second.session_id].placement.snoozed_until is None
    assert hosted_ai_saved_chats._placement_band(sessions.list_sessions(directory=tmp_path)[0]) in (
        1,
        3,
    )
    now[0] += timedelta(hours=1)
    opened[0] = frozenset({first.session_id})
    owner._tick()
    assert not notices
    opened[0] = frozenset()
    owner._tick()
    owner._tick()
    assert notices == [1]
    enabled[0] = False
    owner._tick()
    assert not owner._timer.running
    owner.close()
    enabled[0] = True
    owner.configure()
    assert not owner._timer.running


def test_notification_contains_no_saved_title_and_never_speaks_in_background(monkeypatch):
    notices, spoken, toasts = [], [], []
    host = SimpleNamespace(_announce=spoken.append)
    notifier = SimpleNamespace(
        level=lambda: "needs_you",
        _record=lambda key, notice: notices.append((key, notice)),
        _owner=host,
        _toasts_on=lambda: True,
        _main_window=lambda: None,
        close=lambda _key: None,
        _live={},
    )
    monkeypatch.setattr(ai_task_notify, "_in_front", lambda: False)
    monkeypatch.setattr(ai_task_notify, "_accepts", lambda: True)
    monkeypatch.setattr(ai_task_notify, "_held_back", lambda _kind: False)
    monkeypatch.setattr(
        ai_task_notify, "_show_toast", lambda title, body, **_kw: toasts.append((title, body))
    )
    ai_task_notify.TaskNotifier.saved_reminder_due(notifier, 2)
    assert not spoken and len(notices) == len(toasts) == 1
    assert notices[0][1].body == "2 saved conversations are ready to revisit."
    assert not notices[0][1].target
    monkeypatch.setattr(ai_task_notify, "_in_front", lambda: True)
    ai_task_notify.TaskNotifier.saved_reminder_due(notifier, 1)
    assert len(spoken) == 1 and len(toasts) == 1
    notifier.level = lambda: "off"
    ai_task_notify.TaskNotifier.saved_reminder_due(notifier, 1)
    assert len(notices) == 2


def test_real_binding_keeps_one_app_owner_and_checks_existing_opt_in(tmp_path, monkeypatch):
    from quill.ui import saved_placement_owner as module

    created = []
    configured = []
    enabled = ["off"]
    parent = SimpleNamespace(Bind=lambda *_: None)
    host = SimpleNamespace(_ai_parent=lambda: parent)
    notifier = SimpleNamespace(level=lambda: enabled[0], saved_reminder_due=lambda _count: None)
    monkeypatch.setattr(ai_task_notify, "notifier_for", lambda _host: notifier)

    def factory(actual_parent, directory, **kwargs):
        created.append((actual_parent, directory, kwargs))
        return SimpleNamespace(configure=lambda: configured.append(True))

    monkeypatch.setattr(module, "SavedPlacementOwner", factory)
    first, second = SimpleNamespace(_store=tmp_path), SimpleNamespace(_store=tmp_path)
    assert module.bind_saved_placement_owner(host, first)
    assert module.bind_saved_placement_owner(host, second)
    assert first._saved_placement_owner is second._saved_placement_owner
    assert len(created) == 1 and configured == [True]
    actual_parent, directory, args = created[0]
    assert actual_parent is parent and directory == tmp_path and not args["enabled"]()
    enabled[0] = "needs_you"
    assert args["enabled"]()


def test_due_scan_cannot_claim_after_opt_out_or_owner_close(tmp_path):
    previous = sessions.record_exchange(None, "Question", "Answer", directory=tmp_path)
    assert previous is not None
    now = [datetime(2026, 12, 26, 20, tzinfo=UTC)]
    enabled = [True]
    queued, posted, notices = [], [], []
    owner = SavedPlacementOwner(
        SimpleNamespace(Bind=lambda *_: None),
        tmp_path,
        open_ids=frozenset,
        enabled=lambda: enabled[0],
        notify=notices.append,
        clock=lambda: now[0],
        timer_factory=Timer,
        submit=queued.append,
        post=lambda fn, *args: posted.append((fn, args)),
    )
    owner.edit(previous.session_id, "hour")
    now[0] += timedelta(hours=1)
    owner._tick()
    owner._tick()
    assert len(queued) == 1
    queued.pop()()
    enabled[0] = False
    fn, args = posted.pop()
    fn(*args)
    assert not notices and saved_chats(tmp_path)[0].placement.snoozed_until is not None
    enabled[0] = True
    owner.configure()
    owner._tick()
    queued.pop()()
    owner.close()
    fn, args = posted.pop()
    fn(*args)
    assert not notices and saved_chats(tmp_path)[0].placement.snoozed_until is not None


def test_binding_without_actual_saved_store_keeps_legacy_opener_usable():
    from quill.ui.saved_placement_owner import bind_saved_placement_owner

    # A frame adapter with no store must not register timers or ask for an
    # app owner; ordinary hosted startup and Find continue unchanged.
    assert not bind_saved_placement_owner(SimpleNamespace(), SimpleNamespace())
    assert not bind_saved_placement_owner(SimpleNamespace(), SimpleNamespace(_store=None))
