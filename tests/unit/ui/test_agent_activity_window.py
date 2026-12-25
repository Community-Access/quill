"""Agent Activity and Answer Waiting Request (#2576): the window and its keys."""

from __future__ import annotations

from typing import Any

import pytest
import wx

from quill.core.ai import activity_stream as streams
from quill.core.ai.activity_stream import ActivityStream, PendingQueue
from quill.ui.agent_activity_window import (
    ALREADY_ANSWERED,
    FOCUS_WAITING,
    NO_ANSWER_YET,
    ActivityFrame,
    ActivityHooks,
)


class _World:
    def __init__(self) -> None:
        self.stream = ActivityStream()
        self.pending = PendingQueue()
        self.said: list[str] = []
        self.answered: list[Any] = []
        self.calls: list[str] = []
        self.documents: list[tuple[str, str]] = []
        self.frames: list[ActivityFrame] = []

    def hooks(self, **kwargs: Any) -> ActivityHooks:
        return ActivityHooks(
            announce=self.said.append,
            stream=lambda: self.stream,
            pending=lambda: self.pending,
            answer=self._answer,
            status=lambda: "Working on turn 1.",
            stop=lambda: self.calls.append("stop"),
            redirect=lambda: self.calls.append("redirect"),
            open_document=lambda title, text: self.documents.append((title, text)),
            go_back=lambda: self.calls.append("back"),
            task="Do a Project Task",
            **kwargs,
        )

    def _answer(self, item: Any) -> None:
        self.answered.append(item)
        self.pending.resolve(item, "Allowed once.")

    def make(self, **kwargs: Any) -> ActivityFrame:
        focus = kwargs.pop("focus", "activity")
        frame = ActivityFrame(None, self.hooks(**kwargs), focus=focus)
        self.frames.append(frame)
        return frame


@pytest.fixture
def world(wx_session_app: Any):
    made = _World()
    yield made
    for frame in made.frames:
        if frame:
            frame.Destroy()


def test_opening_lists_both_records_and_says_nothing(world: _World) -> None:
    world.stream.begin_turn("Add a flag.")
    world.stream.add(streams.ACTION, "Reading cli.py")
    world.pending.add("Run pytest -q in proj?")

    frame = world.make(focus=FOCUS_WAITING)

    assert frame.waiting.GetStrings() == ["Waiting for you: Run pytest -q in proj?"]
    assert frame.activity.GetStrings() == [
        "Turn 1. You asked: Add a flag.",
        "Turn 1. Action: Reading cli.py",
    ]
    assert frame.waiting.GetSelection() == 0  # the request's sentence is under the cursor
    assert frame._focus_target is frame.waiting
    assert world.said == []  # no spoken title: the reader says the window and the row


def test_two_requests_are_answered_in_queue_order_without_moving_the_cursor(
    world: _World,
) -> None:
    world.pending.add("Run pytest -q in proj?")
    world.pending.add("Review 2 changed files.")
    frame = world.make(focus=FOCUS_WAITING)
    frame.waiting.SetSelection(0)

    frame.answer()

    assert [item.sentence for item in world.answered] == ["Run pytest -q in proj?"]
    assert frame.waiting.GetSelection() == 0  # the row stays; only its words change
    assert frame.waiting.GetStrings() == [
        "Answered: Run pytest -q in proj? Allowed once.",
        "Waiting for you: Review 2 changed files.",
    ]
    frame.go_to_pending()
    assert frame.waiting.GetSelection() == 1
    frame.answer()
    assert [item.sentence for item in world.answered][-1] == "Review 2 changed files."
    # Never disabled: a button that goes dead under focus throws the reader off it.
    assert frame.answer_button.IsEnabled()
    frame.answer()
    assert world.said == [ALREADY_ANSWERED]


