"""Do a Project Task: the agent window, on a whole project folder (code.md 2.1, 5.2, 5.3).

The document task's window (:class:`~quill.ui.agent_window.AgentWindow`),
grown rather than copied: the same conversation, status line, instruction
field, task controls, approvals, and engines. Project commands have shortcuts:

- **Plan** (Alt+P) and **Changes** (Alt+H) put the cursor on the latest plan
  or list of changes in the conversation.
- **Output** (Alt+O) opens the last command's full output as a document.
- **Transcript** (Alt+R) opens the whole task as a document with a heading per
  turn, so H and Shift+H move through it.
- **Undo Last Turn** (Alt+U) puts every file the last turn changed back.
- **Explain Last Turn** (Alt+X) asks the agent what it changed and why, in
  plain words, without changing anything.
- **Coach mode** (Alt+A): the agent teaches and points, and the person types.
- **Allowed Commands** (Alt+W) and **Engine Tools** (Alt+L) are this
  project's own settings, kept in QUILL and never in the repository.

**One task, many turns.** The runner lives as long as the window, so each turn
hears what the earlier ones did and Undo Last Turn knows which turn was last.

**Focus (5.3).** Nothing here moves focus except a question the person is
waiting on in this window. When the task needs an answer while the person is
elsewhere in QUILL, it says once "The project task is waiting for your answer,
in its own window." and waits. App-owned tasks require a selected pending
question or Answer Question, rather than opening dialogs on activation.
When QUILL itself is in the background, nothing is spoken at all: the
opt-in AI task notification is the telling (#2559, :mod:`quill.ui.ai_task_notify`),
and coming back to QUILL says the waiting sentence once.

**Spoken (GATE-13):** the plan is ready, the task needs you, a distinct command failure,
a turn applied, undone or done. Everything else fills in silently, and every
spoken line goes through the announcement service, so it is brailled too.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import activity_stream as streams
from quill.core.ai import agent_cues
from quill.core.ai import agent_task_words as task_words
from quill.core.ai import project_task_words as words
from quill.core.ai.project import Project
from quill.core.ai.project_diagnostics import ProblemRun, problem_destination
from quill.core.ai.restore_identity import DirectRestoreLaunch
from quill.core.problems.model import Problem
from quill.ui.agent_approval import LATER
from quill.ui.agent_presenting_output import presenting
from quill.ui.agent_window import AgentTaskHooks, AgentWindow
from quill.ui.agent_window_activity import answer_words
from quill.ui.ai_prompt_box import set_purpose
from quill.ui.project_restore_window import ProjectRestoreWindowMixin
from quill.ui.project_task_layout import ProjectTaskPanel, fit_project_task
from quill.ui.project_task_output import ProjectTaskOutputMixin
from quill.ui.project_task_ui import ProjectWindowUi, _Waiting

__all__ = ["ProjectTaskHooks", "ProjectTaskWindow", "ProjectWindowUi"]

_PAD = 8


@dataclass
class ProjectTaskHooks(AgentTaskHooks):
    """The document task's hooks, plus what a project needs from the editor."""

    #: ``(path) -> None``: open a file (the output, the transcript) as a document.
    open_file: Callable[[Path], None] = field(default=lambda _p: None)
    #: Explicit jump to a verified source file, using the real editor.
    open_problem: Callable[[Path, int, int], bool] | None = None
    #: ``(paths) -> None``: reload files the task changed, keeping the cursor.
    files_changed: Callable[[list[Path]], None] = field(default=lambda _p: None)
    #: ``(name) -> None``: play a sound-scheme cue, when the editor has one.
    cue: Callable[[str], None] = field(default=lambda _n: None)
    #: The project's name, for the status line.
    project: str = ""
    context_project: Project | None = None
    current_project: Callable[[], Project | None] | None = None
    context_data: Path | None = None
    #: Coach mode at the start, and whether the turn should explain the last one.
    coach: bool = False
    explain_first: bool = False
    #: ``(runner) -> None``: the project's allowed commands and its bypass.
    edit_allowed: Callable[[Any], None] = field(default=lambda _r: None)
    #: ``(runner) -> None``: decision 4's per-engine opt-in for the vendor's tools.
    edit_engine_tools: Callable[[Any], None] = field(default=lambda _r: None)
    #: ``(report) -> None``: Undo refused because the person edited a file since;
    #: offer the comparison (code.md 4.5).
    undo_refused: Callable[[Any], None] = field(default=lambda _r: None)


