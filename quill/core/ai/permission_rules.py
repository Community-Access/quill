"""Permission rules as one readable document: action, resource, effect (#2616).

One rule shape for everything an agent may be allowed, asked about or refused,
in place of two vocabularies (the per-project command allow list and the
broker's profile table). A rule is one line of text::

    run       pytest          allow
    run       pytest --pdb    ask
    run       rm *            deny
    tool      doc.run_command ask
    category  web             deny

The first word is the **action**, the last word is the **effect** (``allow``,
``ask`` or ``deny``) and everything between is the **resource**. Blank lines
and lines starting with ``#`` are comments. A document reads top to bottom:

- **The last rule that matches wins.** A later line is an exception to an
  earlier one, which is how a person writes "allow pytest, but ask for
  ``pytest --pdb``".
- **Deny beats ask beats allow** when one operation touches several resources
  (:func:`combine`): a compound command is as strict as its strictest part.
- **Admin policy can only tighten** (:func:`tighten`): the organization's rules
  are evaluated beside the person's, and the stricter effect is the answer.
- **No match means ask** (:data:`DEFAULT_EFFECT`), unless the caller names
  another default. Silence never allows.

Actions:

- ``run`` -- a command line in a project. A resource with no ``*`` matches that
  exact command, or that command followed by a space and more ("pytest" covers
  "pytest -q tests"); ``*`` matches any run of characters.
- ``tool`` -- one of QUILL's own agent tools, by name (``doc.apply_patch``).
  A tool rule may be ``ask`` or ``deny`` only: a step that changes something
  always asks, unless the person chose "Allow for this task", which stays in
  memory and ends with the task.
- ``category`` -- a broker category (``web``, ``read_document`` ...). The four
  safety profiles are rule documents of this kind (:mod:`quill.core.ai.permissions`).

The person's rules are stored in QUILL's app data keyed by the project's path,
**never in the repository**: a cloned project must not be able to pre-approve
its own ``rm -rf``. The floor in :mod:`quill.core.ai.permissions`
(``run_quill_command`` reaches only ``SAFE_TOOL_IDS``) is code, not a rule, and
no document can loosen it.

Idea informed by OpenCode's ordered permission rules (anomalyco, MIT), Visual
Studio Code's single terminal auto-approve map (Microsoft, MIT) and Blind
Pilot's in-memory grants (serrebidev, MIT; a fork of Claude Code Reader by
doubletaponair). Re-implemented; no code copied.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from quill.core.error_codes import CodedError

__all__ = [
    "ACTIONS",
    "ACTION_CATEGORY",
    "ACTION_RUN",
    "ACTION_TOOL",
    "DEFAULT_EFFECT",
    "Effect",
    "Match",
    "Rule",
    "RuleProblem",
    "RulesError",
    "TOOL_DENIED",
    "combine",
    "evaluate",
    "format_rule",
    "format_rules",
    "matches",
    "parse",
    "parse_strict",
    "rule_sentence",
    "tighten",
]

ACTION_RUN = "run"
ACTION_TOOL = "tool"
ACTION_CATEGORY = "category"
ACTIONS: tuple[str, ...] = (ACTION_RUN, ACTION_TOOL, ACTION_CATEGORY)


class Effect(StrEnum):
    """What a rule decides. Ordered by strictness: allow < ask < deny."""

    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


#: Said to the agent when a rule denies one of QUILL's tools.
TOOL_DENIED = (
    "Not permitted: the person's permission rules do not allow this tool. "
    "Do not try another way; tell the person, who can change the rule."
)

#: What silence means: a thing no rule mentions is asked about.
DEFAULT_EFFECT = Effect.ASK

_STRICTNESS: dict[Effect, int] = {Effect.ALLOW: 0, Effect.ASK: 1, Effect.DENY: 2}


@dataclass(frozen=True, slots=True)
class Rule:
    """One line: this action, on this resource, has this effect."""

    action: str
    resource: str
    effect: Effect
    #: The 1-based line it came from in its document; 0 for a rule built in code.
    line: int = 0


@dataclass(frozen=True, slots=True)
class RuleProblem:
    """A line that is not a rule, and why, in a sentence the person can act on."""

    line: int
    text: str
    reason: str

    @property
    def sentence(self) -> str:
        return f"Line {self.line}: {self.reason}"


@dataclass(frozen=True, slots=True)
class Match:
    """An evaluation's answer, and the rule that gave it (None: nothing matched)."""

    effect: Effect
    rule: Rule | None = None


class RulesError(CodedError):
    """A rules document that cannot be saved as written."""

    code = "QUILL-AI-RULES-INVALID"

    def __init__(self, problems: Sequence[RuleProblem]) -> None:
        self.problems = tuple(problems)
        super().__init__(" ".join(p.sentence for p in self.problems))


