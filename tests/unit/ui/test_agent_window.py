"""Do a Document Task: the agent window with a fake engine (codex.md 5.2, 5.3, 6.2).

The window, the approval bridge, the editor host, the task runner, the tool
registry and the gateway are all real; only the engine is a script, and the
worker runs inline so each assertion sees the finished task. The approval
dialog's answer is patched where the window asks it (``ask_approval``).
"""

from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.document_task import DocumentTaskRunner
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.harness import HarnessCapabilities, HarnessResult
from quill.core.ai.permissions import PermissionBroker
from quill.ui import agent_window as module
from quill.ui import agent_window_questions as questions
from quill.ui.agent_task_host import AgentTaskHost
from quill.ui.agent_window import AgentTaskHooks, AgentWindow


class _Session:
    """Calls each scripted tool through the registry, the way an engine does."""

    def __init__(self, tools, approver, emit, script, *, block: threading.Event | None):
        self.tools = tools
        self.approver = approver
        self.emit = emit
        self.script = script
        self.block = block
        self.cancelled = False
        self.sent: list[str] = []

    @property
    def session_id(self) -> str:
        return "fake"

    def run(self) -> HarnessResult:
        self.tools.gate.begin_task(self.approver)
        try:
            for name, args in self.script:
                if self.cancelled:
                    break
                self.tools.call(name, args)
            if self.block is not None and not self.cancelled:
                return HarnessResult("cancelled")
            self.emit(AgentEvent(AgentEventKind.AGENT_TEXT_DELTA, "I bolded the "))
            self.emit(AgentEvent(AgentEventKind.AGENT_TEXT_DELTA, "selection."))
            return HarnessResult("cancelled" if self.cancelled else "completed", "I bolded it.")
        finally:
            self.tools.gate.end_task()

    def cancel(self) -> None:
        self.cancelled = True

    def send(self, follow_up: str) -> None:
        self.sent.append(follow_up)

    def end(self) -> None:
        pass


class _Harness:
    id = "copilot"
    display_name = "GitHub Copilot"

    def __init__(self, script, block: threading.Event | None = None) -> None:
        self.script = script
        self.block = block
        self.sessions: list[_Session] = []

    def capabilities(self) -> HarnessCapabilities:
        return HarnessCapabilities(app_tools=True)

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kwargs) -> _Session:
        session = _Session(tools, approver, emit, self.script, block=self.block)
        self.sessions.append(session)
        return session


@pytest.fixture
def world(wx_session_app, monkeypatch, wx_call_after, tmp_path: Path):
    wx_call_after()  # the approval bridge and the host post inline, as the UI thread would
    editor_frame = wx.Frame(None)
    editor = wx.TextCtrl(editor_frame, value="Hello world.", style=wx.TE_MULTILINE)
    commands: list[str] = []
    said: list[str] = []
    answers: list[ApprovalChoice] = []
    asked: list[str] = []

    def answer(_parent, summary):
        asked.append(summary)
        return answers.pop(0) if answers else ApprovalChoice.DENY

    monkeypatch.setattr(module, "ask_approval", answer)
    built: list[AgentWindow] = []

    def make(
        harness: _Harness, *, submit=None, connection: str = "copilot", chat_tools=None
    ) -> AgentWindow:
        hooks = AgentTaskHooks(
            announce=said.append,
            connection=connection,
            make_runner=lambda approver, host: DocumentTaskRunner(
                harness=harness,
                host=host,
                approver=approver,
                broker=PermissionBroker(),
                activity=ActivityLog(tmp_path / "activity.json"),
            ),
            make_host=lambda bridge, note: AgentTaskHost(
                bridge,
                control=lambda: editor,
                parent=lambda: editor_frame,
                note=note,
                run_command=commands.append,
            ),
            submit=submit or _inline,
            chat_tools=chat_tools,
        )
        window = AgentWindow(None, hooks)
        built.append(window)
        return window

    yield SimpleNamespace(
        make=make, commands=commands, said=said, answers=answers, asked=asked, editor=editor
    )
    for window in built:
        if window:
            window.Destroy()
    editor_frame.Destroy()


