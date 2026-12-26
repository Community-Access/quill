"""Plan approval is a revision-bound one-time choice, never tool consent."""

import pytest

from quill.core.ai.permissions import (
    Decision,
    PermissionBroker,
    PermissionCategory,
    PermissionRequest,
    RiskLevel,
)
from quill.core.ai.plan_first import ApprovedPlan, PlanChoice, PlanFirst, PlanningBroker


@pytest.mark.parametrize("category", list(PermissionCategory))
def test_planning_broker_never_expands_existing_profile(category):
    underlying = PermissionBroker(overrides={category: Decision.ALLOW})
    request = PermissionRequest(category, "test", RiskLevel.LOW)
    verdict = PlanningBroker(underlying).resolve(request)
    if category in (
        PermissionCategory.READ_SELECTION,
        PermissionCategory.READ_DOCUMENT,
        PermissionCategory.READ_WORKSPACE,
    ):
        assert verdict == underlying.resolve(request)
    else:
        assert verdict.decision is Decision.DENY


def test_review_token_needs_explicit_choice_exact_revision_and_single_consumption():
    model = PlanFirst()
    model.begin("Fix headings")
    original = model.settle(completed=True, text="# Plan\n1. Review headings")
    assert original
    assert model.decide(original, PlanChoice.APPROVE_START) is None
    assert model.decide(original, PlanChoice.APPROVE_DONT_START, confirmed=True) is None
    edited = model.edit(original, "# Plan\n1. Keep heading one")
    with pytest.raises(ValueError):
        model.decide(original, PlanChoice.APPROVE_START, confirmed=True)
    assert model.decide(edited, PlanChoice.KEEP_PLANNING, confirmed=True) is None
    with pytest.raises(ValueError):
        model.consume(ApprovedPlan(edited))
    approved = model.decide(edited, PlanChoice.APPROVE_START, confirmed=True)
    assert approved
    assert edited.text in model.consume(approved)
    with pytest.raises(ValueError):
        model.consume(approved)
    with pytest.raises(ValueError):
        model.decide(edited, PlanChoice.APPROVE_START, confirmed=True)


def test_cancel_revokes_plan_and_other_runner_cannot_use_it():
    first, second = PlanFirst(), PlanFirst()
    first.begin("Task")
    snapshot = first.settle(completed=True, text="1. Read")
    assert snapshot
    token = first.decide(snapshot, PlanChoice.APPROVE_START, confirmed=True)
    assert token
    with pytest.raises(ValueError):
        second.consume(token)
    first.cancel()
    with pytest.raises(ValueError):
        first.consume(token)
