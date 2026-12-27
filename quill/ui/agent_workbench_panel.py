"""Native Workbench panes over real shared model and optional actual diagnostics."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

import wx

from quill.core.ai.agent_row_projection import reconcile_rows
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.ai.conversation_model import ConversationModel, ModelEvent, Session
from quill.core.ai.project_diagnostics import ProblemRun
from quill.core.problems.model import Problem, list_row
from quill.ui.agent_answer_list_panel import AgentAnswerListPanel, _report, _StableReport
from quill.ui.agent_views_host import ViewPosition
from quill.ui.ai_conversation_tools import read_message_as_text


@dataclass(frozen=True, slots=True)
class WorkbenchRow:
    id: str
    label: str


def change_rows(model: ConversationModel) -> tuple[WorkbenchRow, ...]:
    results = []
    for record in model.records:
        change = model.change_for(record.id)
        if change is None:
            continue
        state = (
            "Proposed"
            if change.accepted is None
            else "Accepted for application"
            if change.accepted
            else "Declined"
        )
        results.append(
            WorkbenchRow(record.id, f"{change.path}, {state}, {len(change.hunks)} hunks")
        )
        for index, _hunk in enumerate(change.hunks):
            results.append(
                WorkbenchRow(
                    f"{record.id}/hunk/{index}",
                    f"{change.path}, hunk {index + 1} of {len(change.hunks)}",
                )
            )
    return tuple(results)


class AgentWorkbenchPanel(AgentAnswerListPanel):
    """Sessions, Chat, Changes and Problems; never starts an agent or checker."""

    def __init__(
        self,
        parent: wx.Window,
        model: ConversationModel,
        *,
        composer: Callable[[], wx.TextCtrl | None],
        announce: Callable[[str], None],
        sessions: Callable[[], Iterable[ConversationModel]],
        open_session: Callable[[str], None],
        current_project: Callable[[], str] = lambda: "",
        jump_problem: Callable[[ProblemRun, Problem], bool] | None = None,
        saved_sessions: Callable[[], Iterable[Session]] = tuple,
        request_saved: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(
            parent,
            model,
            composer=composer,
            announce=announce,
            sessions=sessions,
            open_session=open_session,
            saved_sessions=saved_sessions,
            request_saved=request_saved,
        )
        self._current_project = current_project
        self._jump_problem = jump_problem
        self._run: ProblemRun | None = None
        self._change_rows: tuple[WorkbenchRow, ...] = ()
        self._problem_rows: tuple[WorkbenchRow, ...] = ()
        sizer = self.GetSizer()
        sizer.Add(wx.StaticText(self, label="Changes"), 0, wx.LEFT | wx.TOP, 8)
        self.changes = _report(
            self,
            "Changes",
            "Recorded file and hunk review decisions. Enter reads; no writes.",
            height=70,
        )
        sizer.Add(self.changes, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(wx.StaticText(self, label="Problems"), 0, wx.LEFT | wx.TOP, 8)
        self.problems = _report(
            self,
            "Problems",
            "Actual check results only. Enter jumps when authorized and known.",
            height=70,
        )
        sizer.Add(self.problems, 1, wx.EXPAND | wx.ALL, 8)
        self._change_list = _StableReport(self.changes)
        self._problem_list = _StableReport(self.problems)
        self.changes.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self.accessible_view())
        self.problems.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _event: self._jump())
        self.changes.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self.problems.Bind(wx.EVT_KILL_FOCUS, self._blur)
        self._refresh_extra()

    def reset(self, model: ConversationModel) -> None:
        super().reset(model)
        self._run = None
        self._change_rows = self._problem_rows = ()
        self._change_list.clear()
        self._problem_list.clear()
        self._refresh_extra()

    def on_model_event(self, event: ModelEvent) -> None:
        super().on_model_event(event)
        self._refresh_extra()

    def set_problem_navigation(self, jump: Callable[[ProblemRun, Problem], bool]) -> None:
        self._jump_problem = jump

    def set_problem_run(self, run: ProblemRun | None) -> None:
        self._run = run if run and run.project_key == self._current_project() else None
        self._refresh_extra()

    def _actual_run(self) -> ProblemRun | None:
        run = self._run
        return run if run is not None and run.project_key == self._current_project() else None

    def _refresh_extra(self) -> None:
        if not self:
            return
        focus = wx.Window.FindFocus()
        wanted = change_rows(self._model)
        delta = reconcile_rows(
            self._change_rows,
            wanted,
            focused_id=self._change_list.selected() if focus is self.changes else "",
        )
        self._change_list.apply(delta)
        self._change_rows = delta.rows
        run = self._actual_run()
        if run is None:
            rows = (WorkbenchRow("no-run", "No project check results available."),)
        else:
            summary = " ".join(run.report.notes) or "No checker result."
            rows = (WorkbenchRow(f"{run.id}/summary", summary),) + tuple(
                WorkbenchRow(
                    f"{run.id}/{index}", f"{problem.document or 'Unlocated'}: {list_row(problem)}"
                )
                for index, problem in enumerate(run.report.problems)
            )
        delta = reconcile_rows(
            self._problem_rows,
            rows,
            focused_id=self._problem_list.selected() if focus is self.problems else "",
        )
        self._problem_list.apply(delta)
        self._problem_rows = delta.rows

    def _blur(self, event: Any) -> None:
        wx.CallAfter(self._refresh_extra)
        event.Skip()

    def _selected_problem(self) -> tuple[ProblemRun, Problem] | None:
        run = self._actual_run()
        identity = self._problem_list.selected()
        if run is None or not identity.startswith(run.id + "/"):
            return None
        index = identity.rsplit("/", 1)[-1]
        if not index.isdecimal() or int(index) >= len(run.report.problems):
            return None
        return run, run.report.problems[int(index)]

    def _jump(self) -> None:
        item = self._selected_problem()
        if item is None or self._jump_problem is None or not self._jump_problem(*item):
            self._announce("No verified project location is available for this problem.")

    def accessible_view(self) -> None:
        focused = wx.Window.FindFocus()
        if focused not in (self.changes, self.problems):
            super().accessible_view()
            return
        identity = (
            self._change_list.selected()
            if focused is self.changes
            else self._problem_list.selected()
        )
        rows = self._change_rows if focused is self.changes else self._problem_rows
        text = next((row.label for row in rows if row.id == identity), "")
        if focused is self.changes and identity:
            record_id, _, hunk = identity.partition("/hunk/")
            change = self._model.change_for(record_id)
            if change is not None and hunk.isdecimal() and int(hunk) < len(change.hunks):
                patch = change.hunks[int(hunk)]
                text += "\nOriginal:\n" + patch.old_text
                text += "\nProposed:\n" + "\n".join(patch.new_lines)
        if text:
            completed = read_message_as_text(self, ChatMessage(1, 1, "Workbench", text))
            if completed and focused and focused.IsShownOnScreen():
                focused.SetFocus()

    def capture(self, focus: Any = None) -> ViewPosition:
        focus = wx.Window.FindFocus() if focus is None else focus
        if focus is self.changes:
            return ViewPosition(self._change_list.selected(), "workbench_changes")
        if focus is self.problems:
            return ViewPosition(self._problem_list.selected(), "workbench_problems")
        return super().capture(focus)

    def restore(self, position: ViewPosition) -> None:
        if position.pane == "workbench_changes":
            self._change_list.select(position.record_id)
            self.changes.SetFocus()
        elif position.pane == "workbench_problems":
            self._problem_list.select(position.record_id)
            self.problems.SetFocus()
        else:
            super().restore(position)

    def handle_pane_key(self, event: Any, editor: wx.Window | None = None) -> bool:
        if event.GetKeyCode() != wx.WXK_F6 or event.AltDown() or event.ControlDown():
            return False
        panes = [
            pane
            for pane in (
                self.sessions,
                self.messages,
                self.review,
                self.changes,
                self.problems,
                editor,
                self._composer(),
            )
            if pane
            and pane.IsShownOnScreen()
            and pane.IsEnabled()
            and wx.GetTopLevelParent(pane) is wx.GetTopLevelParent(self)
        ]
        focus = wx.Window.FindFocus()
        if not panes or focus not in panes:
            return False
        panes[(panes.index(focus) + (-1 if event.ShiftDown() else 1)) % len(panes)].SetFocus()
        return True