def _inline(name, work, *, on_success, on_failure):
    try:
        result = work()
    except BaseException as error:  # noqa: BLE001 - as the worker would
        on_failure(name, error)
    else:
        on_success(name, result)


_BOLD = [("doc.run_command", {"command_id": "format.bold"})]


def _type(window: AgentWindow, text: str) -> None:
    window.instruction.SetValue(text)
    window.send()


def test_the_controls_and_the_status_line_name_the_engine(world) -> None:
    window = world.make(_Harness([]))
    assert window.GetTitle() == "Do a Document Task"
    assert window.status.GetValue() == "Using GitHub Copilot"
    assert window._focus_target is window.instruction
    assert not window.stop_button.IsEnabled()


def test_own_key_task_status_and_transcript_do_not_misidentify_the_engine() -> None:
    from quill.core.ai.agent_task_words import engine_name, status_line

    assert status_line("own_key") == "Using your selected AI"
    assert engine_name("own_key") == "Your selected AI"


def test_allow_once_runs_the_step_and_the_summary_is_spoken_once(world) -> None:
    world.answers.append(ApprovalChoice.ONCE)
    window = world.make(_Harness(_BOLD))

    _type(window, "Bold the selection.")

    assert world.asked and "format.bold" in world.asked[0]
    assert world.commands == ["format.bold"]
    # The summary, then the AI's own short reply, said whole (#2530).
    summary_words = "Done. 1 change applied: Ran a command. Each is one Undo."
    assert world.said == [f"{summary_words} I bolded the selection."]
    transcript = window.transcript.GetValue()
    assert "You: Bold the selection." in transcript
    assert "GitHub Copilot: I bolded the selection." in transcript
    # The summary, then what the turn used: written under it, never spoken (#2564).
    summary, _gap, usage = transcript.rstrip().rpartition("This turn: ")
    assert summary.rstrip().endswith(summary_words) and usage.startswith("1 step, ")
    assert len(world.said) == 1


def test_dont_allow_runs_nothing_and_says_so_in_the_summary(world) -> None:
    world.answers.append(ApprovalChoice.DENY)
    window = world.make(_Harness(_BOLD))

    _type(window, "Bold it.")

    assert world.commands == []
    assert world.said == [
        "Done. No changes were made to the document. 1 proposed change was not applied. "
        "I bolded the selection."
    ]


def test_allow_for_this_task_asks_once_for_two_steps_and_afresh_next_task(world) -> None:
    world.answers.extend([ApprovalChoice.TASK, ApprovalChoice.ONCE, ApprovalChoice.ONCE])
    harness = _Harness(_BOLD * 2)
    window = world.make(harness)

    _type(window, "Bold it twice.")
    assert len(world.asked) == 1 and world.commands == ["format.bold", "format.bold"]

    _type(window, "And again.")  # a new task: nothing carried over
    assert len(world.asked) == 3


def test_stop_cancels_the_session_and_releases_an_open_question(world) -> None:
    jobs: list[Any] = []
    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda name, work, **k: jobs.append((name, work, k)))

    _type(window, "A long task.")
    assert window.stop_button.IsEnabled()
    assert window.status.GetValue() == "Using GitHub Copilot. Working."

    window.stop()

    assert harness.sessions[0].cancelled is True
    assert window._approval.thread_bridge.cancelled is True
    assert window.status.GetValue() == "Using GitHub Copilot. Stopping."
    name, work, callbacks = jobs[0]
    callbacks["on_success"](name, work())  # the worker returns once stopped
    assert world.said[-1].startswith("Stopped.")
    assert not window.stop_button.IsEnabled()


def test_typing_while_a_task_runs_queues_it_for_the_turns_end(world) -> None:
    """#2549: nothing typed mid-task reaches the engine until its turn ends."""
    jobs: list[Any] = []
    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda name, work, **k: jobs.append(work))

    _type(window, "Start.")
    _type(window, "Also fix the title.")

    assert harness.sessions[0].sent == []
    assert window.queue_list.GetStrings() == ["Next, 1 of 1: Also fix the title."]
    assert world.said == ["Queued."]
    assert len(harness.sessions) == 1


