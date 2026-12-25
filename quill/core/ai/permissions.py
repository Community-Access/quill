"""Permission Broker, risk levels, and safety profiles (PRD §10).

The broker is the single place that answers one question: *given the active
agent's risk level and the user's global safety profile, may this tool category
run, and how?* The answer is one of allow / deny / ask / preview_required.

This is wx-free core. The UI consumes a :class:`PermissionResult` and, when the
decision is ``ASK`` or ``PREVIEW_REQUIRED``, renders the prompt / diff review;
the broker itself never touches widgets and never performs the action.

**The profiles are rule documents (#2616).** Each safety profile is a few lines
of ``category  <name>  <effect>`` in the one rule shape the person's own
permission rules use (:mod:`quill.core.ai.permission_rules`); the last matching
line wins. :func:`profile_document` is the text.

**Floor (non-negotiable):** ``run_quill_command`` may only target an id in
:data:`quill.core.ai.agent.SAFE_TOOL_IDS`, regardless of profile. No profile can
loosen that, and the broker enforces it before consulting the profile table.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from functools import cache

from quill.core.ai.agent import SAFE_TOOL_IDS
from quill.core.ai.permission_rules import ACTION_CATEGORY, Effect, Rule, evaluate, parse_strict

__all__ = [
    "PermissionCategory",
    "Decision",
    "RiskLevel",
    "SafetyProfile",
    "PermissionRequest",
    "PermissionResult",
    "PermissionBroker",
    "profile_document",
    "profile_rules",
]


class PermissionCategory(StrEnum):
    """The tool categories the broker arbitrates (PRD §10 table)."""

    READ_SELECTION = "read_selection"
    READ_DOCUMENT = "read_document"
    READ_WORKSPACE = "read_workspace"
    #: The person's library beyond the open document: clip history, saved
    #: Beacon items, other documents (#2548). Denied in every profile; the
    #: bounds any read must fit are :mod:`quill.core.ai.library_read`.
    READ_LIBRARY = "read_library"
    MODIFY_SELECTION = "modify_selection"
    MODIFY_DOCUMENT = "modify_document"
    CREATE_FILE = "create_file"
    GITHUB = "github"
    TERMINAL = "terminal"
    WEB = "web"
    MEMORY = "memory"
    RUN_COMMAND = "run_command"
    # Agent tools beyond the editor (codex.md 5.2): a picture of the screen, a
    # recording, and a write that acts later (a scheduled recording). They ask
    # in every profile but Locked Down, which denies them.
    CAPTURE_SCREEN = "capture_screen"
    RECORD_AUDIO = "record_audio"
    SCHEDULE = "schedule"


class Decision(StrEnum):
    """How a request may proceed.

    Ordered by strictness via :data:`_STRICTNESS`: ``ALLOW`` < ``ASK`` <
    ``PREVIEW_REQUIRED`` < ``DENY``. Risk escalation only ever moves *up* this
    ordering (tightens); it never loosens a profile's default.
    """

    ALLOW = "allow"
    ASK = "ask"
    PREVIEW_REQUIRED = "preview_required"
    DENY = "deny"


class RiskLevel(StrEnum):
    """An agent's declared risk level (from its catalog entry)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SafetyProfile(StrEnum):
    """The user's global safety posture (Permissions tab)."""

    CAREFUL = "careful"
    BALANCED = "balanced"
    POWER_USER = "power_user"
    LOCKED_DOWN = "locked_down"


# Strictness ranking used to take the *stricter* of two decisions. Higher means
# more restrictive.
_STRICTNESS: dict[Decision, int] = {
    Decision.ALLOW: 0,
    Decision.ASK: 1,
    Decision.PREVIEW_REQUIRED: 2,
    Decision.DENY: 3,
}


def _stricter(a: Decision, b: Decision) -> Decision:
    """Return whichever decision is more restrictive."""
    return a if _STRICTNESS[a] >= _STRICTNESS[b] else b


# Each safety profile is one rule document (#2616,
# :mod:`quill.core.ai.permission_rules`): ``category  <name>  <effect>``, the
# last matching line winning. Balanced encodes the PRD §10 "Default" column;
# Careful tightens it; Power User loosens the low-risk reads and selection
# edits; Locked Down denies everything. Read top to bottom, a profile says
# "everything asks" and then names its exceptions.
_PROFILE_RULES: dict[SafetyProfile, str] = {
    SafetyProfile.CAREFUL: """
category  *               ask
category  read_selection  allow
category  terminal        deny
category  read_library    deny
""",
    SafetyProfile.BALANCED: """
category  *               ask
category  read_selection  allow
category  read_library    deny
""",
    SafetyProfile.POWER_USER: """
category  *                 ask
category  read_selection    allow
category  read_document     allow
category  modify_selection  allow
category  web               allow
category  memory            allow
category  run_command       allow
category  read_library      deny
""",
    SafetyProfile.LOCKED_DOWN: """
category  *  deny
""",
}

