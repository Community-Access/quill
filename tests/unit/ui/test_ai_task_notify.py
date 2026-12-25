"""AI task notifications with a fake notifier transport (#2559).

The task windows and the notifier are real; the toast, the in-front test, Focus
Assist and quiet hours are patched where :mod:`quill.ui.ai_task_notify` asks them.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai import project_task_words as project_words  # noqa: E402
from quill.core.ai import task_notify  # noqa: E402
from quill.core.ai.approvals import ApprovalChoice  # noqa: E402
from quill.core.notifications import load_notifications  # noqa: E402
from quill.ui import agent_window as agent_module  # noqa: E402
from quill.ui import ai_task_notify as module  # noqa: E402


class _Note:
    def __init__(self, title: str, body: str, on_click: Any) -> None:
        self.title, self.body, self.on_click = title, body, on_click
        self.closed = False

    def Close(self) -> None:
        self.closed = True


class _Owner:
    """What an app's hosted-AI mixin answers, for one app."""

    def __init__(self, data_dir: Path, level: str = task_notify.LEVEL_NEEDS_YOU) -> None:
        self.host = SimpleNamespace(
            ai_agent_name="QUILL",
            settings=SimpleNamespace(notify_ai_task=level, toasts_enabled=True),
            data_dir=data_dir,
            save_settings=lambda: None,
        )
        self.cues: list[str] = []
        self.main = _Rising()

    def _ai_host(self) -> Any:
        return self.host

    def _ai_parent(self) -> Any:
        return self.main

    def _ai_cue(self, name: str) -> None:
        self.cues.append(name)