def test_a_follow_up_typed_as_the_task_stops_is_kept_and_never_sent(world) -> None:
    """#2622, the late steer: Stop was pressed, the worker has not come back yet."""
    from quill.core.ai import agent_task_words as words

    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda *a, **k: None)
    _type(window, "A long task.")
    window.stop()

    _type(window, "Also fix the title.")

    assert harness.sessions[0].sent == []  # it never reached the engine
    assert world.said[-1] == words.NOT_SENT
    assert window.instruction.GetValue() == "Also fix the title."  # and is not lost
    assert "Also fix the title." not in window.transcript.GetValue()


def test_an_approval_queued_before_stop_never_opens_a_dialog(world) -> None:
    """#2622: the worker asked, Stop landed before the UI thread reached the question."""
    queue: list[Any] = []
    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda *a, **k: None)
    _type(window, "A long task.")
    window._approval.thread_bridge._post = queue.append  # the UI thread is busy
    answers: list[ApprovalChoice] = []
    worker = threading.Thread(
        target=lambda: answers.append(window._approval.ask(None, "Delete the heading")),
        daemon=True,
    )
    worker.start()
    for _ in range(500):
        if queue:
            break
        threading.Event().wait(0.01)
    assert len(queue) == 1

    window.stop()
    worker.join(5)
    queue[0]()  # the UI thread gets to the queued question only now

    assert answers == [ApprovalChoice.DENY]
    assert world.asked == []  # no dialog ever opened


def test_an_edit_is_reviewed_before_it_is_applied_and_is_one_undo(world, monkeypatch) -> None:
    import quill.ui.ai_diff_review_dialog as review

    shown: list[tuple[str, str]] = []

    class _Review:
        def __init__(self, _parent, *, title, original_text, revised_text, on_apply, announce):
            shown.append((original_text, revised_text))
            self.apply = lambda: on_apply(revised_text)

        def show_modal(self) -> None:
            self.apply()  # Accept All

    monkeypatch.setattr(review, "DiffReviewDialog", _Review)
    patch = [("doc.apply_patch", {"original": "Hello world.", "proposed": "Hello, world."})]
    window = world.make(_Harness(patch))

    _type(window, "Add a comma.")

    assert shown == [("Hello world.", "Hello, world.")]
    assert world.editor.GetValue() == "Hello, world."  # applied once, not twice
    assert world.said[0].startswith("Done. 1 change applied: Changed the document.")


def test_closing_a_running_task_stops_it(world) -> None:
    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda *a, **k: None)
    _type(window, "Start.")

    window.Close()

    assert harness.sessions[0].cancelled is True


class _FakeButton:
    def __init__(self) -> None:
        self.label = ""
        self.default = False

    def SetLabel(self, label: str) -> None:
        self.label = label

    def SetDefault(self) -> None:
        self.default = True


class _FakeInput:
    def __init__(self) -> None:
        self.help_text = ""
        self.focused = False

    def SetHelpText(self, text: str) -> None:
        self.help_text = text

    def SetFocus(self) -> None:
        self.focused = True


class _FakePrompt:
    def __init__(self) -> None:
        self.ok = _FakeButton()
        self.cancel = _FakeButton()
        self.destroyed = False
        self.affirmative_id = None
        self.escape_id = None

    def SetAffirmativeId(self, value: int) -> None:
        self.affirmative_id = value

    def SetEscapeId(self, value: int) -> None:
        self.escape_id = value

    def FindWindow(self, value: int) -> _FakeButton:
        return self.ok if value == wx.ID_OK else self.cancel

    def Destroy(self) -> None:
        self.destroyed = True


class _FakeChoicePrompt(_FakePrompt):
    def __init__(self, selection: int) -> None:
        super().__init__()
        self.selection = selection

    def GetSelection(self) -> int:
        return self.selection