class ProjectTaskWindow(ProjectRestoreWindowMixin, ProjectTaskOutputMixin, AgentWindow):
    """The agent window on a project, with its plan, changes, output and undo."""

    def __init__(self, parent: Any, hooks: ProjectTaskHooks) -> None:
        hooks.title = words.TITLE
        hooks.plan_first_available = True
        super().__init__(parent, hooks)
        self._project_hooks = hooks
        self._views.workbench.set_problem_navigation(self.jump_to_problem)
        self.ui = ProjectWindowUi(self)
        self._views._panels["changes"].install_pending_review(self.ui.review_selected)
        self._marks: dict[str, int] = {}
        self._present_next: list[_Waiting] = []
        self._told_waiting = False
        self.SetTitle(words.TITLE)  # the project is in the status line
        set_purpose(
            self.instruction,
            "Type what you want done in this project: a change, a question about the "
            "code, or what to test. The first non-Coach task plans read-only for your "
            "review. Plan First repeats that review on a later turn. While a task runs, "
            "sending queues what you type for "
            "when the turn ends, and Steer adds it to the running turn",
        )
        self._add_project_controls()
        self.refresh_guided_controls()
        self._context_owner = None
        if (
            hooks.context_project is not None
            and hooks.current_project is not None
            and hooks.context_data is not None
        ):
            from quill.ui.project_task_context_owner import ProjectTaskContextOwner

            self._context_owner = ProjectTaskContextOwner(
                self, hooks.context_project, hooks.current_project, hooks.context_data
            )
        self._fit_project_controls()
        self._set_status("")
        self.Bind(wx.EVT_ACTIVATE, self._on_activate)
        app = wx.GetApp()
        if app is not None:
            app.Bind(wx.EVT_ACTIVATE_APP, self._on_app_activate)
            self.Bind(wx.EVT_WINDOW_DESTROY, self._forget_app_activate)
        if hooks.explain_first:
            wx.CallAfter(self.explain_last_turn)

    # -- the controls a project adds ---------------------------------------------- #

    def _add_project_controls(self) -> None:
        panel = self.instruction.GetParent()
        sizer = panel.GetSizer()
        self.coach = wx.CheckBox(panel, label="Co&ach mode")
        self.coach.SetValue(self._project_hooks.coach)
        self.coach.SetHelpText(
            "When checked, the agent does not change files or run commands. It reads "
            "the project, explains, and points you to the file and line, and you make "
            "the change yourself. Good for learning."
        )
        sizer.Insert(sizer.GetItemCount() - 1, self.coach, 0, wx.LEFT | wx.RIGHT, _PAD)
        row = wx.WrapSizer(wx.HORIZONTAL)  # eight buttons: a second line, never clipped (#2590)
        specs = (
            ("&Plan", "Puts the cursor on the latest plan in the conversation.", self.go_to_plan),
            (
                "C&hanges",
                "Puts the cursor on the latest list of changes in the conversation.",
                self.go_to_changes,
            ),
            ("&Output", "Opens the last command's full output as a document.", self.open_output),
            (
                "T&ranscript",
                "Opens this whole task as a document, one heading per turn, so heading "
                "keys move through it. It is kept in QUILL, not in your project.",
                self.open_transcript,
            ),
            (
                "&Undo Last Turn",
                "Puts every file the last turn changed back as it was, and removes files "
                "it made. It refuses, and says which file, if you have edited one since.",
                self.undo_last_turn,
            ),
            (
                "E&xplain Last Turn",
                "Asks the agent what it changed in the last turn and why, in plain "
                "words. Nothing is changed.",
                self.explain_last_turn,
            ),
            (
                "Allo&wed Commands...",
                "This project's commands that run without asking, and the switch to run "
                "commands without asking at all.",
                lambda: self._project_hooks.edit_allowed(self._runner),
            ),
            (
                "Engine Too&ls...",
                "Which of the engine's own tools this project may use, as well as "
                "QUILL's. All off until you check them.",
                lambda: self._project_hooks.edit_engine_tools(self._runner),
            ),
        )
        self.project_buttons: dict[str, wx.Button] = {}
        for label, help_text, action in specs:
            button = wx.Button(panel, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, run=action: run())
            row.Add(button, 0, wx.RIGHT, _PAD)
            self.project_buttons[label.replace("&", "").rstrip(".")] = button
        sizer.Insert(
            sizer.GetItemCount() - 1, row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, _PAD
        )

    def refresh_guided_controls(self) -> None:
        from quill.ui.agent_guided_host import guided_selected

        for name in ("Allowed Commands", "Engine Tools"):
            button = getattr(self, "project_buttons", {}).get(name)
            if button is not None:
                button.Enable(not guided_selected(self))

    def _task_panel(self) -> ProjectTaskPanel:
        return ProjectTaskPanel(self)

    def _fit_project_controls(self) -> None:
        fit_project_task(self, self.instruction.GetParent(), self.transcript)

    # -- the task ------------------------------------------------------------------ #

    def _start(
        self,
        instruction: str,
        *,
        planning: bool | None = None,
        approved: Any = None,
        reviewed_context: Any = None,
        direct_restore: DirectRestoreLaunch | None = None,
    ) -> None:
        """Start a turn; the runner, and so the task's history, lives with the window."""
        if not AgentWindow._task_authorized(self):
            self._restore_unsent_authorization()
            return
        self._approval.reset()
        self.ui.reset()
        from quill.ui.agent_guided_host import configure_supervision

        coach = self.coach.GetValue()
        read_only = self._plan_launch(planning=planning, approved=approved)
        anchor = None
        if (
            direct_restore is None
            or read_only
            or approved is not None
            or reviewed_context is not None
        ):
            self._invalidate_direct_restore()
        try:
            if self._runner is None:
                from quill.core.ai.approvals import UiThreadBridge

                self._host_bridge = UiThreadBridge(wx.CallAfter)
                runner = self._hooks.make_runner(self._approval, self.ui)
                runner.emit = self._emit
                self._runner = runner
            configure_supervision(self, self._runner)
            context_args = (
                {"reviewed_context": reviewed_context} if reviewed_context is not None else {}
            )
            if approved is not None:
                if context_args:
                    raise ValueError("Review attached context in a new Send, not plan approval.")
                session = self._runner.start_approved_plan(approved)
            elif read_only:
                session = self._runner.start_plan(instruction, **context_args)
            else:
                check = getattr(self._runner, "direct_restore_anchor", None)
                if direct_restore is not None and not context_args and callable(check):
                    anchor = check(direct_restore, instruction, coach=coach)
                if anchor is None:
                    self._invalidate_direct_restore()
                else:
                    context_args["restore_anchor"] = anchor
                session = self._runner.start(instruction, coach=coach, **context_args)
            # The real runner may have routed the first ordinary task into its
            # read-only stage even when Plan First is unchecked. Park the queue
            # and expose review before launching any worker.
            if not read_only and getattr(self._runner, "planning_active", False):
                read_only = self._plan_launch(planning=True, approved=None)
        except Exception as error:  # noqa: BLE001 - a task that cannot start says why
            if anchor is not None:
                self._runner.abandon_restore_launch(anchor)
            self._authorization_pending = None
            self._plan_launch_failed()
            said = str(error) or task_words.NO_ENGINE
            from quill.core.ai.conversation_model import RecordKind

            self._write(said, kind=RecordKind.ERROR)
            self._model.finish("error", error=True)
            self._hooks.announce(said)
            return
        self._remember_direct_restore(anchor)
        self._write(words.turn_started(len(self._runner.turns), coach and not read_only))
        self._stream_begin(instruction)
        if self._bypass_on() and not self._plan_protected:
            self._write(words.BYPASS_TURN_NOTE)  # named for the whole turn (#2578)
        self._launch(session)

    def _launch(self, session: Any) -> None:
        runner = self._runner
        self._attach_queue(session)
        self._running = True
        from quill.core.ai.conversation_model import SessionState

        self._model.set_state(SessionState.WORKING)
        self._reply = []
        self._replied = False
        self._speech_budget = self._new_budget()
        self._told_waiting = False
        self._needs_you_told = False
        self.stop_button.Enable()
        self._set_status(task_words.WORKING)
        AgentWindow._submit_prepared_runtime(
            self,
            "quill-ai-project-task",
            lambda: runner.finish(session.run()),
            on_success=lambda outcome: self._turn_finished(outcome),
            on_failure=lambda error: self._failed(error),
            fallback_submit=_thread_submit,
        )

    def _turn_finished(self, outcome: Any) -> None:
        if self._runner is not None and self._runner.current_turn is not None:
            changes = self._runner.current_turn.changes
            if changes:
                self._mark("changes")
                self._write("Changes:\n" + "\n".join(f"- {c}" for c in changes))
        self._finished(outcome)

    def stop(self) -> None:
        """Stop: the session, the running command's whole tree, and every open question."""
        super().stop()  # also ends a task held at a limit, if there is one

    def _halt(self) -> None:
        self.ui.cancel()
        for waiting in self._present_next:
            waiting.answer(waiting.default)
        self._present_next = []
        super()._halt()  # their rows stay, and stop waiting (#2576)

    def explain_last_turn(self) -> None:
        if not AgentWindow._task_authorized(self) or self._running:
            return
        if self._runner is None or not self._runner.turns:
            self._hooks.announce(words.NOTHING_TO_EXPLAIN)
            return
        self._invalidate_direct_restore()
        self._approval.reset()
        self.ui.reset()
        self._write_message("You", words.EXPLAIN_REQUEST)
        self._stream_begin(words.EXPLAIN_REQUEST)
        session = self._runner.explain_last_turn()
        if session is not None:
            self._launch(session)

    def undo_last_turn(self) -> None:
        if self._running:
            self._hooks.announce(words.UNDO_WHILE_RUNNING)
            return
        if self._runner is None:
            self._hooks.announce(words.NOTHING_TO_UNDO)
            return
        self._invalidate_direct_restore()
        report = self._runner.undo_last_turn()
        self._write(report.sentence)
        if report.edited_since:
            self._project_hooks.undo_refused(report)  # the question says the sentence
            return
        self._hooks.announce(report.sentence)

    # -- what the runner sends ------------------------------------------------------ #

    def present(self, waiting: _Waiting) -> None:
        """Ask now if the person is in this window; otherwise say so once and wait."""
        if not self:
            waiting.answer(waiting.default)
            return
        if waiting.future.done():
            return
        waiting.item = self._pending_add(waiting.sentence)
        if waiting.changes is not None:
            from quill.core.ai.conversation_changes import add_review

            waiting.model_change_ids = list(add_review(self._model, waiting.changes))
            self.ui.bind_review(waiting, self._model)
        owned = bool(getattr(self, "_runtime_key", ""))
        if self.IsActive() and self._can_present_now():
            self._ask_now(waiting)
            return
        if owned:
            self._park(
                lambda: self._ask_now(waiting),
                item=waiting.item,
                done=waiting.future.done,
                announce_kept=False,
            )
        else:
            self._present_next.append(waiting)
        self._set_status(words.WAITING_STATUS)
        if self._told_waiting:
            return
        if _app_in_front():
            # Elsewhere in QUILL: say it once.
            self._tell_waiting()
            return
        # Outside QUILL: say nothing (5.3). The opt-in notice is the telling,
        # once a turn (#2559), and coming back to QUILL says it then.
        self._notify_needs_you()

    def _tell_waiting(self) -> None:
        self._told_waiting = True
        self._agent_cue(agent_cues.NEEDS_YOU)  # through the gate, like every cue
        self._hooks.announce(words.WAITING_ELSEWHERE)

    def _on_app_activate(self, event: Any) -> None:
        """Back in QUILL from another program: a question still waiting is said once."""
        event.Skip()
        if event.GetActive():
            wx.CallAfter(self._waiting_on_return)

    def _waiting_on_return(self) -> None:
        if not self or self._told_waiting or not (self._present_next or self._parked):
            return
        if self.IsActive() or not _app_in_front():
            return  # in this window its activation asks; still outside, say nothing
        self._tell_waiting()

    def _forget_app_activate(self, event: Any) -> None:
        event.Skip()
        from quill.ui.surface_lifetime import destroy_event_matches

        if not destroy_event_matches(event, self, self._runtime_destroy_id):
            return
        app = wx.GetApp()
        if app is not None:
            app.Unbind(wx.EVT_ACTIVATE_APP, handler=self._on_app_activate)

    def _ask_now(self, waiting: _Waiting) -> None:
        if waiting.future.done():
            # Stop (or closing the window) already answered this question with
            # "no" while its CallAfter was still queued: it must not open now.
            return
        if not AgentWindow._task_authorized(self, announce=False):
            waiting.answer(waiting.default)
            return
        if presenting(self):
            self._park(lambda: self._ask_now(waiting), item=waiting.item, done=waiting.future.done)
            return
        value = waiting.default
        try:
            value = waiting.ask()
        finally:
            if not AgentWindow._task_authorized(self, announce=False):
                value = waiting.default
            if isinstance(value, str) and value == LATER and self and self._running:
                # Answered "later" (#2541): nothing allowed, nothing refused.
                # Its row in the queue stays waiting (#2576).
                self._park(
                    lambda: self._ask_now(waiting),
                    item=waiting.item,
                    done=waiting.future.done,
                )
            else:
                value = waiting.default if value == LATER else value
                # Snapshot reviewed hunk choices before releasing the worker.
                if waiting.changes is not None:
                    from quill.core.ai.conversation_changes import settle_review

                    settle_review(
                        self._model,
                        waiting.changes,
                        waiting.model_change_ids,
                        approved=bool(value) and not waiting.future.done(),
                    )
                withdrawn = waiting.future.done()
                self._pending_done(
                    waiting.item,
                    answer_words(value),
                    accepted=not withdrawn and bool(value) and str(value) != "deny",
                    withdrawn=withdrawn,
                )
                waiting.answer(value)

                self._notice_answered()  # its notice is no longer New (#2559)
                if self and self._running:
                    self._set_status(task_words.WORKING)

    def _on_activate(self, event: Any) -> None:
        event.Skip()
        if getattr(self, "_runtime_key", ""):
            return  # Activation is not an answer to a parked request.
        if event.GetActive() and self._present_next and not getattr(self, "_answering_one", 0):
            queued, self._present_next = self._present_next, []
            for waiting in queued:
                wx.CallAfter(self._ask_now, waiting)

    def answer_pending(self, item: Any) -> None:
        """From Agent Activity: open the question behind *item*, as coming here would."""
        for waiting in list(self._present_next):
            if waiting.item is item:
                self._present_next.remove(waiting)
                # The question's dialog is owned by this window, so closing it
                # activates this window; the rest must stay queued for their rows.
                self._answering_one = True
                try:
                    self._ask_now(waiting)
                finally:
                    self._answering_one = False
                return
        super().answer_pending(item)

    def _notice_name(self) -> str:
        """A project's notice names the project only (the Project cell's words)."""
        return self._project_hooks.project or super()._notice_name()

    def _notice_is_project(self) -> bool:
        return True

    def _task_kind(self) -> str:
        return "project"

    def show_plan(self, steps: list[str]) -> None:
        if not self:
            return
        self._flush_reply()
        self._mark("plan")
        from quill.core.ai.conversation_model import RecordKind

        self._write(
            "Plan:\n" + "\n".join(f"{n}. {s}" for n, s in enumerate(steps, 1)), kind=RecordKind.PLAN
        )
        self._stream_plan(steps)
        if not self._plan_running:
            self._tell(self._speech_budget.notice(words.plan_ready(len(steps))) or "")

    def write(self, text: str) -> None:
        if self:
            self._flush_reply()
            self._write(text)
            self._stream_note(text)

    def command_finished(self, sentence: str, output: Path, ok: bool) -> None:
        if not self:
            return
        self._flush_reply()
        from quill.core.ai.conversation_model import RecordKind

        self._write(sentence, kind=RecordKind.COMMAND if ok else RecordKind.ERROR)
        self._stream_add(streams.ACTION if ok else streams.PROBLEM, sentence)
        self._say_result(sentence, ok)  # a failure in every mode; and its cue

    def show_problem_run(self, run: ProblemRun | None) -> None:
        if self:
            self._views.workbench.set_problem_run(run)

    def jump_to_problem(self, run: ProblemRun, problem: Problem) -> bool:
        project = getattr(self._runner, "project", None)
        open_problem = self._project_hooks.open_problem
        if project is None or open_problem is None:
            return False
        path = problem_destination(project, run, problem)
        return path is not None and open_problem(path, problem.line, problem.column)

    def files_were_changed(self, paths: list[Path]) -> None:
        self._project_hooks.files_changed(paths)

    # -- keys ------------------------------------------------------------------------- #

    def _queue_feeds_engine(self) -> bool:
        """A queued message is a turn of its own here: its heading, its own undo."""
        return False

    def _bypass_on(self) -> bool:
        allow = getattr(self._runner, "allow_list", None)
        return bool(
            allow is not None and allow.bypass and not getattr(self._runner, "supervised", False)
        )

    def _drop_broader_modes(self) -> bool:
        """Ask First turns the project's Run Commands Without Asking off, too."""
        allow = getattr(self._runner, "allow_list", None)
        if allow is None or not allow.bypass:
            return False
        allow.set_bypass(False)
        return True


def _app_in_front() -> bool:
    """The family's one in-front test, the one the notifier asks too."""
    from quill.ui.transcription_notify import app_in_front

    return app_in_front()


def _thread_submit(name: str, work: Any, *, on_success: Any, on_failure: Any) -> None:
    from quill.ui.update_download import thread_submit

    thread_submit(name, work, on_success=on_success, on_failure=on_failure)
