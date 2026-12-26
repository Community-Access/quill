"""Queue and steer in the agent windows (#2549), with a fake engine.

The windows and the queue are real; the runner and its session are small
stand-ins, and the worker is held so a turn stays "running" until the test
finishes it. Every assertion is on what the person would find: the list's
rows, the transcript, the instruction field, and the words spoken.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.ai import project_task_words
from quill.core.ai import task_messages as messages
from quill.core.ai.document_task import DocumentTaskOutcome
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.ui.agent_window import AgentTaskHooks, AgentWindow


class _Session:
    """A session that takes the window's queue; ``steerable`` adds ``steer``."""

    def __init__(self) -> None:
        self.follow_up_source: Any = None
        self.steer_listener: Any = None
        self.steers: list[str] = []
        self.accept = True
        self.cancelled = False

    def run(self) -> str:
        return "cancelled" if self.cancelled else "completed"

    def cancel(self) -> None:
        self.cancelled = True


class _Steerable(_Session):
    def steer(self, text: str) -> bool:
        if self.accept:
            self.steers.append(text)
        return self.accept


class _Runner:
    registry = None
    emit: Any = None

    def __init__(self, session_type: type[_Session]) -> None:
        self.session_type = session_type
        self.sessions: list[_Session] = []
        self.started: list[str] = []

    def start(self, instruction: str) -> _Session:
        self.started.append(instruction)
        self.sessions.append(self.session_type())
        return self.sessions[-1]

    def finish(self, status: str) -> DocumentTaskOutcome:
        return DocumentTaskOutcome(status=status, summary=f"Turn {status}.")

    def cancel(self) -> None:
        self.sessions[-1].cancel()


@pytest.fixture
def world(wx_session_app, wx_call_after):
    wx_call_after()
    said: list[str] = []
    jobs: list[Any] = []
    runners: list[_Runner] = []
    built: list[AgentWindow] = []

    def make(session_type: type[_Session] = _Steerable) -> AgentWindow:
        def make_runner(_approver: Any, _host: Any) -> _Runner:
            runners.append(_Runner(session_type))
            return runners[-1]

        hooks = AgentTaskHooks(
            announce=said.append,
            connection="copilot",
            make_runner=make_runner,
            make_host=lambda _bridge, _note: None,
            submit=lambda name, work, **k: jobs.append((name, work, k)),
        )
        window = AgentWindow(None, hooks)
        built.append(window)
        return window

    def finish(index: int = -1) -> None:
        name, work, callbacks = jobs[index]
        callbacks["on_success"](name, work())

    yield SimpleNamespace(make=make, said=said, jobs=jobs, runners=runners, finish=finish)
    for window in built:
        if window:
            window.Destroy()


def _type(window: AgentWindow, text: str) -> None:
    window.instruction.SetValue(text)
    window.send()


def _session(world: Any) -> Any:
    return world.runners[-1].sessions[-1]


# -- Send while a task runs: queued ------------------------------------------------


def test_send_while_a_task_runs_queues_the_message_as_a_row(world) -> None:
    window = world.make()
    assert not window.queue_list.IsShown()  # no list until something waits
    _type(window, "Start.")
    _type(window, "Also fix the title.")

    assert window.queue_list.IsShown() and window.queue_label.IsShown()
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Also fix the title."]
    assert world.said == ["Queued."]  # the outcome, never the typing
    assert "Queued: Also fix the title." in window.transcript.GetValue()
    assert "You: Also fix the title." not in window.transcript.GetValue()  # not sent yet
    assert window.instruction.GetValue() == ""
    assert world.runners[-1].started == ["Start."]  # nothing went to the engine
    assert _session(world).steers == []


def test_the_engine_takes_the_queued_message_when_its_turn_ends(world) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "Also fix the title.")
    world.said.clear()

    taken = _session(world).follow_up_source()  # the engine, at the end of its turn

    assert taken == "Also fix the title."
    assert not window.queue_list.IsShown()
    text = window.transcript.GetValue()
    assert text.index("Sent your queued message.") < text.index("You: Also fix the title.")
    assert world.said == ["Sent your queued message."]


def test_delete_removes_a_queued_message_and_it_is_never_sent(world) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "One.")
    _type(window, "Two.")
    window.queue_list.SetFocus()
    window.queue_list.SetSelection(0)
    world.said.clear()

    window.delete_queued()
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Two."]
    assert world.said == ["Deleted. 1 message still queued."]
    window.delete_queued()
    assert world.said[-1] == "Deleted. No messages are queued now."
    assert not window.queue_list.IsShown()
    assert _session(world).follow_up_source() is None


def test_edit_changes_the_words_and_cancel_leaves_them(world, monkeypatch) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "Fix the titel.")
    answers: list[str | None] = [None, "Fix the title."]
    shown: list[str] = []

    def ask(current: str) -> str | None:
        shown.append(current)
        return answers.pop(0)

    monkeypatch.setattr(window, "_ask_queued_text", ask)
    world.said.clear()

    window.edit_queued()  # cancelled
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Fix the titel."]
    assert world.said == []
    window.edit_queued()
    assert shown == ["Fix the titel.", "Fix the titel."]
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Fix the title."]
    assert world.said == ["Queued message changed."]
    assert _session(world).follow_up_source() == "Fix the title."