def test_a_new_request_joins_the_end_and_the_selection_does_not_move(world: _World) -> None:
    world.pending.add("Run pytest -q in proj?")
    world.stream.begin_turn("Add a flag.")
    frame = world.make(focus=FOCUS_WAITING)
    frame.activity.SetSelection(0)

    world.pending.add("Continue after 40 steps?")
    world.stream.add(streams.ACTION, "Running pytest")
    frame.refresh()

    assert frame.waiting.GetCount() == 2 and frame.waiting.GetSelection() == 0
    assert frame.activity.GetCount() == 2 and frame.activity.GetSelection() == 0
    assert world.said == []  # the lists fill in silently


def test_an_answered_request_is_not_answered_twice(world: _World) -> None:
    item = world.pending.add("Run pytest -q in proj?")
    frame = world.make(focus=FOCUS_WAITING)
    world.pending.resolve(item, "Not allowed.")
    frame.refresh()

    frame.answer()

    assert world.answered == [] and world.said == [ALREADY_ANSWERED]


def test_with_nothing_waiting_the_jump_says_so_once(world: _World) -> None:
    frame = world.make()

    frame.go_to_pending()

    assert world.said == [streams.NOTHING_WAITING]


def test_opened_on_the_outline_the_waiting_list_still_has_its_request_selected(
    world: _World,
) -> None:
    """Alt+Shift+7 with something waiting: Answer acts on the request, never "nothing"."""
    world.pending.add("Run pytest -q in proj?")
    world.stream.begin_turn("Add a flag.")
    frame = world.make()  # focus on Activity

    assert frame.waiting.GetSelection() == 0
    frame.answer()

    assert [item.sentence for item in world.answered] == ["Run pytest -q in proj?"]
    assert world.said == []


def test_stop_says_where_the_task_now_stands_and_go_back_needs_somewhere_to_go(
    world: _World,
) -> None:
    world.pending.add("Run pytest -q in proj?")
    frame = world.make(can_go_back=lambda: False)

    frame.stop()
    frame.go_back()  # opened another way: goes to what is waiting, not to a window

    assert world.calls == ["stop"] and world.said == ["Working on turn 1."]
    assert frame.waiting.GetSelection() == 0


def test_closing_returns_to_the_task_window_that_opened_it(
    world: _World, wx_call_after: Any
) -> None:
    raised: list[str] = []
    posted: list[Any] = []
    wx_call_after(lambda fn, *args: posted.append((fn, args)))

    class _TaskWindow:
        def __bool__(self) -> bool:
            return True

        def Raise(self) -> None:
            raised.append("task")

    frame = world.make()
    frame.return_to = _TaskWindow()

    frame.Close()
    for fn, args in posted:
        fn(*args)

    assert raised == ["task"]


def test_jump_to_the_latest_answer(world: _World) -> None:
    frame = world.make()
    frame.go_to_latest_answer()
    assert world.said == [NO_ANSWER_YET]

    world.stream.begin_turn("Add a flag.")
    world.stream.add(streams.ANSWER, "I added the flag.")
    world.stream.add(streams.OUTCOME, "Turn 1 is done.")
    frame.refresh()
    frame.go_to_latest_answer()

    assert frame.activity.GetString(frame.activity.GetSelection()) == (
        "Turn 1. Answer: I added the flag."
    )
    assert world.said == [NO_ANSWER_YET]  # the reader says the row; the app adds nothing


def test_repeat_status_stop_redirect_and_back(world: _World) -> None:
    frame = world.make(back_key="Alt+Shift+3")

    frame.repeat_status()
    for label in ("S&top", "&Redirect", "Go &Back"):
        button = next(
            child
            for child in _descendants(frame)
            if isinstance(child, wx.Button) and child.GetLabel() == label
        )
        button.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))

    assert world.said == ["Working on turn 1.", "Working on turn 1."]  # the status, and Stop's
    assert world.calls == ["stop", "redirect", "back"]
    assert frame.GetAcceleratorTable().IsOk()  # the same chord, pressed here, goes back


def test_the_outline_opens_as_a_document_with_headings(world: _World) -> None:
    world.stream.begin_turn("Add a flag.")
    world.stream.add(streams.ANSWER, "I added the flag.")
    frame = world.make()

    frame.open_document()

    title, text = world.documents[0]
    assert title == "Do a Project Task: activity"
    assert "## Turn 1" in text and "### Answer" in text