class _FakeTextPrompt(_FakePrompt):
    def __init__(self, answer: str) -> None:
        super().__init__()
        self.answer = answer
        self.input = _FakeInput()

    def GetValue(self) -> str:
        return self.answer


def test_user_input_choice_uses_labeled_native_prompt_and_restores_focus(
    world, monkeypatch
) -> None:
    prompt = _FakeChoicePrompt(selection=1)
    shown: list[tuple[object, str]] = []
    monkeypatch.setattr(
        module.wx,
        "SingleChoiceDialog",
        lambda _parent, _question, _title, _choices: prompt,
    )
    monkeypatch.setattr(
        questions,
        "show_modal_dialog",
        lambda dialog, title, **_kwargs: shown.append((dialog, title)) or wx.ID_OK,
    )
    window = world.make(_Harness([]))

    answer = window._present_user_input("Choose one", ("First", "Second"), False)

    assert answer is not None
    assert (answer.answer, answer.was_freeform) == ("Second", False)
    assert prompt.destroyed
    assert prompt.affirmative_id == wx.ID_OK
    assert prompt.escape_id == wx.ID_CANCEL
    assert prompt.ok.label == "Choose answer"
    assert prompt.cancel.label == "Cancel"
    assert prompt.ok.default
    assert shown == [(prompt, "GitHub Copilot needs your answer")]
    assert window._focus_target is window.instruction


@pytest.mark.parametrize(
    ("connection", "asker"),
    [("codex", "Codex"), ("own_key", "Your selected AI"), ("copilot", "GitHub Copilot")],
)
def test_user_input_names_the_selected_connection(
    world, monkeypatch, connection: str, asker: str
) -> None:
    # The question's title and help name the AI that asked, not always Copilot (#3511).
    choice = _FakeChoicePrompt(selection=1)
    text = _FakeTextPrompt("My answer")
    monkeypatch.setattr(questions, "text_entry_field", lambda dialog: dialog.input)
    shown: list[str] = []
    monkeypatch.setattr(module.wx, "SingleChoiceDialog", lambda *_args: choice)
    monkeypatch.setattr(module.wx, "TextEntryDialog", lambda *_args: text)
    monkeypatch.setattr(
        questions,
        "show_modal_dialog",
        lambda _dialog, title, **_kwargs: shown.append(title) or wx.ID_OK,
    )
    window = world.make(_Harness([]), connection=connection)

    answer = window._present_user_input("Choose one", ("First",), True)

    assert answer is not None and answer.answer == "My answer"
    assert shown == [f"{asker} needs your answer"] * 2
    assert (
        text.input.help_text == f"Type your answer. Cancel tells {asker} you chose not to answer."
    )


def test_user_input_closes_choice_prompt_before_opening_freeform(world, monkeypatch) -> None:
    choice = _FakeChoicePrompt(selection=1)
    text = _FakeTextPrompt("A clearer answer")
    monkeypatch.setattr(questions, "text_entry_field", lambda dialog: dialog.input)
    prompts: list[object] = []

    def make_text(*_args):
        assert choice.destroyed
        prompts.append(text)
        return text

    monkeypatch.setattr(
        module.wx,
        "SingleChoiceDialog",
        lambda *_args: prompts.append(choice) or choice,
    )
    monkeypatch.setattr(module.wx, "TextEntryDialog", make_text)
    monkeypatch.setattr(questions, "show_modal_dialog", lambda *_args, **_kwargs: wx.ID_OK)
    window = world.make(_Harness([]))

    answer = window._present_user_input("Choose one", ("First",), True)

    assert prompts == [choice, text]
    assert answer is not None
    assert (answer.answer, answer.was_freeform) == ("A clearer answer", True)
    assert text.destroyed
    assert text.input.focused
    assert "Cancel tells GitHub Copilot" in text.input.help_text
    assert text.ok.label == "Submit answer"
    assert text.ok.default


