"""Count live callbacks through the menu and timer entry points."""

from types import SimpleNamespace
from unittest.mock import Mock

from quill.ui import ai_menu_setup, external_change_timer


def test_rebuild_keeps_two_ids_and_dispatches_to_current_controller(monkeypatch):
    from quill.core.ai import onboarding
    from quill.ui import ai_setup_wizard, local_ai_wizard

    ids = iter(range(100, 110))
    monkeypatch.setattr(ai_menu_setup, "wx", SimpleNamespace(NewIdRef=ids.__next__, EVT_MENU=1))
    monkeypatch.setattr(onboarding, "ai_needs_setup", lambda: False)
    calls = []
    monkeypatch.setattr(ai_setup_wizard, "run_ai_setup_wizard", calls.append)
    monkeypatch.setattr(local_ai_wizard, "run_local_ai_setup", calls.append)
    handlers = []
    frame = SimpleNamespace(Bind=lambda event, handler, id: handlers.append((id, handler)))
    rows = []
    menu = SimpleNamespace(Append=lambda key, label: rows.append(key))
    for version in range(3):
        current = SimpleNamespace(frame=frame, version=version)
        ai_menu_setup.append_ai_setup_items(current, menu)
    assert rows == [100, 101] * 3
    assert len(handlers) == 2
    for _, handler in handlers:
        handler(None)
    assert calls == [current, current]


def test_restart_leaves_one_watcher_and_ignores_a_queued_old_tick(monkeypatch):
    live = {}
    owner = SimpleNamespace(
        Bind=lambda event, handler, source: live.update({source: handler}),
        Unbind=lambda event, source: live.pop(source),
    )
    monkeypatch.setattr(
        external_change_timer, "wx", SimpleNamespace(Timer=lambda owner: Mock(), EVT_TIMER=1)
    )
    ticks = []
    timer = external_change_timer.ExternalChangeTimer(
        owner, lambda: ticks.append(1), interval=lambda: 500
    )
    timer.start()
    old = next(iter(live.values()))
    timer.stop()
    timer.start()
    timer.start()
    assert len(live) == 1
    old(None)
    assert ticks == []
    next(iter(live.values()))(None)
    assert ticks == [1]
    timer.stop()
    assert not live