def test_every_control_has_f1_help_and_no_two_share_an_access_key(world: _World) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    frame = world.make()
    assert frame.GetHelpText()
    letters: list[str] = []
    for control in _descendants(frame):
        if isinstance(control, (wx.ListBox, wx.Button)):
            assert control.GetHelpText(), control.GetLabel() or control.GetName()
        label = control.GetLabel() if isinstance(control, (wx.Button, wx.StaticText)) else ""
        if "&" in label:
            letters.append(label[label.index("&") + 1].lower())
    assert len(letters) == len(set(letters)), letters


def _descendants(window: wx.Window) -> list[wx.Window]:
    found: list[wx.Window] = []
    for child in window.GetChildren():
        found.append(child)
        found.extend(_descendants(child))
    return found


# -- the task windows fill the records in ------------------------------------------------ #


def test_a_project_request_waits_in_the_queue_and_is_answered_from_the_list(
    wx_session_app: Any,
) -> None:
    """Asked while the person is elsewhere: a row, answerable from Agent Activity."""
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow, _Waiting

    said: list[str] = []
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    opened: list[str] = []
    try:
        first = _Waiting(lambda: opened.append("first") or "once", "deny", "Run pytest -q in proj?")
        second = _Waiting(lambda: opened.append("second") or True, False, "Continue?")
        window.present(first)  # the window is not in front: both wait
        window.present(second)

        assert window.pending.rows() == [
            "Waiting for you: Run pytest -q in proj?",
            "Waiting for you: Continue?",
        ]
        assert opened == []  # listed, never answered for the person

        window.answer_pending(first.item)
        # Closing the question activates this window; the other must stay queued.
        assert window._present_next == [second]

        assert opened == ["first"] and first.future.result() == "once"
        assert window.pending.rows() == [
            "Answered: Run pytest -q in proj? Allowed once.",
            "Waiting for you: Continue?",
        ]
        assert "Turn 1. Decision: Run pytest -q in proj? Allowed once." in window.stream.rows()

        window.answer_pending(first.item)  # a second press on an answered row
        assert opened == ["first"] and said[-1] == ALREADY_ANSWERED

        window._halt()  # Stop: what is left stops waiting, in place
        assert second.future.result() is False
        assert window.pending.rows()[1] == "No longer waiting: Continue?"
    finally:
        window.Destroy()