def test_dismissing_user_input_returns_no_answer(world, monkeypatch) -> None:
    prompt = _FakeChoicePrompt(selection=0)
    monkeypatch.setattr(module.wx, "SingleChoiceDialog", lambda *_args: prompt)
    monkeypatch.setattr(questions, "show_modal_dialog", lambda *_args, **_kwargs: wx.ID_CANCEL)
    window = world.make(_Harness([]))

    assert window._present_user_input("Choose one", ("Only choice",), False) is None
    assert prompt.destroyed


def test_a_declined_engine_form_is_written_and_spoken_once_in_plain_words(world) -> None:
    """#2546: the person hears that a question was declined, not a protocol name."""
    from quill.core.ai.agent_task_words import form_declined

    window = world.make(_Harness([]), connection="codex")
    sentence = form_declined("Codex")
    event = AgentEvent(AgentEventKind.WARNING, sentence, {"announce": "true"})

    window._on_event(event)
    window._on_event(event)  # a second form in the same turn

    assert world.said == [sentence]  # through the announcement hook, once
    shown = window.transcript.GetValue()
    assert shown.count(sentence) == 2  # each one is on the record
    assert "elicitation" not in shown and "mcpServer" not in shown


def test_tagged_sdk_progress_is_written_but_quiet(world) -> None:
    window = world.make(_Harness([]))
    summary = "Copilot is starting doc read document."

    window._on_event(
        AgentEvent(
            AgentEventKind.TOOL_CALL_REQUESTED,
            summary,
            {"announce": "true"},
        )
    )

    assert summary in window.transcript.GetValue()
    assert world.said == []


def test_an_update_will_not_restart_under_a_running_task_or_an_unsent_instruction(
    world,
) -> None:
    """#2560: the window tells the shared updater what a restart would lose."""
    from quill.core.work_in_progress import why_not_now

    harness = _Harness([], block=threading.Event())
    window = world.make(harness, submit=lambda *a, **k: None)
    window.Show()
    window.instruction.SetValue("Fix the headings")
    assert why_not_now() == "An instruction typed in Do a Document Task has not been sent"
    window.send()
    assert why_not_now() == "Do a Document Task is still running a task"
    window.stop()
    window._running = False  # the worker would report the stop on the UI thread
    assert why_not_now() == ""
    window.Hide()
    window.instruction.SetValue("Draft")
    assert why_not_now() == ""  # a closing window holds nothing back


# -- why a task stopped (#2612), a hold at a limit (#2617), ask-first (#2578) ------ #


class _Ending(_Harness):
    """A harness whose sessions end with the next scripted result, nothing else."""

    def __init__(self, results: list[HarnessResult], script=()) -> None:
        super().__init__(list(script))
        self.results = results

    def start_tool_session(self, agent, ctx, tools, approver, emit, **_kwargs):
        session = super().start_tool_session(agent, ctx, tools, approver, emit)
        result = self.results.pop(0)
        run = session.run

        def _run() -> HarnessResult:
            run()
            return result

        session.run = _run
        return session


def test_a_failure_says_its_layer_and_keeps_the_raw_words_a_line_below(world) -> None:
    from quill.core.ai.copilot_chat_parts import CopilotSignInEnded

    raw = str(CopilotSignInEnded("GitHub answered 401 for the token."))
    window = world.make(_Ending([HarnessResult("error", error=raw)]))

    _type(window, "Fix the headings.")

    spoken = world.said[-1]
    assert spoken.startswith("The task could not finish.")
    assert "Your GitHub sign-in for Copilot has ended" in spoken
    assert "QUILL-" not in spoken and "401" not in spoken  # the detail is not spoken
    assert window.transcript.GetValue().rstrip().endswith(f"Details: {raw}")


def test_a_declined_reply_is_its_own_state_and_is_never_resent(world) -> None:
    harness = _Ending([HarnessResult("completed", "I'm sorry, but I can't help with that.")])
    window = world.make(harness)

    _type(window, "Write something.")

    assert world.said[-1].startswith("Declined.")
    assert "The AI declined this request." in world.said[-1]
    assert window.status.GetValue() == "Using GitHub Copilot. Declined."
    assert len(harness.sessions) == 1


