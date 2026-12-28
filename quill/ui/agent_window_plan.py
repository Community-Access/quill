"""Shared native Plan First workflow for document, project and audited app task windows.

Planning/approval are distinct turns. Unsent drafts and queued messages stay
put, and the existing worker/harness/permission paths are reused.
Only apps with an audited read-only tool allowlist expose this setting.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.ai.conversation_model import RecordKind, SessionState
from quill.core.ai.plan_first import ApprovedPlan, PlanChoice
from quill.ui.agent_plan_review import plan_ready_sentence, show_agent_plan_review
from quill.ui.agent_presenting_output import REVIEW_HELD, presenting


class AgentPlanFirstMixin:
    _hooks: Any
    _runner: Any
    _model: Any
    _running: bool
    _last_instruction: str

    def _build_plan_first(self, panel: wx.Window, sizer: wx.Sizer) -> None:
        self._plan_checkbox = None
        self._plan_first_menu = None
        self._plan_review_button = None
        self._plan_review_menu = None
        self._plan_pending_item = None
        self._plan_running = False
        self._plan_protected = False
        self._last_plan_mode = False
        if not getattr(self._hooks, "plan_first_available", False):
            return
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._plan_checkbox = wx.CheckBox(panel, label="Plan First")
        self._plan_checkbox.SetHelpText(
            "The next instruction can only read and search. Review its editable plan "
            "before explicitly approving a separate supervised execution."
        )
        self._plan_review_button = wx.Button(panel, label="Review Plan...")
        self._plan_review_button.SetHelpText(
            "Read or edit the proposed plan. Only Approve and Start starts work; "
            "Escape keeps the review waiting."
        )
        self._plan_review_button.Disable()
        self._plan_review_button.Bind(wx.EVT_BUTTON, lambda _event: self.review_plan())
        row.Add(self._plan_checkbox, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row.Add(self._plan_review_button, 0)
        sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, 8)
        # The shared host has an existing View menu. Keep Plan First as one
        # window-local Task command, reachable by F10 as well as by Tab.
        bar = self.GetMenuBar()  # type: ignore[attr-defined]
        if bar is not None:
            menu = wx.Menu()
            from quill.core.ai.agent_window_menu import PLAN_FIRST, REVIEW_PLAN

            self._plan_first_menu = menu.AppendCheckItem(wx.ID_ANY, PLAN_FIRST)
            self._plan_review_menu = menu.Append(wx.ID_ANY, REVIEW_PLAN)
            self._plan_review_menu.Enable(False)
            self.Bind(
                wx.EVT_MENU,
                lambda event: self._set_plan_first(event.IsChecked()),
                self._plan_first_menu,
            )  # type: ignore[attr-defined]
            self.Bind(wx.EVT_MENU, lambda _event: self.review_plan(), self._plan_review_menu)  # type: ignore[attr-defined]
            self._plan_checkbox.Bind(
                wx.EVT_CHECKBOX, lambda event: self._set_plan_first(event.IsChecked())
            )
            bar.Append(menu, "Task")

    def _set_plan_first(self, enabled: bool) -> None:
        if self._plan_checkbox is not None:
            self._plan_checkbox.SetValue(enabled)
        if self._plan_first_menu is not None:
            self._plan_first_menu.Check(enabled)

    def stage_terminal_plan_first(self) -> bool:
        """Only select the existing review-first mode; never launch a task."""
        control = getattr(self, "_plan_checkbox", None)
        if control is None or not control.IsEnabled():
            self._hooks.announce("Plan First is not available here. Your instruction is kept.")
            return False
        from quill.ui.agent_presenting_output import presenting

        pending = getattr(getattr(self, "pending", None), "waiting", None)
        if (
            self._running
            or getattr(self, "_held", None)
            or self._plan_review_waiting()
            or (callable(pending) and pending())
            or presenting(self)
        ):
            self._hooks.announce(
                "Finish or dismiss the current work first. Your instruction is kept."
            )
            return False
        self._set_plan_first(True)
        return True

    def _plan_checked(self) -> bool:
        control = getattr(self, "_plan_checkbox", None)
        return bool(control is not None and control.GetValue())

    def _plan_review_waiting(self) -> bool:
        item = getattr(self, "_plan_pending_item", None)
        return bool(item is not None and item.waiting)

    def _plan_launch(self, *, planning: bool | None, approved: ApprovedPlan | None) -> bool:
        planning = self._plan_checked() if planning is None else planning
        self._plan_running = bool(planning and approved is None)
        self._plan_protected = self._plan_running or approved is not None
        # A resumed held approved execution goes back through read-only planning,
        # not a replay of the previous one-shot approval.
        self._last_plan_mode = self._plan_protected
        return self._plan_running

    def _plan_launch_failed(self) -> None:
        self._plan_running = False
        self._plan_protected = False

    def _review_pending_plan(self, outcome: Any) -> bool:
        """At the completed planning boundary, park work and expose review."""
        if not self._plan_running:
            return False
        self._plan_running = False
        controller = getattr(self._runner, "plan_first", None)
        snapshot = controller.review if controller is not None else None
        if snapshot is None or getattr(outcome, "status", "") != "completed":
            return False
        mark = getattr(self, "_mark", None)
        if callable(mark):
            mark("plan")
        self._write(snapshot.text, kind=RecordKind.PLAN)  # type: ignore[attr-defined]
        self._plan_pending_item = self._pending_add(  # type: ignore[attr-defined]
            "Review the proposed plan before starting any work."
        )
        self._plan_review_button.Enable()
        if getattr(self, "_plan_review_menu", None) is not None:
            self._plan_review_menu.Enable(True)
        self.stop_button.Enable()  # type: ignore[attr-defined]
        self._set_status("Plan waiting for your review.")  # type: ignore[attr-defined]
        self._tell(plan_ready_sentence(snapshot.text))  # type: ignore[attr-defined]
        return True

    def _clear_plan_request(self, *, accepted: bool) -> None:
        item = self._plan_pending_item
        self._plan_pending_item = None
        self._pending_done(  # type: ignore[attr-defined]
            item,
            "Plan review answered." if accepted else "Plan review dismissed.",
            withdrawn=not accepted,
            accepted=accepted,
        )
        self._notice_answered()  # type: ignore[attr-defined]
        self._model.set_state(SessionState.DONE)
        if self._plan_review_button is not None:
            self._plan_review_button.Disable()
        if getattr(self, "_plan_review_menu", None) is not None:
            self._plan_review_menu.Enable(False)
        self.stop_button.Disable()  # type: ignore[attr-defined]

    def _stop_plan_review(self) -> bool:
        if not self._plan_review_waiting():
            return False
        self._runner.plan_first.cancel()
        self._clear_plan_request(accepted=False)
        self._write("Plan review dismissed. No execution started.")  # type: ignore[attr-defined]
        self._model.finish("stopped")
        self._set_status("Stopped.")  # type: ignore[attr-defined]
        self._hooks.announce("Plan review dismissed. No execution started.")
        return True

    def answer_pending(self, item: Any) -> None:
        """Use the actual pending-decision route, not a separate guess at a row."""
        if item is getattr(self, "_plan_pending_item", None) and self._plan_review_waiting():
            self.review_plan()
            return
        super().answer_pending(item)  # type: ignore[misc]

    def review_plan(self) -> None:
        if presenting(self):
            self._hooks.announce(REVIEW_HELD)
            return
        from quill.ui.agent_runtime_window import AgentRuntimeMixin

        if not AgentRuntimeMixin._task_authorized(self):
            return
        if not AgentRuntimeMixin._document_target_ready(self):
            return
        if self._running or not self._plan_review_waiting():
            self._hooks.announce("No plan is waiting for review.")
            return
        controller = self._runner.plan_first
        snapshot = controller.review
        if snapshot is None:
            return
        target = getattr(self._hooks, "document_target", None)
        revision = target.snapshot() if target is not None else None

        def same_document() -> bool:
            if not AgentRuntimeMixin._task_authorized(self):
                return False
            if not AgentRuntimeMixin._document_target_ready(self):
                return False
            if target is not None and not target.unchanged(revision):
                self._hooks.announce(
                    "The document or selection changed during plan review. Review again."
                )
                return False
            return True

        result = show_agent_plan_review(
            self,
            controller,
            snapshot,
            self._hooks.announce,
            announce_ready=False,  # type: ignore[arg-type]
            still_current=same_document,
        )
        if result is None or result.choice is PlanChoice.ANSWER_LATER:
            return
        if not AgentRuntimeMixin._task_authorized(self):
            return
        if result.choice is PlanChoice.APPROVE_START:
            coach = getattr(self, "coach", None)
            if coach is not None and coach.GetValue():
                self._hooks.announce(
                    "Turn off Coach mode and review the plan again before execution."
                )
                return
            if result.approved is None:
                return
        self._clear_plan_request(accepted=True)
        mark = getattr(self, "_mark", None)
        if callable(mark):
            mark("plan")
        self._write("Reviewed plan:\n" + result.snapshot.text, kind=RecordKind.PLAN)  # type: ignore[attr-defined]
        if result.choice is PlanChoice.APPROVE_DONT_START:
            self._set_status("Plan approved. Not started.")  # type: ignore[attr-defined]
            self._hooks.announce("Plan approved. No execution started.")
            return
        if result.choice is PlanChoice.KEEP_PLANNING:
            prompt = (
                f"{result.snapshot.instruction}\n\n"
                f"Revise this plan, still read-only:\n{result.snapshot.text}\n\n"
                f"Planning note: {result.note}"
            )
            self._write_message("You", prompt)  # type: ignore[attr-defined]
            self._last_instruction = prompt
            AgentRuntimeMixin._authorization_remember(self, prompt)
            self._start(prompt, planning=True)  # type: ignore[attr-defined]
            return
        if result.approved is not None:
            prompt = "Start the explicitly reviewed plan:\n" + result.snapshot.text
            self._write_message("You", prompt)  # type: ignore[attr-defined]
            self._last_instruction = prompt
            AgentRuntimeMixin._authorization_remember(self, prompt)
            self._start(prompt, approved=result.approved)  # type: ignore[attr-defined]