class _Rising:
    """A window that records being brought forward."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def __bool__(self) -> bool:
        return True

    def Iconize(self, _flag: bool) -> None:
        self.calls.append("Iconize")

    def Show(self) -> None:
        self.calls.append("Show")

    def Raise(self) -> None:
        self.calls.append("Raise")


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> SimpleNamespace:
    state = SimpleNamespace(in_front=False, accepts=True, held=False, toasts=[])

    def toast(title: str, body: str, **kwargs: Any) -> _Note:
        note = _Note(title, body, kwargs.get("on_click"))
        state.toasts.append(note)
        return note

    monkeypatch.setattr(module, "_in_front", lambda: state.in_front)
    monkeypatch.setattr(module, "_accepts", lambda: state.accepts)
    monkeypatch.setattr(module, "_held_back", lambda _kind: state.held)
    monkeypatch.setattr(module, "_show_toast", toast)
    monkeypatch.setattr(module, "_after", lambda fn, *args: fn(*args))
    state.owner = _Owner(tmp_path)
    state.notifier = module.TaskNotifier(state.owner)
    state.path = tmp_path / "notifications.json"
    return state


def _hooks(notifier: Any, said: list[str], **extra: Any) -> Any:
    return agent_module.AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
        notifier=notifier,
        **extra,
    )


class _Request:
    summary = "Replace the selection with a heading."
    answered = False  # as ApprovalRequest: Stop has not answered it

    def __init__(self) -> None:
        self.answers: list[Any] = []

    def answer(self, choice: Any) -> None:
        self.answers.append(choice)


class _Activate:
    def __init__(self, active: bool = True) -> None:
        self._active = active

    def Skip(self) -> None:
        pass

    def GetActive(self) -> bool:
        return self._active


def test_needs_you_outside_the_app_is_one_toast_per_turn(
    wx_session_app: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_module, "ask_approval", lambda *_a: ApprovalChoice.ONCE)
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        window._present(_Request())
        window._present(_Request())  # a second question in the same turn
        assert [(n.title, n.body) for n in world.toasts] == [
            ("AI task needs you", "Do a Document Task")
        ]
        assert world.owner.cues == ["question"]
        assert said == []  # nothing is ever spoken outside the app
        window._needs_you_told = False  # what the next turn's start does
        window._present(_Request())
        assert len(world.toasts) == 2
    finally:
        window.Destroy()


def test_in_front_and_level_off_give_nothing(wx_session_app: Any, world: Any) -> None:
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        world.in_front = True
        window._failed(RuntimeError("The connection dropped."))
        world.in_front = False
        world.owner.host.settings.notify_ai_task = task_notify.LEVEL_OFF
        window._failed(RuntimeError("The connection dropped."))
        assert world.toasts == []
        assert load_notifications(path=world.path) == []
    finally:
        window.Destroy()


def test_do_not_disturb_gives_no_toast_and_no_sound_but_keeps_the_record(
    wx_session_app: Any, world: Any
) -> None:
    world.accepts = False
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        window._failed(RuntimeError("The connection dropped."))
        assert world.toasts == [] and world.owner.cues == []
        notices = load_notifications(path=world.path)
        assert [(n.title, n.body, n.app) for n in notices] == [
            ("AI task stopped", "Do a Document Task", "QUILL")
        ]
        assert notices[0].category == "error"
    finally:
        window.Destroy()


def test_quiet_hours_hold_a_finished_turn_back_from_the_toast_only(
    wx_session_app: Any, world: Any
) -> None:
    world.owner.host.settings.notify_ai_task = task_notify.LEVEL_EVERY_TURN
    world.held = True
    assert world.notifier.tell(task_notify.EVENT_FINISHED, "Ask") is True
    assert world.toasts == []
    assert [n.title for n in load_notifications(path=world.path)] == ["AI task finished"]
    world.notifier.tell(task_notify.EVENT_NEEDS_YOU, "Ask")  # never held back
    assert [n.title for n in world.toasts] == ["AI task needs you"]


def test_finished_and_failed_turns_follow_the_level(wx_session_app: Any, world: Any) -> None:
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    done = SimpleNamespace(
        answer="", summary="Done. One heading added.", error="", status="completed"
    )
    try:
        window._finished(done)  # needs_you level: a finished turn is not news
        assert world.toasts == []
        world.owner.host.settings.notify_ai_task = task_notify.LEVEL_EVERY_TURN
        window._finished(done)
        window._finished(SimpleNamespace(answer="", summary="Stopped.", error="No access."))
        assert [n.title for n in world.toasts] == ["AI task finished", "AI task stopped"]
        # Each notice names the task only: no instruction, summary or document text.
        for notice in load_notifications(path=world.path):
            assert notice.body == "Do a Document Task"
            assert "heading" not in notice.message and "access" not in notice.message
    finally:
        window.Destroy()


def test_choosing_the_toast_raises_the_window_and_activation_closes_it(
    wx_session_app: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    raised: list[Any] = []
    real_rise = module.rise

    def rise(target: Any) -> bool:
        if isinstance(target, _Rising) or real_rise(target):
            raised.append(target)
            return True
        return False

    monkeypatch.setattr(module, "rise", rise)
    try:
        window._failed(RuntimeError("x"))
        note = world.toasts[-1]
        note.on_click()
        assert raised == [window] and note.closed
        window._failed(RuntimeError("x"))
        again = world.toasts[-1]
        window._on_notice_activate(_Activate())
        assert again.closed
    finally:
        world.notifier.forget(window)  # what its EVT_WINDOW_DESTROY does
        window.Destroy()
    # The window has gone: choosing a notice for it brings the app forward.
    raised.clear()
    target = load_notifications(path=world.path)[-1].target
    assert module.open_target(SimpleNamespace(), target) is True
    assert raised == [world.owner.main]


def test_stop_closes_the_toast(wx_session_app: Any, world: Any) -> None:
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        window._failed(RuntimeError("x"))
        window.stop()
        assert world.toasts[-1].closed
    finally:
        window.Destroy()


def test_answering_marks_the_notice_read(
    wx_session_app: Any, world: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(agent_module, "ask_approval", lambda *_a: ApprovalChoice.DENY)
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        window._present(_Request())
        notices = load_notifications(path=world.path)
        assert len(notices) == 1 and notices[0].read is True
        assert _Request.summary not in notices[0].message
        assert world.toasts[-1].closed
    finally:
        window.Destroy()


def test_a_notice_from_another_app_says_which_app(world: Any) -> None:
    said: list[str] = []
    target = "ai-task:Quill Weather|w99"
    assert module.open_target(SimpleNamespace(_announce=said.append), target) is True
    assert said == ["Quill Weather ran that task. Switch to Quill Weather to see it."]
    assert module.open_target(SimpleNamespace(), "show:abc") is False


def test_project_task_outside_quill_toasts_and_says_waiting_on_return(
    wx_session_app: Any, world: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.ui import project_task_window as project_module
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow, _Waiting

    wx_call_after()  # inline
    front = {"value": False}
    monkeypatch.setattr(project_module, "_app_in_front", lambda: front["value"])
    said: list[str] = []
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="quill",
        notifier=world.notifier,
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        monkeypatch.setattr(window, "IsActive", lambda: False)
        window.present(_Waiting(lambda: "yes", "no"))
        window.present(_Waiting(lambda: "yes", "no"))
        assert said == []  # outside QUILL: nothing spoken (5.3)
        assert [(n.title, n.body) for n in world.toasts] == [("Project task needs you", "quill")]
        # Back in QUILL, elsewhere than the task: said once, then not again.
        front["value"] = True
        window._on_app_activate(_Activate())
        window._on_app_activate(_Activate())
        assert said == [project_words.WAITING_ELSEWHERE]
        # In the window, the questions are asked and the notice is read.
        for waiting in list(window._present_next):
            window._ask_now(waiting)
        assert all(n.read for n in load_notifications(path=world.path))
    finally:
        window.Destroy()


def test_one_shot_requests_tell_once_on_success_and_failure(world: Any) -> None:
    from quill.ui.hosted_ai_service_requests import AiRequestMixin

    world.owner.host.settings.notify_ai_task = task_notify.LEVEL_EVERY_TURN
    service = AiRequestMixin()
    service.task_notifier = world.notifier  # type: ignore[attr-defined]
    got: list[Any] = []
    done, failed = service._notifying("Summarize", True, got.append, got.append)
    done("The answer.")
    failed("It did not work.")
    assert got == ["The answer.", "It did not work."]
    assert [(n.title, n.body) for n in world.toasts] == [
        ("AI task finished", "Summarize"),
        ("AI task stopped", "Summarize"),
    ]
    quiet_done, _ = service._notifying("Watch", False, got.append, got.append)
    quiet_done("x")
    assert len(world.toasts) == 2  # an automatic request is not a task


def test_level_lives_in_settings_or_the_store(tmp_path: Path, monkeypatch: Any) -> None:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    editor = SimpleNamespace(
        ai_agent_name="QUILL", settings=SimpleNamespace(notify_ai_task="off"), saved=[]
    )
    editor.save_settings = lambda: editor.saved.append(True)
    module.set_level(editor, task_notify.LEVEL_EVERY_TURN)
    assert editor.settings.notify_ai_task == "every_turn" and editor.saved
    app = SimpleNamespace(ai_agent_name="Quill Weather", settings=SimpleNamespace())
    assert module.level_for(app) == task_notify.LEVEL_OFF
    module.set_level(app, task_notify.LEVEL_NEEDS_YOU)
    assert module.level_for(app) == task_notify.LEVEL_NEEDS_YOU
    assert task_notify.load_level(tmp_path, "Quill Weather") == task_notify.LEVEL_NEEDS_YOU


def test_a_background_turn_is_not_spoken_until_the_person_comes_back(
    wx_session_app: Any, world: Any, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.ui import agent_window_notices

    wx_call_after()  # inline
    front = {"value": False}
    monkeypatch.setattr(agent_window_notices, "_app_in_front", lambda: front["value"])
    said: list[str] = []
    window = agent_module.AgentWindow(None, _hooks(world.notifier, said))
    try:
        window._failed(RuntimeError("The connection dropped."))
        assert said == []  # another program is in front: nothing is spoken (5.3)
        assert "Stopped." in window.status.GetValue()
        front["value"] = True
        window._on_return(_Activate())
        window._on_return(_Activate())
        assert said == ["The connection dropped."]  # once, on coming back
    finally:
        window.Destroy()


def test_an_old_notice_never_names_a_window_of_this_run(world: Any) -> None:
    window = _Rising()
    key = world.notifier.key_for(window)
    assert key.startswith(module._RUN + "-")
    said: list[str] = []
    world.owner._announce = said.append
    assert world.notifier.open("w1") is True  # a key from an earlier run
    assert world.owner.main.calls and said == [module.WINDOW_CLOSED]