def test_the_list_keys_are_enter_f2_and_delete(world, monkeypatch) -> None:
    window = world.make()
    pressed: list[str] = []
    monkeypatch.setattr(window, "send_queued_now", lambda: pressed.append("now"))
    monkeypatch.setattr(window, "edit_queued", lambda: pressed.append("edit"))
    monkeypatch.setattr(window, "delete_queued", lambda: pressed.append("delete"))
    for code in (wx.WXK_RETURN, wx.WXK_F2, wx.WXK_DELETE, wx.WXK_DOWN):
        event = wx.KeyEvent(wx.wxEVT_KEY_DOWN)
        event.SetKeyCode(code)
        window._on_queue_key(event)
    assert pressed == ["now", "edit", "delete"]


# -- Send Now ------------------------------------------------------------------------


def test_send_now_steers_the_message_into_the_running_turn(world) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "Use the other file.")
    world.said.clear()

    window.send_queued_now()

    assert _session(world).steers == ["Use the other file."]
    assert not window.queue_list.IsShown()
    assert world.said == [messages.STEERING]


def test_send_now_on_an_engine_that_cannot_steer_moves_the_message_first(world) -> None:
    window = world.make(_Session)
    _type(window, "Start.")
    _type(window, "One.")
    _type(window, "Two.")
    window.queue_list.SetSelection(1)
    world.said.clear()

    window.send_queued_now()

    assert window.queue_list.GetStrings() == ["Next, 1 of 2: Two.", "Then, 2 of 2: One."]
    assert world.said == ["This message goes next, when this turn ends."]


def test_stop_keeps_the_queue_and_send_now_then_starts_a_turn(world) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "Then the README.")
    window.stop()
    assert _session(world).follow_up_source() is None  # Stop sends nothing
    world.finish()

    assert world.said[-1] == "1 message was not sent, and still queued."
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Then the README."]
    assert "queued message" in window._queue_unfinished()  # an update would lose it

    window.send_queued_now()
    assert world.runners[-1].started == ["Then the README."]
    assert not window.queue_list.IsShown()
    assert "You: Then the README." in window.transcript.GetValue()


def test_a_message_queued_as_the_turn_ended_starts_the_next_turn(world) -> None:
    window = world.make()
    _type(window, "Start.")
    _type(window, "Queued too late for the engine to ask.")
    world.finish()  # completed, and the engine never took it

    assert [r.started for r in world.runners] == [
        ["Start."],
        ["Queued too late for the engine to ask."],
    ]
    assert window._running and not window.queue_list.IsShown()


# -- Steer ---------------------------------------------------------------------------


def test_steer_adds_the_note_to_the_running_turn_and_says_taken_in(world) -> None:
    window = world.make()
    _type(window, "Start.")
    window.instruction.SetValue("No, not that file.")
    world.said.clear()

    window.steer()

    session = _session(world)
    assert session.steers == ["No, not that file."]
    assert window.instruction.GetValue() == ""
    assert world.said == [messages.STEERING]
    assert "Steering, waiting for the agent: No, not that file." in window.transcript.GetValue()
    assert "is not interrupted" in window.transcript.GetValue()

    session.steer_listener(messages.STEER_TAKEN, "No, not that file.")
    assert world.said[-1] == "Steering taken in."
    assert not window.queue_list.IsShown()  # a steer is never also queued


def test_a_steer_the_turn_ended_before_reading_comes_back_to_the_field(world) -> None:
    window = world.make()
    _type(window, "Start.")
    window.instruction.SetValue("Too late.")
    window.steer()

    _session(world).steer_listener(messages.STEER_RETURNED, "Too late.")

    assert window.instruction.GetValue() == "Too late."
    assert world.said[-1] == (
        "The turn ended before your steering was read. It is back in the instruction field."
    )


def test_a_returned_steer_never_overwrites_what_is_being_typed(world) -> None:
    window = world.make()
    _type(window, "Start.")
    window.instruction.SetValue("Too late.")
    window.steer()
    window.instruction.SetValue("Something new")

    _session(world).steer_listener(messages.STEER_RETURNED, "Too late.")

    assert window.instruction.GetValue() == "Something new"
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Too late."]
    assert world.said[-1].endswith("It is queued instead.")


def test_an_engine_that_cannot_steer_queues_and_says_so_once(world) -> None:
    window = world.make(_Session)
    _type(window, "Start.")
    world.said.clear()
    for text in ("First note.", "Second note."):
        window.instruction.SetValue(text)
        window.steer()

    assert world.said == [messages.CANNOT_STEER, "Queued."]
    assert len(window.queue_list.GetStrings()) == 2