#: Categories whose "ask" is a reviewed preview: the person answers by reading
#: the change in the diff review, not a yes-or-no question.
_PREVIEWED: frozenset[PermissionCategory] = frozenset({
    PermissionCategory.MODIFY_SELECTION,
    PermissionCategory.MODIFY_DOCUMENT,
})

_EFFECT_DECISION: dict[Effect, Decision] = {
    Effect.ALLOW: Decision.ALLOW,
    Effect.ASK: Decision.ASK,
    Effect.DENY: Decision.DENY,
}


def profile_document(profile: SafetyProfile) -> str:
    """*profile* as its readable rule document."""
    return _PROFILE_RULES[profile].strip() + "\n"


@cache
def profile_rules(profile: SafetyProfile) -> tuple[Rule, ...]:
    """*profile*'s rules, parsed once. A profile with a bad line is a build error."""
    return tuple(parse_strict(_PROFILE_RULES[profile]))


def _profile_default(profile: SafetyProfile, category: PermissionCategory) -> Decision:
    """What *profile* says about *category*: the last matching rule wins."""
    effect = evaluate(profile_rules(profile), ACTION_CATEGORY, category.value).effect
    if effect is Effect.ASK and category in _PREVIEWED:
        return Decision.PREVIEW_REQUIRED
    return _EFFECT_DECISION[effect]


# Minimum strictness floor an agent's risk level imposes on every category. A
# higher-risk agent can only make the profile default stricter, never looser.
_RISK_FLOOR: dict[RiskLevel, Decision] = {
    RiskLevel.LOW: Decision.ALLOW,
    RiskLevel.MEDIUM: Decision.ASK,
    RiskLevel.HIGH: Decision.PREVIEW_REQUIRED,
    RiskLevel.CRITICAL: Decision.DENY,
}


@dataclass(frozen=True, slots=True)
class PermissionRequest:
    """A single ask: this agent wants to use this category, optionally on this
    command id (only meaningful for :attr:`PermissionCategory.RUN_COMMAND`)."""

    category: PermissionCategory
    agent_id: str
    agent_risk: RiskLevel
    command_id: str | None = None


@dataclass(frozen=True, slots=True)
class PermissionResult:
    """The broker's verdict for a :class:`PermissionRequest`."""

    decision: Decision
    category: PermissionCategory
    reason: str

    @property
    def allowed_outright(self) -> bool:
        """True only when no prompt or preview is needed."""
        return self.decision is Decision.ALLOW

    @property
    def blocked(self) -> bool:
        """True when the action must not proceed at all."""
        return self.decision is Decision.DENY


class PermissionBroker:
    """Resolve :class:`PermissionRequest` -> :class:`PermissionResult`.

    Stateless beyond the configured profile and per-category overrides, so it is
    cheap to construct and trivially testable. The active profile and any
    per-category overrides come from the Permissions tab settings.
    """

    def __init__(
        self,
        profile: SafetyProfile = SafetyProfile.BALANCED,
        *,
        overrides: dict[PermissionCategory, Decision] | None = None,
    ) -> None:
        self._profile = profile
        self._overrides = dict(overrides or {})

    @property
    def profile(self) -> SafetyProfile:
        return self._profile

    def resolve(self, request: PermissionRequest) -> PermissionResult:
        """Return the verdict, applying the floor, profile, overrides, and risk."""
        category = request.category

        # Non-negotiable floor: run_quill_command can only target SAFE_TOOL_IDS.
        if category is PermissionCategory.RUN_COMMAND:
            target = request.command_id or ""
            if target not in SAFE_TOOL_IDS:
                return PermissionResult(
                    decision=Decision.DENY,
                    category=category,
                    reason=(
                        f"Command {target!r} is not on the safe-tool allowlist; "
                        "no profile can permit it."
                    ),
                )

        base = self._overrides.get(category) or _profile_default(self._profile, category)
        risk_floor = _RISK_FLOOR[request.agent_risk]
        decision = _stricter(base, risk_floor)

        reason = (
            f"{self._profile.value} profile -> {base.value}; "
            f"{request.agent_risk.value}-risk agent floor -> {risk_floor.value}; "
            f"effective {decision.value}."
        )
        return PermissionResult(decision=decision, category=category, reason=reason)
