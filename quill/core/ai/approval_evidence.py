"""Immutable process-local evidence for an existing native approval request.

This is not authority or positive voice eligibility. Nothing is persisted.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING

from quill.core.ai.permission_rules import Effect
from quill.core.ai.permissions import Decision, PermissionResult

if TYPE_CHECKING:
    from quill.core.ai.family_tools import FamilyTool


class ApprovalBoundary(StrEnum):
    """Conservative evidence only: neither value certifies local low-risk."""

    UNKNOWN = "unknown"
    MANUAL_REVIEW = "manual_review"


@dataclass(frozen=True, slots=True)
class ApprovalEvidence:
    """Snapshot for one live request, never a permission or reusable grant.

    The identity is opaque and process-local, unrelated to provider call IDs
    or the display sentence. The existing broker result is frozen and passed
    only when the real registry resolved it. Missing evidence stays unknown.
    """

    identity: object = field(default_factory=object, repr=False)
    broker_result: PermissionResult | None = field(default=None, repr=False)
    rule_effect: Effect | None = None
    rule_checked: bool = False
    boundary: ApprovalBoundary = ApprovalBoundary.UNKNOWN


def evidence_for(
    tool: FamilyTool,
    broker_result: PermissionResult | None,
    rule_effect: Effect | None,
    *,
    rule_checked: bool,
    read_category: bool,
) -> ApprovalEvidence:
    # No effective local/no-outward classification exists today. Even the
    # static read-only category is not a certificate for a particular call.
    invalid = broker_result is not None and (
        broker_result.category is not tool.category or broker_result.blocked
    )
    if invalid:
        # A real denied verdict never reaches a registry approval. Discard
        # inconsistent evidence (including a deny reason with a command ID).
        broker_result = None
    manual = (
        invalid
        or tool.mutating
        or tool.app == "vendor"
        or not read_category
        or rule_effect is not None
        or (
            broker_result is not None
            and broker_result.decision in (Decision.PREVIEW_REQUIRED, Decision.DENY)
        )
    )
    return ApprovalEvidence(
        broker_result=broker_result,
        rule_effect=rule_effect,
        rule_checked=rule_checked,
        boundary=ApprovalBoundary.MANUAL_REVIEW if manual else ApprovalBoundary.UNKNOWN,
    )