def test_turn_status_is_one_sentence_from_what_the_window_knows(wx_session_app: Any) -> None:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow, _Waiting

    hooks = ProjectTaskHooks(
        announce=lambda _m: None,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    try:
        assert window.turn_status() == "No task has been started in this window."
        window._stream_begin("Add a flag.")
        window._running = True
        window.command_finished("Ran pytest -q. It passed.", None, True)
        assert window.turn_status().startswith("Working on turn 1, for ")
        assert "Last step: Ran pytest -q. It passed." in window.turn_status()
        window.present(_Waiting(lambda: True, False, "Continue?"))
        assert window.turn_status().startswith(
            "Waiting for you. 1 request is waiting. First: Continue? This turn: "
        )
    finally:
        window._running = False
        window.Destroy()


# -- the commands, in QUILL ------------------------------------------------------------ #


class _Task:
    """What the commands ask of a task window."""

    def __init__(self, waiting: bool) -> None:
        self.stream = ActivityStream()
        self.pending = PendingQueue()
        if waiting:
            self.pending.add("Run pytest -q in proj?")
        self._running = True
        self.attached: Any = None

    def __bool__(self) -> bool:
        return True

    def GetTitle(self) -> str:
        return "Do a Project Task"

    def answer_pending(self, item: Any) -> None:
        self.pending.resolve(item, "Allowed once.")

    def turn_status(self) -> str:
        return "Working on turn 1."

    def stop(self) -> None:
        pass

    def focus_instruction(self) -> None:
        pass

    def attach_activity_frame(self, frame: Any) -> None:
        self.attached = frame


def _quill(tmp_path: Any, monkeypatch: Any, tasks: list[Any], *, safe_mode: bool = False) -> Any:
    from quill.ui.main_frame_hosted_ai import HostedAiCommandsMixin

    class _Host:
        data_dir = tmp_path

    class _Quill(HostedAiCommandsMixin):
        def __init__(self) -> None:
            self.frame = None
            self.said: list[str] = []
            self.opened: list[Any] = []
            self._ai_windows: dict[str, Any] = {}

        def _announce(self, message: str) -> None:
            self.said.append(message)

        def _ai_host(self) -> Any:
            return _Host()

        def _ai_switched_on(self) -> bool:
            return True

        def _ai_safe_mode(self) -> bool:
            return safe_mode

        def _ai_task_windows(self) -> list[Any]:
            return tasks

        def _ai_open_file(self, path: Any) -> None:
            self.opened.append(path)

        def _binding_for(self, _command: str) -> str:
            return "Alt+Shift+3"

        def _open_ai_window(self, name: str, build: Any) -> None:
            if not self._ai_windows.get(name):
                self._ai_windows[name] = build()

    return _Quill()


def test_answer_waiting_request_goes_to_the_request_and_back_to_the_exact_control(
    wx_session_app: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    from quill.ui import agent_insight_commands as commands

    editor_frame = wx.Frame(None)
    first = wx.TextCtrl(editor_frame)
    second = wx.TextCtrl(editor_frame)
    task = _Task(waiting=True)
    quill = _quill(tmp_path, monkeypatch, [_Task(waiting=False), task])
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: second))
    returned: list[Any] = []
    monkeypatch.setattr(commands, "_return_focus", returned.append)
    try:
        (lambda q: q.cmd_ai_answer_waiting())(quill)

        frame = quill._ai_windows["activity"]
        assert frame.task_window is task and task.attached is frame
        assert frame._focus_target is frame.waiting  # focus lands on the request's sentence
        assert frame.waiting.GetString(frame.waiting.GetSelection()) == (
            "Waiting for you: Run pytest -q in proj?"
        )
        assert task.pending.waiting()  # going there answered nothing
        assert quill.said == []  # the reader says the row; QUILL adds nothing

        frame._hooks.go_back()  # what the second press of the chord does

        assert returned == [second] and first not in returned
    finally:
        for frame in quill._ai_windows.values():
            frame.Destroy()
        editor_frame.Destroy()


def test_answer_waiting_request_says_once_when_nothing_waits_and_safe_mode_refuses(
    wx_session_app: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    from quill.core.ai.connection_words import SAFE_MODE_ABOUT

    quill = _quill(tmp_path, monkeypatch, [_Task(waiting=False)])
    quill.cmd_ai_answer_waiting()
    assert quill.said == [streams.NOTHING_WAITING] and not quill._ai_windows

    safe = _quill(tmp_path, monkeypatch, [_Task(waiting=True)], safe_mode=True)
    safe.cmd_ai_answer_waiting()
    assert safe.said == [SAFE_MODE_ABOUT] and not safe._ai_windows


def test_agent_activity_opens_the_running_task_or_says_there_is_none(
    wx_session_app: Any, monkeypatch: Any, tmp_path: Any
) -> None:
    from quill.ui.agent_insight_commands import NO_TASK_OPEN

    none = _quill(tmp_path, monkeypatch, [])
    none.cmd_ai_agent_activity()
    assert none.said == [NO_TASK_OPEN]

    task = _Task(waiting=False)
    task.stream.begin_turn("Add a flag.")
    quill = _quill(tmp_path, monkeypatch, [task])
    try:
        quill.cmd_ai_agent_activity()
        frame = quill._ai_windows["activity"]
        assert frame.activity.GetStrings() == ["Turn 1. You asked: Add a flag."]

        frame.open_document()  # written only now, then opened as a document

        assert (
            quill.opened[0].read_text(encoding="utf-8").startswith("# Do a Project Task: activity")
        )
    finally:
        for frame in quill._ai_windows.values():
            frame.Destroy()