def test_a_limit_pauses_and_only_resume_sends_again(world) -> None:
    from quill.core.ai.copilot_chat_parts import CopilotLimitReached

    limit = HarnessResult("error", error=str(CopilotLimitReached("Quota spent.")))
    harness = _Ending([limit, HarnessResult("completed", "Finished the headings.")])
    window = world.make(harness)

    _type(window, "Fix the headings.")

    assert len(harness.sessions) == 1  # nothing resubmitted on its own
    assert world.said[-1].startswith("Paused.")
    assert "Nothing was sent again" in world.said[-1]
    assert window.status.GetValue().startswith(
        "Using GitHub Copilot. Paused: your GitHub Copilot limit is reached"
    )
    assert window.resume_button.IsEnabled() and window.stop_button.IsEnabled()

    window.resume()

    assert len(harness.sessions) == 2
    assert "Resumed at your request" in window.transcript.GetValue()
    assert world.said[-1].startswith("Done.")
    assert not window.resume_button.IsEnabled()


def test_stop_cancels_a_hold(world) -> None:
    from quill.core.ai.chatgpt_errors import ChatGptLimitError

    harness = _Ending([HarnessResult("error", error=str(ChatGptLimitError("Plan used.")))])
    window = world.make(harness)
    _type(window, "Fix it.")

    window.stop()

    assert world.said[-1] == "Stopped. The paused task will not resume."
    assert not window.resume_button.IsEnabled() and not window.stop_button.IsEnabled()
    window.resume()
    assert world.said[-1] == "There is no paused task to resume."
    assert len(harness.sessions) == 1


def test_allow_for_this_task_is_named_shown_and_one_step_from_ask_first(world) -> None:
    world.answers.extend([ApprovalChoice.TASK, ApprovalChoice.ONCE])
    jobs: list[Any] = []
    harness = _Harness(_BOLD, block=threading.Event())
    window = world.make(harness, submit=lambda name, work, **k: jobs.append((name, work, k)))
    _type(window, "Bold it.")
    name, work, callbacks = jobs[0]

    # The grant happens on the worker; run its first half here, as the engine would.
    session = harness.sessions[0]
    session.tools.gate.begin_task(session.approver)
    session.tools.call(*_BOLD[0])
    assert "Allowed for this task:" in window.transcript.GetValue()
    assert window.status.GetValue().endswith("Working. Some steps allowed for this task.")
    assert session.tools.gate.granted_for_task(_BOLD[0][0])

    window.ask_first()

    assert world.said[-1].startswith("Asking first again.")
    assert not session.tools.gate.granted_for_task(_BOLD[0][0])
    assert "allowed for this task" not in window.status.GetValue()
    window.ask_first()
    assert world.said[-1] == "Every step already asks first."


def test_allowed_for_this_task_lists_the_grant_and_remove_takes_it_back(world, monkeypatch) -> None:
    """#2540: the viewer reads the gate's grants; a removal asks again next step."""
    world.answers.extend([ApprovalChoice.TASK, ApprovalChoice.ONCE])
    jobs: list[Any] = []
    harness = _Harness(_BOLD, block=threading.Event())
    window = world.make(harness, submit=lambda name, work, **k: jobs.append((name, work, k)))
    _type(window, "Bold it.")
    session = harness.sessions[0]
    session.tools.gate.begin_task(session.approver)
    session.tools.call(*_BOLD[0])
    assert window.grants_button.GetLabel() == "Allowed for This Tas&k..."
    seen: dict[str, Any] = {}

    def fake(parent, gate, announce, *, rule_rows=None, on_removed=None) -> None:
        seen["rows"] = [g.tool_name for g in gate.grants()]
        seen["rules"] = rule_rows
        for grant in gate.grants():  # the person presses Remove
            gate.revoke(grant.tool_name)
            on_removed(grant)

    monkeypatch.setattr("quill.ui.agent_grants_dialog.show_task_grants", fake)
    asked = len(world.asked) if hasattr(world, "asked") else None

    window.show_grants()

    assert seen["rows"] == [_BOLD[0][0]]
    assert seen["rules"] is None  # a document task has no project rules
    assert "No longer allowed for this task:" in window.transcript.GetValue()
    assert "allowed for this task" not in window.status.GetValue()
    assert window._granted is False
    assert not session.tools.gate.granted_for_task(_BOLD[0][0])
    session.tools.call(*_BOLD[0])  # the next step asks again
    assert not world.answers  # the second answer (Allow once) was used
    if asked is not None:
        assert len(world.asked) == asked + 1


