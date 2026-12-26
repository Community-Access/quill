"""The native review never launches work and only explicit choice yields a token."""

from __future__ import annotations

import os
import sys

import pytest
import wx

from quill.core.ai.plan_first import PlanChoice, PlanFirst
from quill.ui import agent_plan_review


def test_plan_ready_announcement_counts_numbered_steps_once():
    assert agent_plan_review.plan_ready_sentence("# Plan\n1. Read\n2. Review") == (
        "The plan is ready. 2 steps."
    )
    assert agent_plan_review.plan_ready_sentence("Read first.") == "The plan is ready for review."


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx needs display"
)
@pytest.mark.parametrize("choice", list(PlanChoice))
def test_native_plan_review_decisions_leave_worker_unstarted(wx_session_app, monkeypatch, choice):
    parent = wx.Frame(None)
    model = PlanFirst()
    model.begin("Fix headings")
    snapshot = model.settle(completed=True, text="# Plan\n1. Read headings")
    assert snapshot
    spoken = []

    def select(dialog, _title):
        assert dialog.GetAffirmativeId() == wx.ID_NONE
        dialog.plan.ChangeValue("# Plan\n1. Preserve heading levels")
        dialog.choice = choice
        return wx.ID_CANCEL if choice is PlanChoice.ANSWER_LATER else wx.ID_OK

    monkeypatch.setattr(agent_plan_review, "show_modal_dialog", select)
    try:
        result = agent_plan_review.show_agent_plan_review(parent, model, snapshot, spoken.append)
        assert result and result.choice is choice
        assert result.snapshot.text.endswith("Preserve heading levels")
        assert (result.approved is not None) is (choice is PlanChoice.APPROVE_START)
        assert spoken == ["The plan is ready. 1 step."]
    finally:
        parent.Destroy()