def parse(text: str) -> tuple[list[Rule], list[RuleProblem]]:
    """Read a rules document: its rules in order, and every line that is not one."""
    rules: list[Rule] = []
    problems: list[RuleProblem] = []
    for number, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):  # as an editor counts
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3:
            problems.append(
                RuleProblem(number, line, "a rule needs an action, a resource and an effect.")
            )
            continue
        action, effect_word = parts[0].lower(), parts[-1].lower()
        resource = " ".join(parts[1:-1])
        if action not in ACTIONS:
            problems.append(
                RuleProblem(
                    number,
                    line,
                    f'"{parts[0]}" is not an action. Use run, tool or category.',
                )
            )
            continue
        try:
            effect = Effect(effect_word)
        except ValueError:
            problems.append(
                RuleProblem(
                    number,
                    line,
                    f'"{parts[-1]}" is not an effect. End the line with allow, ask or deny.',
                )
            )
            continue
        if action == ACTION_TOOL and effect is Effect.ALLOW:
            problems.append(
                RuleProblem(
                    number,
                    line,
                    "a tool rule can be ask or deny. A step that changes something "
                    "always asks, unless you choose Allow for this task.",
                )
            )
            continue
        rules.append(Rule(action, resource, effect, number))
    return rules, problems


def parse_strict(text: str) -> list[Rule]:
    """The document's rules, or :class:`RulesError` naming every bad line."""
    rules, problems = parse(text)
    if problems:
        raise RulesError(problems)
    return rules


def _pattern(resource: str) -> re.Pattern[str]:
    pieces = (re.escape(piece) for piece in resource.split("*"))
    return re.compile(".*".join(pieces), re.DOTALL)


def matches(rule: Rule, action: str, resource: str) -> bool:
    """True when *rule* speaks about this action on this resource."""
    if rule.action != action:
        return False
    wanted = " ".join(rule.resource.split())
    actual = " ".join(resource.split())
    if action != ACTION_RUN:
        wanted, actual = wanted.lower(), actual.lower()
    if "*" in wanted:
        return _pattern(wanted).fullmatch(actual) is not None
    if action == ACTION_RUN:
        # A command the person typed covers that command with more after it.
        return actual == wanted or actual.startswith(wanted + " ")
    return actual == wanted


def evaluate(
    rules: Iterable[Rule],
    action: str,
    resource: str,
    *,
    default: Effect = DEFAULT_EFFECT,
) -> Match:
    """The last rule that matches wins; with none, *default*."""
    found: Rule | None = None
    for rule in rules:
        if matches(rule, action, resource):
            found = rule
    if found is None:
        return Match(default, None)
    return Match(found.effect, found)


def combine(effects: Iterable[Effect]) -> Effect:
    """One operation, several resources: deny beats ask beats allow.

    No resource at all is asked about, never allowed.
    """
    strictest: Effect | None = None
    for effect in effects:
        if strictest is None or _STRICTNESS[effect] > _STRICTNESS[strictest]:
            strictest = effect
    return DEFAULT_EFFECT if strictest is None else strictest


def tighten(person: Effect, policy: Effect | None) -> Effect:
    """Admin policy beside the person's rules: the stricter of the two, always.

    ``None`` means the policy says nothing about this. A policy can turn an
    allow into an ask or a deny; it can never turn a deny or an ask into an
    allow.
    """
    if policy is None:
        return person
    return policy if _STRICTNESS[policy] > _STRICTNESS[person] else person


def format_rule(rule: Rule) -> str:
    """One rule as its line of text."""
    return f"{rule.action}  {rule.resource}  {rule.effect.value}"


def format_rules(rules: Iterable[Rule], header: str = "") -> str:
    """A rules document: the header as comment lines, then one line per rule."""
    lines = [f"# {line}".rstrip() for line in header.splitlines()] if header else []
    if lines:
        lines.append("")
    lines.extend(format_rule(rule) for rule in rules)
    return "\n".join(lines) + "\n"


_EFFECT_WORDS: dict[Effect, str] = {
    Effect.ALLOW: "allowed without asking",
    Effect.ASK: "asks first",
    Effect.DENY: "never allowed",
}


def rule_sentence(rule: Rule) -> str:
    """One rule as a sentence, for a list a screen reader reads row by row."""
    how = _EFFECT_WORDS[rule.effect]
    if rule.action == ACTION_RUN:
        if rule.resource.strip() == "*":
            return f"Every command: {how}."
        return f"Command {rule.resource}: {how}."
    if rule.action == ACTION_TOOL:
        return f"Tool {rule.resource}: {how}."
    return f"Category {rule.resource.replace('_', ' ')}: {how}."
