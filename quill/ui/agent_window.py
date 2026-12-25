"""Do a Document Task: the agent window, shared by QUILL and QUILL Lite (codex.md 5.2, 6.2).

One window for both agent engines, named for neither. The person types what
they want done -- "Fix the heading levels, then build a table of contents" --
and the connection in use carries it out with the editor's own tools: GitHub
Copilot's tool harness, or Codex on this app's ChatGPT plan.

**The controls, in tab order.** The conversation (a read-only transcript), the
status line ("Using GitHub Copilot"), the instruction field, Send, Steer, Stop
and Close. Focus starts in the instruction field. Enter there sends: the first
instruction starts a task, and anything sent while it runs is queued for when
the turn ends -- a row in the Queued messages list the person can edit, delete
or send now -- while Steer adds it to the running turn without stopping it
(#2549, :mod:`quill.ui.agent_window_queue`). Stop ends the task within a second,
releasing any question still on screen. Close stops a running task, too.

**Approvals (5.3).** A step that changes something asks first, in one small
dialog through ``show_modal_dialog``: one sentence on what will happen, then
Allow once (the default, Enter), Allow for this task, and Don't allow
(Escape). An edit is then shown in Review AI Changes before anything is
applied, and every applied change is one Control Z. Nothing carries over
between tasks.

**What is spoken (GATE-13).** Only distinct problems and outcomes: the task's closing text summary
(decision 13), or why it could not start. The transcript and status line fill
in silently -- a reader reaches them with Shift+Tab -- and the approval
question is the dialog's own text, which the reader says as focus lands on it.
Everything spoken goes through the editor's announcement service, so it is
brailled too (GATE-BRAILLE).

**Threading.** The task runs on a worker (the family's ``thread_submit``); its
events, the approval questions and every editor touch come back to the UI
thread through ``wx.CallAfter`` (:class:`~quill.core.ai.approvals.UiApprovalBridge`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai import task_notify
from quill.core.ai.approvals import (
    ApprovalChoice,
    ApprovalRequest,
    UiApprovalBridge,
    UserInputAnswer,
)
from quill.core.ai.event_bridge import TaskAnnouncementBudget
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_window_insight import AgentWindowInsightMixin
from quill.ui.agent_window_notices import AgentNoticesMixin
from quill.ui.agent_window_queue import AgentQueueMixin
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _close_row, _read_only, focus_on

__all__ = ["AgentTaskHooks", "AgentWindow", "ApprovalDialog", "ask_approval"]

#: Events whose summary belongs in the transcript as a line of its own.
_STEP_EVENTS = frozenset({
    AgentEventKind.AGENT_THINKING_SUMMARY,
    AgentEventKind.TOOL_CALL_REQUESTED,
    AgentEventKind.TOOL_CALL_COMPLETED,
    AgentEventKind.TOOL_CALL_DENIED,
    AgentEventKind.PATCH_APPLIED,
    AgentEventKind.WARNING,
    AgentEventKind.ERROR,
})


_DOCUMENT_HELP = ""  # the editors' sentence is the literal at the construction site


@dataclass
class AgentTaskHooks:
    """What the window needs from the editor, and nothing more."""

    announce: Callable[[str], None]
    #: The connection in use: ``copilot`` or ``codex``.
    connection: str
    #: ``(approver, host) -> DocumentTaskRunner``; the editor builds the engine.
    make_runner: Callable[[Any, Any], Any]
    #: ``(bridge, note) -> EditorHost`` over the document (AgentTaskHost).
    make_host: Callable[[Any, Callable[[str], None]], Any]
    #: ``(name, work, on_success=, on_failure=)``: one worker job.
    submit: Callable[..., None] | None = None
    #: The window's title: "Do a Document Task" in the editors; an app task
    #: names its own ("Find and Record"), codex.md Phase 4c.
    title: str = words.TITLE
    #: The instruction field's F1 sentence, for what this window works on.
    instruction_help: str = ""
    #: An instruction filled in, selected, for the person to send or change
    #: (Propose Alt Text, a pre-flight check). Nothing is sent until Enter.
    starter: str = ""
    #: The app's :class:`~quill.ui.ai_task_notify.TaskNotifier`: a notice and an
    #: opt-in Windows notification when the task needs you or ends while the
    #: app is in the background (#2559). ``None`` tells nothing.
    notifier: Any = None
    #: The app's :class:`~quill.ui.agent_insight_commands.TaskInsight`: what the
    #: window's own insight controls ask of the app (#2538).
    insight: Any = None


class ApprovalDialog(wx.Dialog):
    """One step, one sentence, three answers (codex.md 5.3)."""

    def __init__(self, parent: Any, summary: str) -> None:
        super().__init__(parent, title="Allow This Step?")  # words.APPROVAL_TITLE
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        label = wx.StaticText(self, label="What will happen")
        # Single-line and read-only: the reader says the sentence as focus lands
        # here, and Enter still presses the default button, Allow once.
        self.summary = wx.TextCtrl(self, value=summary, style=wx.TE_READONLY)
        set_accessible_name(self.summary, "What will happen")
        self.summary.SetHelpText(
            "What the task wants to do next, in one sentence. Enter allows it once; "
            "Escape does not allow it."
        )
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.summary, 0, wx.EXPAND | wx.ALL, _PAD)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.AddStretchSpacer(1)
        self.once = wx.Button(self, wx.ID_OK, "Allow &once")
        self.once.SetHelpText("Lets this one step happen. The next step asks again.")
        self.task = wx.Button(self, wx.ID_YES, "Allow for this &task")
        self.task.SetHelpText(
            "Lets steps like this one happen until this task ends, without asking "
            "again. The next task asks afresh."
        )
        self.task.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_YES))
        self.deny = wx.Button(self, wx.ID_CANCEL, "&Don't allow")
        self.deny.SetHelpText("Stops this step. The task carries on without it, or ends.")
        for button in (self.once, self.task, self.deny):
            row.Add(button, 0, wx.LEFT, _PAD)
        sizer.Add(row, 0, wx.EXPAND | wx.ALL, _PAD)
        self.once.SetDefault()
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Allow &once",
            cancel_id=wx.ID_CANCEL,
            cancel_label="&Don't allow",
        )
        self.SetInitialSize(dip_size(self, 560, 160))
        self.Centre()
        self.summary.SetFocus()


def ask_approval(parent: Any, summary: str) -> ApprovalChoice:
    """Show :class:`ApprovalDialog` and say which answer was chosen."""
    dialog = ApprovalDialog(parent, summary)
    try:
        result = show_modal_dialog(dialog, words.APPROVAL_TITLE)
    finally:
        dialog.Destroy()
    if result == wx.ID_OK:
        return ApprovalChoice.ONCE
    if result == wx.ID_YES:
        return ApprovalChoice.TASK
    return ApprovalChoice.DENY


class AgentWindow(AgentQueueMixin, AgentWindowInsightMixin, AgentNoticesMixin, wx.Frame):
    """The conversation, the status line, the instruction, Send, Stop and Close."""

    def __init__(self, parent: Any, hooks: AgentTaskHooks) -> None:
        super().__init__(parent, title="Do a Document Task")  # words.TITLE
        if hooks.title and hooks.title != words.TITLE:
            self.SetTitle(hooks.title)  # an app task names its own (codex.md Phase 4c)
        self._hooks = hooks
        self._approval = UiApprovalBridge(
            post=wx.CallAfter,
            present=self._present,
            present_user_input=self._present_user_input,
        )
        self._runner: Any = None
        self._host_bridge: Any = None
        self._running = False
        self._reply: list[str] = []
        self._replied = False
        self._speech_budget = TaskAnnouncementBudget()
        #: The instruction last sent, and the one held at a provider's limit (#2617).
        self._last_instruction = ""
        self._held = ""
        #: Whether "Allow for this task" was chosen in the task running now (#2578).
        self._granted = False
        #: Whether this turn has already raised its one "needs you" notice (#2559).
        self._needs_you_told = False

        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)
        transcript_label = wx.StaticText(panel, label="&Conversation")
        self.transcript = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_accessible_name(self.transcript, "Conversation")
        self.transcript.SetHelpText(
            "Everything said in this task: what you asked, each step taken, and the "
            "summary at the end. Read it with the arrow keys."
        )
        sizer.Add(transcript_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.transcript, 1, wx.EXPAND | wx.ALL, _PAD)
        self.status = _read_only(
            panel,
            sizer,
            "Status",
            words.status_line(hooks.connection),
            "Which AI is doing the task, and whether it is working, stopping or done.",
            grow=False,
        )
        field_label = wx.StaticText(panel, label="&Instruction")
        self.instruction = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self.instruction, "Instruction")
        self.instruction.SetHelpText(
            "Type what you want done to this document, then press Enter. While a "
            "task runs, Enter queues what you type for when the turn ends, and "
            "Control Shift Enter steers the running turn with it."
        )
        if hooks.instruction_help != _DOCUMENT_HELP:
            self.instruction.SetHelpText(hooks.instruction_help)  # an app task's own
        self.instruction.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.send())
        sizer.Add(field_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.instruction, 0, wx.EXPAND | wx.ALL, _PAD)
        self._build_queue(panel, sizer)  # Queued messages and Steer (#2549)

        self.send_button = wx.Button(panel, label="&Send")
        self.send_button.SetHelpText(
            "Starts a task with what you typed. While a task runs, it queues your "
            "message to be sent when the turn ends."
        )
        self.send_button.Bind(wx.EVT_BUTTON, lambda _e: self.send())
        self.stop_button = wx.Button(panel, label="S&top")
        self.stop_button.SetHelpText(
            "Stops the task now. Changes already applied stay, and each can be undone "
            "with Control Z."
        )
        self.stop_button.Bind(wx.EVT_BUTTON, lambda _e: self.stop())
        self.stop_button.Disable()
        self.resume_button = wx.Button(panel, label="Resu&me")
        self.resume_button.SetHelpText(
            "Carries on a task that paused at your AI's usage limit, from where it "
            "stopped. Nothing is sent again until you press it."
        )
        self.resume_button.Bind(wx.EVT_BUTTON, lambda _e: self.resume())
        self.resume_button.Disable()
        self.ask_first_button = wx.Button(panel, label="Ask &First")
        self.ask_first_button.SetHelpText(
            "Turns off every broader approval at once: steps allowed for this task, "
            "and in a project, running commands without asking. Every step that "
            "changes something asks first again."
        )
        self.ask_first_button.Bind(wx.EVT_BUTTON, lambda _e: self.ask_first())
        close = _close_row(
            self,
            sizer,
            self.send_button,
            self.steer_button,
            self.stop_button,
            self.resume_button,
            self.ask_first_button,
        )
        close.SetHelpText("Closes this window, stopping a task that is still running.")
        self._add_insight_row(panel, sizer)  # quill/ui/agent_window_insight.py

        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_ACTIVATE, self._on_notice_activate)
        self._bind_return()  # what a background turn said is said on return
        from quill.ui.update_apply import hold_while_open

        # An update must not restart under this window's unfinished work (#2560).
        hold_while_open(self, self._unfinished)
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroyed)
        self.SetInitialSize(dip_size(self, 640, 520))
        self.Centre()
        if hooks.starter:
            self.instruction.SetValue(hooks.starter)
            self.instruction.SelectAll()
        focus_on(self, self.instruction)

    # -- what the person does ------------------------------------------------ #

    def send(self) -> None:
        """Start a task with the instruction, or send it to the one running."""
        text = self.instruction.GetValue().strip()
        if not text:
            return
        if self._running and self._runner is not None:
            self._send_while_running(text)  # queued, or kept (#2549, #2622)
            return
        self.instruction.Clear()
        self._write(words.transcript_line("You", text))
        self._release_hold()  # a new instruction replaces a held one
        self._last_instruction = text
        self._start(text)

    def resume(self) -> None:
        """Carry on a task held at a limit -- only ever because the person asked."""
        if self._running or not self._held:
            self._hooks.announce(words.NOTHING_TO_RESUME)
            return
        instruction = self._held
        self._release_hold()
        self._write(words.RESUMED)
        self._start(instruction)

    def ask_first(self) -> None:
        """One step back to ask-first (#2578): drop every broader approval now."""
        gate = getattr(getattr(self._runner, "registry", None), "gate", None)
        dropped = bool(gate is not None and gate.revoke_task_grants()) or self._granted
        dropped = self._drop_broader_modes() or dropped
        self._granted = False
        if not dropped:
            self._hooks.announce(words.ALREADY_ASKING)
            return
        self._write(words.ASK_FIRST_DONE)
        self._set_status(words.WORKING if self._running else "")
        self._hooks.announce(words.ASK_FIRST_DONE)

    def _drop_broader_modes(self) -> bool:
        """A window's own broader modes (a project's bypass); True when one was on."""
        return False

    def _release_hold(self) -> None:
        self._held = ""
        self.resume_button.Disable()

    def stop(self) -> None:
        """Stop: the session's cancel, and every open question answered Don't allow."""
        if self._held and not self._running:  # Stop cancels a hold (#2617)
            self._release_hold()
            self.stop_button.Disable()
            self._write(words.HOLD_ENDED)
            self._set_status("Stopped.")
            self._hooks.announce(words.HOLD_ENDED)
            return
        self._close_notice()  # a stopped task's question no longer needs an answer
        if not self._running or self._runner is None:
            return
        self._set_status(words.STOPPING)
        self._hold_queue()  # what is queued stays queued; Stop sends nothing
        self._halt()

    def _halt(self) -> None:
        """End the task touching no control: Stop's work, and a window destroyed under it."""
        self._approval.cancel()
        if self._host_bridge is not None:
            self._host_bridge.cancel()  # a worker waiting on the editor is released too
        if self._runner is not None:
            self._runner.cancel()  # the session, and a running command's whole tree

    def _on_destroyed(self, event: Any) -> None:
        """The app closing destroys this window with no close event: stop then too (#2562)."""
        if event.GetEventObject() is self and self._running:
            self._running = False
            self._halt()
        self._forget_notice(event)
        event.Skip()

    # -- the task ------------------------------------------------------------- #

    def _start(self, instruction: str) -> None:
        from quill.core.ai.approvals import UiThreadBridge

        self._approval.reset()
        self._host_bridge = UiThreadBridge(wx.CallAfter)
        host = self._hooks.make_host(self._host_bridge, self._write)
        try:
            runner = self._hooks.make_runner(self._approval, host)
            runner.emit = self._emit
            session = runner.start(instruction)
        except Exception as error:  # noqa: BLE001 - a task that cannot start says why
            said = str(error) or words.NO_ENGINE
            self._write(said)
            self._hooks.announce(said)
            return
        self._runner = runner
        self._attach_queue(session)
        self._running = True
        self._reply = []
        self._replied = False
        self._needs_you_told = False
        self._speech_budget = TaskAnnouncementBudget()
        self.stop_button.Enable()
        self._set_status(words.WORKING)
        submit = self._hooks.submit or _thread_submit
        submit(
            "quill-ai-document-task",
            lambda **_k: runner.finish(session.run()),
            on_success=lambda _n, outcome: wx.CallAfter(self._finished, outcome),
            on_failure=lambda _n, error: wx.CallAfter(self._failed, error),
        )

    def _emit(self, event: AgentEvent) -> None:
        """Called on the worker: hand each event to the UI thread."""
        wx.CallAfter(self._on_event, event)

    def _on_event(self, event: AgentEvent) -> None:
        if not self:
            return
        if event.kind is AgentEventKind.AGENT_TEXT_DELTA:
            self._reply.append(event.summary)
            self._replied = True
        elif event.kind in _STEP_EVENTS and event.summary:
            self._flush_reply()
            self._write(event.summary)
            message = self._speech_budget.message(event)
            if message:
                self._tell(message)

    def _flush_reply(self) -> None:
        text = "".join(self._reply).strip()
        self._reply = []
        if text:
            from quill.core.ai.text_only import as_text

            name = words.engine_name(self._hooks.connection)
            self._write(words.transcript_line(name, as_text(text)))

    def _finished(self, outcome: Any) -> None:
        self._running = False
        if not self:
            return
        self._flush_reply()
        if outcome.answer and not self._replied:  # an engine that sent no pieces
            self._reply = [str(outcome.answer)]
            self._flush_reply()
        summary = str(outcome.summary)
        if outcome.error:
            summary = f"{summary} {outcome.error}".strip()
        self._write(summary)
        detail = str(getattr(outcome, "detail", "") or "")
        if detail:  # the raw words, one line below, never spoken (#2612)
            self._write(words.details_line(detail))
        self._granted = False  # a "for this task" grant ends with the task
        paused = getattr(outcome, "status", "") == "paused"
        if paused:  # held, never resubmitted: Resume or Stop is the person's (#2617)
            self._held = self._last_instruction
            self.resume_button.Enable(bool(self._held))
        self.stop_button.Enable(paused)
        status_text = str(getattr(outcome, "status_text", "") or "")
        self._set_status(status_text or summary.split(".", 1)[0] + ".")
        self._tell(summary)  # the outcome: spoken and brailled once, in front
        # A turn held at a limit waits on Resume or Stop: that is needing you.
        if paused:
            self._notify(task_notify.EVENT_NEEDS_YOU)
        else:
            self._notify(task_notify.EVENT_FAILED if outcome.error else task_notify.EVENT_FINISHED)
        self._after_turn(outcome)  # the next queued message, or what still waits

    def _failed(self, error: BaseException) -> None:
        self._running = False
        self._granted = False
        said = str(getattr(error, "sentence", "") or error) or "The task could not finish."
        if self:
            self._write(said)
            self.stop_button.Disable()
            self._set_status("Stopped.")
        self._tell(said)
        self._notify(task_notify.EVENT_FAILED)  # stopped: waiting on the person
        self._after_turn(None)

    # -- the approval question ------------------------------------------------ #

    def _present(self, request: ApprovalRequest) -> None:
        """On the UI thread: ask, and answer the waiting worker whatever happens."""
        choice = ApprovalChoice.DENY
        try:
            if self:
                self._notify_needs_you()
                choice = ask_approval(self, request.summary)
        finally:
            request.answer(choice)
            self._notice_answered()
        if choice is ApprovalChoice.TASK and self:
            # A broader mode names its scope and stays in sight all turn (#2578).
            self._granted = True
            self._write(words.task_grant_note(request.summary))
            self._set_status(words.WORKING)

    def _present_user_input(
        self, question: str, choices: tuple[str, ...], allow_freeform: bool
    ) -> UserInputAnswer | None:
        """Use native wx prompts for agent questions; never guess on dismissal.

        The title names the connection actually asking -- GitHub Copilot, Codex
        or the person's own AI -- not always Copilot (#3511).
        """
        asker = words.engine_name(self._hooks.connection)
        title = f"{asker} needs your answer"
        launcher = wx.Window.FindFocus()
        if launcher is None or not self.IsDescendant(launcher):
            launcher = self.instruction
        self._notify_needs_you()
        try:
            if choices:
                options = list(choices)
                other_index = len(options) if allow_freeform else None
                if allow_freeform:
                    options.append("Enter a different answer")
                dialog = wx.SingleChoiceDialog(self, question, title, options)
                answer: UserInputAnswer | None = None
                choose_freeform = False
                try:
                    apply_modal_ids(
                        dialog,
                        affirmative_id=wx.ID_OK,
                        affirmative_label="Choose answer",
                        cancel_id=wx.ID_CANCEL,
                        cancel_label="Cancel",
                    )
                    ok_button = dialog.FindWindow(wx.ID_OK)
                    if ok_button is not None:
                        ok_button.SetDefault()
                    result = show_modal_dialog(dialog, title, announce=self._say_in_front)
                    if result != wx.ID_OK:
                        return None
                    selection = dialog.GetSelection()
                    if selection < 0:
                        raise RuntimeError(f"The {asker} answer choice was not selected.")
                    if selection == other_index:
                        choose_freeform = True
                    else:
                        answer = UserInputAnswer(options[selection], was_freeform=False)
                finally:
                    dialog.Destroy()
                if choose_freeform:
                    return self._present_text_answer(question, title, asker)
                return answer
            if not allow_freeform:
                raise ValueError(f"{asker} requested input without choices or freeform answers.")
            return self._present_text_answer(question, title, asker)
        finally:
            self._notice_answered()
            if self and not self.IsBeingDeleted():
                focus_on(self, launcher)
                if self.IsShown() and launcher and launcher.IsEnabled():
                    launcher.SetFocus()

    def _present_text_answer(self, question: str, title: str, asker: str) -> UserInputAnswer | None:
        dialog = wx.TextEntryDialog(self, question, title)
        try:
            apply_modal_ids(
                dialog,
                affirmative_id=wx.ID_OK,
                affirmative_label="Submit answer",
                cancel_id=wx.ID_CANCEL,
                cancel_label="Cancel",
            )
            text = dialog.GetTextCtrl()
            if text is not None:
                text.SetHelpText(f"Type your answer. Cancel tells {asker} you chose not to answer.")
                text.SetFocus()
            ok_button = dialog.FindWindow(wx.ID_OK)
            if ok_button is not None:
                ok_button.SetDefault()
            result = show_modal_dialog(dialog, title, announce=self._say_in_front)
            if result != wx.ID_OK:
                return None
            return UserInputAnswer(dialog.GetValue(), was_freeform=True)
        finally:
            dialog.Destroy()

    # -- plumbing ---------------------------------------------------------------- #

    def _write(self, line: str) -> None:
        """Add a line to the transcript, silently (the reader reaches it by Shift+Tab)."""
        if not self or not line.strip():
            return
        selection = self.transcript.GetSelection()
        prefix = "\n\n" if self.transcript.GetLastPosition() else ""
        self.transcript.AppendText(prefix + line.strip())
        self.transcript.SetSelection(*selection)

    def _set_status(self, state: str) -> None:
        parts = [state.rstrip(".")] if state else []
        if self._granted:
            parts.append(words.GRANTS_STATUS)
        line = ". ".join(parts) + ("." if parts and state.endswith(".") else "")
        self.status.SetValue(words.status_line(self._hooks.connection, line))

    def _unfinished(self) -> str:
        """What an update restart would lose here, as a clause, or "" (#2560)."""
        if not self or self.IsBeingDeleted() or not self.IsShown():
            return ""  # closing (a closed window has already stopped its task)
        if self._running:
            return f"{self.GetTitle()} is still running a task"
        if self.instruction.GetValue().strip():
            return f"An instruction typed in {self.GetTitle()} has not been sent"
        return self._queue_unfinished()

    def _on_close(self, event: Any) -> None:
        if self._running:
            self.stop()
        event.Skip()


def _thread_submit(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
    from quill.ui.update_download import thread_submit

    thread_submit(name, work, on_success=on_success, on_failure=on_failure)