def test_a_grant_never_outlives_its_task_and_is_never_the_default(world) -> None:
    world.answers.append(ApprovalChoice.TASK)
    window = world.make(_Harness(_BOLD))
    assert "allowed" not in window.status.GetValue()

    _type(window, "Bold it.")

    assert "allowed for this task" not in window.status.GetValue()
    assert window._granted is False


@pytest.mark.parametrize(
    "title", ["Do a Document Task", "Find and Follow", "Find and Record", "Studio Task"]
)
def test_heavy_task_window_keeps_reading_position_and_details(world, title) -> None:
    window = world.make(_Harness([]))
    window.SetTitle(title)
    first = "Initial readable response."
    window._write(first)
    window.transcript.SetSelection(0, 7)
    for index in range(48):
        window._on_event(
            AgentEvent(
                AgentEventKind.TOOL_CALL_REQUESTED, f"Starting {index}", {"announce": "true"}
            )
        )
        window._on_event(
            AgentEvent(
                AgentEventKind.TOOL_CALL_COMPLETED, f"Completed {index}", {"announce": "true"}
            )
        )
        if index % 5 == 0:
            window._on_event(AgentEvent(AgentEventKind.ERROR, "A blocking problem."))
    assert world.said == ["A blocking problem."]
    assert "Completed 47" in window.transcript.GetValue()
    assert window.transcript.GetSelection() == (0, 7)


def test_heavy_fake_engine_approval_and_commands_are_not_narrated(world) -> None:
    world.answers.append(ApprovalChoice.TASK)
    window = world.make(_Harness(_BOLD * 48))
    _type(window, "Run 48 commands.")
    assert len(world.asked) == 1
    assert world.commands == ["format.bold"] * 48
    assert len(world.said) == 1
    assert "48 changes applied" in world.said[0]


def test_decision_events_during_speech_are_logged_without_repeating(world) -> None:
    window = world.make(_Harness([]))
    reported = AgentEvent(AgentEventKind.ERROR, "Problem requires review.")

    def speak(sentence):
        world.said.append(sentence)
        # Simulate a queued UI callback arriving while the announcement service
        # is handling the first message.
        window._on_event(
            AgentEvent(
                AgentEventKind.TOOL_CALL_COMPLETED, "Decision received", {"announce": "true"}
            )
        )
        window._on_event(reported)

    window._hooks.announce = speak
    window._on_event(reported)
    assert world.said == ["Problem requires review."]
    assert "Decision received" in window.transcript.GetValue()


def test_a_turn_is_recorded_as_an_outline_and_its_approval_keeps_its_row(world) -> None:
    """#2576: what was asked, each step, the decision, the answer and the outcome."""
    world.answers.append(ApprovalChoice.ONCE)
    window = world.make(_Harness(_BOLD))

    _type(window, "Make the selection bold.")

    rows = window.stream.rows()
    assert rows[0] == "Turn 1. You asked: Make the selection bold."
    assert any(row.startswith("Turn 1. Decision: ") and "Allowed once." in row for row in rows)
    assert any(row.startswith("Turn 1. Answer: I bolded") for row in rows)
    assert rows[-1].startswith("Turn 1. Outcome: ")
    assert [item.state for item in window.pending.items()] == ["answered"]
    assert window.pending.rows()[0].startswith("Answered: ")
    assert window.turn_status().startswith("Turn 1 has ended.")
