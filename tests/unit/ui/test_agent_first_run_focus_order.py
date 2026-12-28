"""The first-run agent chooser opens only after the task window has taken focus.

Seen live in QUILL Lite (2026-12-27): Ctrl+3 opened Do a Document Task, the
first-run chooser appeared over it, and the foreground stayed on the task
window the modal had just disabled. Nothing had focus and Escape did nothing.
EVT_SHOW fires inside ``Show()``, so a chooser queued once ran before the
window's own ``take_focus``; that call, made from inside the chooser's modal
loop, activated the disabled window.
"""

from __future__ import annotations

from collections import deque
from types import SimpleNamespace

from quill.ui import agent_learning_host


def _drain(queue: deque) -> None:
    while queue:
        fn, args, kwargs = queue.popleft()
        fn(*args, **kwargs)


def _view(events: list[str]):
    bound = {}
    window = SimpleNamespace(
        IsShownOnScreen=lambda: False,
        Bind=lambda _event, handler: bound.setdefault("show", handler),
        _running=False,
        _busy=False,
    )
    view = SimpleNamespace(window=window, _closed=False)
    hooks = SimpleNamespace(settings=SimpleNamespace(agent_first_run_seen=False))
    return view, hooks, bound


def test_the_chooser_opens_after_the_window_takes_focus(monkeypatch, wx_call_after):
    events: list[str] = []
    queue: deque = deque()
    wx_call_after(lambda fn, *a, **k: queue.append((fn, a, k)))
    view, hooks, bound = _view(events)
    monkeypatch.setattr(agent_learning_host, "can_switch_guided", lambda *_: True)
    monkeypatch.setattr(
        agent_learning_host,
        "open_learning",
        lambda *_a, **_k: events.append("chooser"),
    )
    agent_learning_host.install_first_run(view, hooks)
    view.window.IsShownOnScreen = lambda: True

    # What Show() does: EVT_SHOW first, then the opener queues take_focus.
    event = SimpleNamespace(
        GetEventObject=lambda: view.window, IsShown=lambda: True, Skip=lambda: None
    )
    bound["show"](event)
    queue.append((lambda: events.append("take_focus"), (), {}))
    _drain(queue)

    assert events == ["take_focus", "chooser"]


def test_an_already_shown_window_also_waits_for_its_focus(monkeypatch, wx_call_after):
    events: list[str] = []
    queue: deque = deque()
    wx_call_after(lambda fn, *a, **k: queue.append((fn, a, k)))
    view, hooks, _bound = _view(events)
    view.window.IsShownOnScreen = lambda: True
    monkeypatch.setattr(agent_learning_host, "can_switch_guided", lambda *_: True)
    monkeypatch.setattr(
        agent_learning_host,
        "open_learning",
        lambda *_a, **_k: events.append("chooser"),
    )
    agent_learning_host.install_first_run(view, hooks)
    queue.append((lambda: events.append("take_focus"), (), {}))
    _drain(queue)

    assert events == ["take_focus", "chooser"]
