"""Native Plan First review. It never launches any worker or grants a tool.

A host calls this only after its read-only runner settled a plan. The explicit
result lets that host decide whether to start a fresh, supervised task or
another read-only planning turn. Escape means answer later.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

import wx

from quill.core.ai.plan_first import ApprovedPlan, PlanChoice, PlanFirst, PlanSnapshot
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name


@dataclass(frozen=True, slots=True)
class PlanReviewResult:
    choice: PlanChoice
    snapshot: PlanSnapshot
    approved: ApprovedPlan | None = None
    note: str = ""


def plan_ready_sentence(text: str) -> str:
    steps = len(re.findall(r"(?m)^\s*\d+[.)]\s+\S", text))
    return (
        f"The plan is ready. {steps} step{'s' if steps != 1 else ''}."
        if steps
        else ("The plan is ready for review.")
    )


class AgentPlanReviewDialog(wx.Dialog):
    """Editable plan with explicit outcomes, no default execution button."""

    def __init__(self, parent: wx.Window, snapshot: PlanSnapshot) -> None:
        super().__init__(
            parent, title="Review Plan", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.choice = PlanChoice.ANSWER_LATER
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="&Plan text"), 0, wx.LEFT | wx.TOP, 8)
        self.plan = wx.TextCtrl(self, value=snapshot.text, style=wx.TE_MULTILINE)
        set_accessible_name(self.plan, "Editable plan")
        set_spoken_name(self.plan, "Editable plan")
        self.plan.SetHelpText(
            "Read and edit the proposed plan before approving. "
            "Typing and pressing Enter here only edit the plan, never start an action."
        )
        sizer.Add(self.plan, 1, wx.EXPAND | wx.ALL, 8)
        sizer.Add(wx.StaticText(self, label="Planning &note"), 0, wx.LEFT | wx.TOP, 8)
        self.note = wx.TextCtrl(self)
        set_accessible_name(self.note, "Optional planning note")
        set_spoken_name(self.note, "Optional planning note")
        self.note.SetHelpText("Optional clarification to use only if you choose Keep Planning.")
        sizer.Add(self.note, 0, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        for choice, label in (
            (PlanChoice.APPROVE_START, "Approve and &Start"),
            (PlanChoice.APPROVE_DONT_START, "Approve, &Don't Start"),
            (PlanChoice.KEEP_PLANNING, "&Keep Planning"),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(
                {
                    PlanChoice.APPROVE_START: "Start the reviewed plan with normal permissions.",
                    PlanChoice.APPROVE_DONT_START: "Keep the approved text; do not start any work.",
                    PlanChoice.KEEP_PLANNING: "Continue read-only planning with your note.",
                }[choice]
            )
            button.Bind(wx.EVT_BUTTON, lambda _event, item=choice: self._choose(item))
            buttons.Add(button, 0, wx.RIGHT, 8)
            if choice is PlanChoice.KEEP_PLANNING:
                button.SetDefault()
        cancel = wx.Button(self, wx.ID_CANCEL, label="Answer &Later")
        cancel.SetHelpText("Leave without approving or starting the plan.")
        cancel.Bind(wx.EVT_BUTTON, lambda _event: self._choose(PlanChoice.ANSWER_LATER))
        buttons.Add(cancel, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(sizer)
        size = dip_size(self, 780, 500)
        best = self.GetBestSize()
        self.SetInitialSize(wx.Size(max(best.width, size.width), max(best.height, size.height)))
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.SetAffirmativeId(wx.ID_NONE)
        self.plan.SetFocus()
        self.plan.SetInsertionPoint(0)

    def _choose(self, choice: PlanChoice) -> None:
        self.choice = choice
        self.EndModal(wx.ID_CANCEL if choice is PlanChoice.ANSWER_LATER else wx.ID_OK)


def show_agent_plan_review(
    parent: wx.Window,
    plan: PlanFirst,
    snapshot: PlanSnapshot,
    announce: Callable[[str], None],
    *,
    announce_ready: bool = True,
    still_current: Callable[[], bool] = lambda: True,
) -> PlanReviewResult | None:
    """Return an explicit local review decision; never execute it."""
    if plan.review is not snapshot:
        return None
    if announce_ready:
        announce(plan_ready_sentence(snapshot.text))
    dialog = AgentPlanReviewDialog(parent, snapshot)
    try:
        result = show_modal_dialog(dialog, "Review Plan")
        choice = dialog.choice if result == wx.ID_OK else PlanChoice.ANSWER_LATER
        text, note = dialog.plan.GetValue(), dialog.note.GetValue()
    finally:
        dialog.Destroy()
    if plan.review is not snapshot or not still_current():
        return None
    if text != snapshot.text and text.strip():
        snapshot = plan.edit(snapshot, text)
    if choice is PlanChoice.APPROVE_START and not text.strip():
        announce("The plan is empty. No task started.")
        return PlanReviewResult(PlanChoice.ANSWER_LATER, snapshot)
    approved = plan.decide(snapshot, choice, confirmed=choice is not PlanChoice.ANSWER_LATER)
    return PlanReviewResult(choice, snapshot, approved, note)
