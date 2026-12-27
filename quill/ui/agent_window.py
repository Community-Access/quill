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

**Approvals (5.3, #2541).** A step that changes something asks first, in one
small dialog through ``show_modal_dialog``: one sentence on what will happen,
then Allow once, Allow for this task, Don't allow and Answer later, each on its
own button. Enter on the sentence answers nothing and Escape answers later
(:mod:`quill.ui.agent_approval` has the contract); Answer Question asks again.
An edit is then shown in Review AI Changes before anything is applied, and
every applied change is one Control Z. Nothing carries over between tasks.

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
from quill.core.ai.approvals import UiApprovalBridge
from quill.core.ai.conversation_model import ConversationModel, RecordKind, Session, SessionState
from quill.core.ai.events import AgentEvent, AgentEventKind
from quill.core.ai.parked_presentations import ParkedPresentations
from quill.core.ai.plan_first import ApprovedPlan
from quill.ui.accessible_names import set_accessible_name
from quill.ui.agent_approval import AgentApprovalsMixin, ApprovalDialog, ask_approval
from quill.ui.agent_origin_navigation import install_origin_navigation
from quill.ui.agent_presenting_output import protected_text
from quill.ui.agent_runtime_window import AgentRuntimeMixin
from quill.ui.agent_voice_host import AgentVoiceHooks, notify_composer_changed, speak_task_outcome
from quill.ui.agent_window_activity import STEP_EVENTS
from quill.ui.agent_window_grants import AgentGrantsMixin
from quill.ui.agent_window_insight import AgentWindowInsightMixin
from quill.ui.agent_window_notices import AgentNoticesMixin
from quill.ui.agent_window_plan import AgentPlanFirstMixin
from quill.ui.agent_window_questions import AgentQuestionsMixin
from quill.ui.agent_window_queue import AgentQueueMixin
from quill.ui.agent_window_replies import AgentRepliesMixin
from quill.ui.ai_prompt_box import add_send_key_toggle, make_prompt_box, set_purpose
from quill.ui.dpi import dip_size
from quill.ui.hosted_ai_dialogs import _PAD, _close_row, _read_only, focus_on
from quill.ui.native_agent_views import NativeAgentViews

__all__ = ["AgentTaskHooks", "AgentWindow", "ApprovalDialog", "ask_approval"]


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
    #: What the editor lends for Read in QUILL (:class:`~quill.ui.hosted_ai_chat_more.ChatTools`,
    #: #2530); ``None`` in an app with no editor, and the button is not built.
    chat_tools: Any = None
    plan_first_available: bool = False
    guided_available: bool = False
    voice: AgentVoiceHooks | None = None
    runtime_owner: Any = None
    editor_origin: Any = None
    document_target: Any = None


class AgentWindow(
    AgentRuntimeMixin,
    AgentRepliesMixin,
    AgentPlanFirstMixin,
    AgentQueueMixin,
    AgentGrantsMixin,
    AgentWindowInsightMixin,
    AgentApprovalsMixin,
    AgentQuestionsMixin,
    AgentNoticesMixin,
    wx.Frame,
):
    """The conversation, the status line, the instruction, Send, Stop and Close."""

    def __init__(self, parent: Any, hooks: AgentTaskHooks) -> None:
        super().__init__(parent, title="Do a Document Task")  # words.TITLE
        if hooks.title and hooks.title != words.TITLE:
            self.SetTitle(hooks.title)  # an app task names its own (codex.md Phase 4c)
        self._hooks = hooks
        self._approval = UiApprovalBridge(
            post=wx.CallAfter,
            present=self._present,  # the question, and its row in the queue (#2576)
            present_user_input=self._present_user_input,
            present_user_input_deferred=self._present_user_input_deferred,
        )
        self._runner: Any = None
        self._host_bridge: Any = None
        self._running = False
        self._reply: list[str] = []
        self._replied = False
        #: Every instruction and reply, for Messages and Read in QUILL (#2530).
        self._model = ConversationModel(
            Session(
                title=hooks.title,
                engine=hooks.connection,
                folder_or_document=getattr(hooks, "project", ""),
            )
        )
        self._turn_reply = ""
        self._speech_budget = self._new_budget()
        #: The instruction last sent, and the one held at a provider's limit (#2617).
        self._last_instruction = ""
        self._held = ""
        #: Whether "Allow for this task" was chosen in the task running now (#2578).
        self._granted = False
        self._parked = ParkedPresentations()
        #: Whether this turn has already raised its one "needs you" notice (#2559).
        self._needs_you_told = False

        panel = self._task_panel()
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
        self._views = NativeAgentViews(
            self._model,
            lambda row: self._append_classic(row.classic_text or ""),
            window=self,
            parent=panel,
            sizer=sizer,
            classic=self.transcript,
            composer=lambda: getattr(self, "instruction", None),
            announce=hooks.announce,
            window_kind="project_task"
            if type(self).__name__ == "ProjectTaskWindow"
            else "agent_task",
            chord_for=getattr(hooks.insight, "chord_for", None),
            guided_available=hooks.guided_available,
        )
        install_origin_navigation(self._views, hooks.editor_origin)
        field_label = wx.StaticText(panel, label="&Instruction")
        self.instruction = make_prompt_box(  # the send key and its rules (#2549)
            panel,
            name="Instruction",
            purpose=(
                "Type what you want done to this document. While a task runs, sending "
                "queues what you type for when the turn ends, and Steer adds it to the "
                "running turn"
            ),
            send=lambda: self.send(),
            announce=hooks.announce,
            steer=lambda: self.steer(),
        )
        if hooks.instruction_help:
            set_purpose(self.instruction, hooks.instruction_help)  # an app task's own
        sizer.Add(field_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        sizer.Add(self.instruction, 0, wx.EXPAND | wx.ALL, _PAD)
        add_send_key_toggle(panel, sizer, border=_PAD)
        self._views.attach_voice(hooks.voice, stop_task=self.stop)
        self._build_plan_first(panel, sizer)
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
        ask_first, grants = self._build_grant_buttons(panel)  # Ask First, Allowed for This Task
        self.answer_button = wx.Button(panel, label="A&nswer Question")
        self.answer_button.SetHelpText(
            "Opens the oldest waiting question or review. While it waits, nothing is "
            "allowed or refused, and the task does not go on."
        )
        self.answer_button.Bind(wx.EVT_BUTTON, lambda _e: self.answer_question())
        self.answer_button.Disable()
        close = _close_row(
            self,
            sizer,
            self.send_button,
            self.steer_button,
            self.stop_button,
            self.resume_button,
            ask_first,
            grants,
            self.answer_button,
        )
        close.SetHelpText("Closes this window, stopping a task that is still running.")
        self._add_insight_row(panel, sizer)  # quill/ui/agent_window_insight.py
        self._add_reply_row(panel, sizer, self.send_button)  # agent_window_replies.py

        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_ACTIVATE, self._on_notice_activate)
        self._bind_return()  # what a background turn said is said on return
        from quill.ui.update_apply import hold_while_open

        # An update must not restart under this window's unfinished work (#2560).
        hold_while_open(self, self._unfinished)
        self._register_runtime()
        self.Bind(wx.EVT_WINDOW_DESTROY, self._on_destroyed)
        size = dip_size(self, 780, 520)
        # Never narrower than the button row: eight buttons were cut off (#2590).
        needed = self.ClientToWindowSize(panel.GetBestSize()).width
        self.SetInitialSize(wx.Size(max(size.width, needed), size.height))
        self.Centre()
        if hooks.starter:
            self.instruction.SetValue(hooks.starter)
            self.instruction.SelectAll()
        focus_on(self, self.instruction)

    def _task_panel(self) -> wx.Panel:
        return wx.Panel(self)

    # -- what the person does ------------------------------------------------ #

    def send(self) -> None:
        """Start a task with the instruction, or send it to the one running."""
        if self._plan_review_waiting():
            self._hooks.announce("Review or dismiss the proposed plan first. Your draft is kept.")
            return
        raw = self.instruction.GetValue()
        views = getattr(self, "_views", None)
        notify_composer_changed(views)
        if views is not None and views.handle_terminal_command(raw):
            return
        if not AgentRuntimeMixin._document_target_ready(self):
            return
        text = raw.strip()
        if not text:
            return
        owner = getattr(self, "_context_owner", None)
        prepared = None
        if owner is not None and owner.draft.items:
            # Explicitly attached context cannot silently enter the queued or
            # steering paths. Review the exact payload for this one Send.
            prepared = owner.review(raw)
            if prepared is None or self._running or self._plan_review_waiting():
                return
        if self._running and self._runner is not None:
            self._send_while_running(text)  # queued, or kept (#2549, #2622)
            return
        self.instruction.Clear()
        if prepared is None:
            record = self._write_message("You", text)
        else:
            record = self._write_message("You", text, attachments=prepared.labels)
        self._release_hold()  # a new instruction replaces a held one
        self._last_instruction = text
        if prepared is None:
            start_direct = getattr(self, "_start_direct_restore", None)
            if callable(start_direct) and record is not None:
                start_direct(text, record)
            else:
                self._start(text)
        else:
            self._start(text, reviewed_context=prepared)
        if prepared is not None and self._running:
            owner.submitted(prepared)
        elif prepared is not None and not self.instruction.GetValue():
            self.instruction.ChangeValue(raw)

    def resume(self) -> None:
        """Carry on a task held at a limit -- only ever because the person asked."""
        if not AgentRuntimeMixin._document_target_ready(self):
            return
        if self._running or not self._held:
            self._hooks.announce(words.NOTHING_TO_RESUME)
            return
        instruction = self._held
        self._release_hold()
        self._write(words.RESUMED)
        if getattr(self, "_last_plan_mode", False):
            self._hooks.announce("Resuming read-only planning; execution still needs review.")
            self._start(instruction, planning=True)
        else:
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
        if self._stop_plan_review():
            return
        if self._held and not self._running:  # Stop cancels a hold (#2617)
            self._release_hold()
            self.stop_button.Disable()
            self._write(words.HOLD_ENDED)
            self._model.set_state(SessionState.STOPPED)
            self._set_status("Stopped.")
            self._hooks.announce(words.HOLD_ENDED)
            return
        self._close_notice()  # a stopped task's question no longer needs an answer
        if not self._running or self._runner is None:
            return
        self._hold_queue()  # what is queued stays queued; Stop sends nothing
        self._forget_cues()  # no cue that was waiting plays after Stop (#2587)
        AgentRuntimeMixin._stop_runtime(self)
        self._forget_questions()
        self._set_status(words.STOPPING)

    def _halt(self) -> None:
        """End the task touching no control: Stop's work, and a window destroyed under it."""
        self._parked.clear()  # each is answered Don't allow just below
        self._approval.cancel()
        self._pending_withdraw_all()
        if self._host_bridge is not None:
            self._host_bridge.cancel()  # a worker waiting on the editor is released too
        if self._runner is not None:
            self._runner.cancel()  # the session, and a running command's whole tree

    def _on_destroyed(self, event: Any) -> None:
        """The app closing destroys this window with no close event: stop then too (#2562)."""
        if event.GetEventObject() is self and self._running:
            self._running = False
            self._halt()
        if event.GetEventObject() is self:
            AgentRuntimeMixin._release_runtime(self)
            self._views.close()
        self._forget_notice(event)
        event.Skip()

    # -- the task ------------------------------------------------------------- #

    def _start(
        self,
        instruction: str,
        *,
        planning: bool | None = None,
        approved: ApprovedPlan | None = None,
        reviewed_context: Any = None,
    ) -> None:
        from quill.ui.agent_guided_host import configure_supervision

        if not AgentRuntimeMixin._document_target_ready(self):
            return
        self._approval.reset()
        read_only = self._plan_launch(planning=planning, approved=approved)
        try:
            if reviewed_context is not None:
                raise ValueError("Project attachments require a project task.")
            if approved is not None:
                runner = self._runner
                configure_supervision(self, runner)
                self._host_bridge.reset()
                session = runner.start_approved_plan(approved)
            else:
                host = AgentRuntimeMixin._prepare_runtime_host(self)
                runner = self._hooks.make_runner(self._approval, host)
                configure_supervision(self, runner)
                runner.emit = self._emit
                self._watch_usage(runner)
                session = runner.start_plan(instruction) if read_only else runner.start(instruction)
        except Exception as error:  # noqa: BLE001 - a task that cannot start says why
            self._plan_launch_failed()
            said = str(error) or words.NO_ENGINE
            self._write(said, kind=RecordKind.ERROR)
            self._model.finish("error", error=True)
            self._hooks.announce(said)
            return
        self._runner = runner
        self._attach_queue(session)
        self._running = True
        self._model.set_state(SessionState.WORKING)
        self._stream_begin(instruction)
        self._reply = []
        self._replied = False
        self._needs_you_told = False
        self._speech_budget = self._new_budget()  # Outcomes, Steps or Quiet (#2607)
        self.stop_button.Enable()
        self._set_status(words.WORKING)
        AgentRuntimeMixin._submit_prepared_runtime(
            self,
            "quill-ai-document-task",
            lambda: runner.finish(session.run()),
            on_success=lambda outcome: self._finished(outcome),
            on_failure=lambda error: self._failed(error),
            fallback_submit=_thread_submit,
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
        elif event.kind in STEP_EVENTS and event.summary:
            self._flush_reply()
            self._record_event(event, visible=True)
            self._stream_event(event)
            message = self._speech_budget.message(event)
            if message:
                self._tell(message)
        elif event.summary:
            self._record_event(event, visible=False)

    def _record_event(self, event: AgentEvent, *, visible: bool) -> None:
        from quill.core.ai.conversation_event_adapter import record_event

        record_event(self._model, event, visible=visible)

    def _flush_reply(self) -> None:
        text = "".join(self._reply).strip()
        self._reply = []
        if text:
            from quill.core.ai.text_only import as_text

            name = words.engine_name(self._hooks.connection)
            self._write_message(name, text, shown=as_text(text))

    def _finished(self, outcome: Any) -> None:
        self._running = False
        if not self:
            return
        self._forget_questions()
        self._stream_outcome(outcome)
        self._flush_reply()
        if outcome.answer and not self._replied:  # an engine that sent no pieces
            self._reply = [str(outcome.answer)]
            self._flush_reply()
        summary = str(outcome.summary)
        if outcome.error:
            summary = f"{summary} {outcome.error}".strip()
        self._write(summary, kind=RecordKind.ERROR if outcome.error else RecordKind.NOTE)
        self._write_usage()  # what the turn used: written, not announced (#2564)
        detail = str(getattr(outcome, "detail", "") or "")
        if detail:  # the raw words, one line below, never spoken (#2612)
            self._write(words.details_line(detail))
        self._granted = False  # a "for this task" grant ends with the task
        paused = getattr(outcome, "status", "") == "paused"
        self._model.finish(str(getattr(outcome, "status", "") or ""), error=bool(outcome.error))
        if paused:  # held, never resubmitted: Resume or Stop is the person's (#2617)
            self._held = self._last_instruction
            self.resume_button.Enable(bool(self._held))
        self.stop_button.Enable(paused)
        status_text = str(getattr(outcome, "status_text", "") or "")
        self._set_status(status_text or summary.split(".", 1)[0] + ".")
        self._log_result(summary, failed=bool(outcome.error) or paused)  # for F9
        if self._review_pending_plan(outcome):
            self._notify(task_notify.EVENT_NEEDS_YOU)
            self._after_turn(None)  # never auto-start a queued instruction after planning
            return
        # The outcome: spoken and brailled once, in front, as the mode allows.
        speak_task_outcome(
            self, outcome, self._with_reply(self._outcome_words(summary, outcome), outcome), paused
        )  # #2530
        # A turn held at a limit waits on Resume or Stop: that is needing you.
        if paused:
            self._notify(task_notify.EVENT_NEEDS_YOU)
        else:
            self._notify(task_notify.EVENT_FAILED if outcome.error else task_notify.EVENT_FINISHED)
        self._after_turn(outcome)  # the next queued message, or what still waits

    def _failed(self, error: BaseException) -> None:
        self._running = False
        self._granted = False
        if self._plan_protected:
            self._halt()
            self._runner.abandon_plan_after_worker_failure()
        said = str(getattr(error, "sentence", "") or error) or "The task could not finish."
        if self:
            self._forget_questions()
            self._write(said, kind=RecordKind.ERROR)
            self._model.finish("error", error=True)
            self.stop_button.Disable()
            self._set_status("Stopped.")
            self._stream_failed(said)
            self._log_result(said, failed=True)
        self._tell(said)
        self._notify(task_notify.EVENT_FAILED)  # stopped: waiting on the person
        self._after_turn(None)
        self._plan_launch_failed()

    # -- plumbing ---------------------------------------------------------------- #

    def _write(self, line: str, *, kind: RecordKind = RecordKind.NOTE) -> None:
        """Add a line to the transcript, silently (the reader reaches it by Shift+Tab)."""
        if not self or not line.strip():
            return
        self._model.append(kind, line.strip(), classic_text=line.strip())

    def _append_classic(self, line: str) -> None:
        if not self:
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
        self.status.SetValue(protected_text(self, words.status_line(self._hooks.connection, line)))

    def _on_close(self, event: Any) -> None:
        if self._running or self._plan_review_waiting():
            self.stop()
        event.Skip()


def _thread_submit(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
    from quill.ui.update_download import thread_submit

    thread_submit(name, work, on_success=on_success, on_failure=on_failure)