def test_steer_with_no_task_running_keeps_the_words_in_the_field(world) -> None:
    window = world.make()
    window.instruction.SetValue("Nothing to steer.")
    window.steer()
    assert window.instruction.GetValue() == "Nothing to steer."
    assert world.said == [messages.NOT_RUNNING]
    assert world.runners == []  # Steer never starts a task
    window.instruction.SetValue("")
    window.steer()
    assert world.said[-1] == messages.NOTHING_TO_SEND


def test_control_shift_enter_steers_and_plain_keys_do_not(world, monkeypatch) -> None:
    window = world.make()
    steered: list[bool] = []
    monkeypatch.setattr(window, "steer", lambda: steered.append(True))
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_RETURN)
    monkeypatch.setattr(window, "send", lambda: None)
    window.instruction.SetValue("Skip the tests.")
    window.instruction.GetEventHandler().ProcessEvent(event)  # Enter alone sends
    assert steered == []
    event.SetControlDown(True)
    event.SetShiftDown(True)
    window.instruction.GetEventHandler().ProcessEvent(event)
    assert steered == [True]


def test_a_steer_taken_in_during_a_heavy_turn_is_said_once(world) -> None:
    """A steer arriving mid-speech on a heavy turn: one outcome, no chatter."""
    window = world.make()
    _type(window, "A long task.")
    window.instruction.SetValue("Skip the vendor folder.")
    window.steer()
    world.said.clear()
    session = _session(world)
    reported = AgentEvent(AgentEventKind.ERROR, "A blocking problem.")
    steered: list[bool] = []

    def speak(sentence: str) -> None:
        world.said.append(sentence)
        if not steered:  # the steer lands while the announcement is being spoken
            steered.append(True)
            session.steer_listener(messages.STEER_TAKEN, "Skip the vendor folder.")

    window._hooks.announce = speak
    for index in range(48):
        window._on_event(
            AgentEvent(AgentEventKind.TOOL_CALL_REQUESTED, f"Step {index}", {"announce": "true"})
        )
        if index == 10:
            window._on_event(reported)
    assert world.said == ["A blocking problem.", "Steering taken in."]
    assert "Step 47" in window.transcript.GetValue()


def test_the_new_controls_have_f1_help_and_a_free_access_key(world) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()
    window = world.make()
    assert "Enter sends it now" in window.queue_list.GetHelpText()
    assert "without stopping it" in window.steer_button.GetHelpText()
    assert window.steer_button.GetLabel() == "St&eer"
    assert window.queue_label.GetLabel() == "&Queued messages"


# -- the project window: a queued message is a turn of its own ---------------------------


class _ProjectRunner(_Runner):
    allow_list = None
    current_turn = None

    def __init__(self) -> None:
        super().__init__(_Steerable)
        self.turns: list[str] = []
        self.undone = 0

    def start(self, instruction: str, coach: bool = False) -> _Session:  # type: ignore[override]
        self.turns.append(instruction)
        return super().start(instruction)

    def undo_last_turn(self) -> Any:
        self.undone += 1
        return SimpleNamespace(sentence="Undone.", edited_since=())


@pytest.fixture
def project(wx_session_app, wx_call_after):
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    wx_call_after()
    said: list[str] = []
    jobs: list[Any] = []
    runner = _ProjectRunner()
    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: runner,
        make_host=lambda _b, _n: None,
        project="proj",
        submit=lambda name, work, **k: jobs.append((name, work, k)),
    )
    window = ProjectTaskWindow(None, hooks)
    yield SimpleNamespace(window=window, said=said, jobs=jobs, runner=runner)
    window.Destroy()


def test_in_a_project_each_queued_message_is_its_own_turn(project) -> None:
    window = project.window
    _type(window, "Add the flag.")
    _type(window, "Then run the tests.")
    session = project.runner.sessions[-1]
    assert session.follow_up_source is None  # the engine never takes it mid-run
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Then run the tests."]

    name, work, callbacks = project.jobs[0]
    callbacks["on_success"](name, work())

    assert project.runner.turns == ["Add the flag.", "Then run the tests."]
    text = window.transcript.GetValue()
    assert "Sent your queued message." in text and "You: Then run the tests." in text
    assert not window.queue_list.IsShown()


def test_undo_while_a_steer_is_pending_is_refused_and_the_steer_stands(project) -> None:
    window = project.window
    _type(window, "Add the flag.")
    window.instruction.SetValue("Use argparse.")
    window.steer()
    project.said.clear()

    window.undo_last_turn()

    assert project.said == [project_task_words.UNDO_WHILE_RUNNING]
    assert project.runner.undone == 0
    assert project.runner.sessions[-1].steers == ["Use argparse."]


def test_steer_with_no_task_names_the_send_key_in_use(world, monkeypatch) -> None:
    from quill.core.ai import prompt_send
    from quill.ui import ai_prompt_box

    store = ai_prompt_box._Store()
    store.memory = prompt_send.CTRL_ENTER
    monkeypatch.setattr(ai_prompt_box, "_STORE", store)
    window = world.make()
    window.instruction.SetValue("Nothing to steer.")
    window.steer()
    assert world.said == [
        "No task is running to steer. Press Control+Enter to send this as a new instruction."
    ]
    window.instruction.SetValue("")
