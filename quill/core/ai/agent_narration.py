"""How much an AI task says aloud while it works: Outcomes, Steps or Quiet (#2607).

One setting for every AI task window in the family, ``agent_narration``:

* **Outcomes** (the default): what a turn came to, once, and each distinct
  problem once. Steps stay in the conversation and in Agent Activity, unspoken.
  This is what the windows did before the setting existed.
* **Steps**: also each finished step, as its one sentence, and each applied
  edit with its size ("Changed cli.py: 3 lines added, 1 removed.").
* **Quiet**: only what cannot be left unsaid.

**Three things are outside the setting, in every mode** (the same invariant as
:mod:`quill.core.action_feedback`): a **failure** is always spoken, an outcome
that carries a **count** is always spoken, and a task that **needs you** asks
in its own dialog. No mode can turn a task that failed into silence.

:class:`NarrationBudget` is what a task window asks, once a turn. It has the
interface of the :class:`~quill.core.ai.event_bridge.TaskAnnouncementBudget`
it replaces, plus the outcome and step decisions, and it never says the same
sentence twice in a turn. It decides only *whether* a sentence is spoken; the
window speaks it through the announcement service, so it is brailled too.

Wording for any chooser comes from :data:`NARRATION_LABELS`, never retyped.

wx-free and strict-typed.
"""

from __future__ import annotations

import difflib
from pathlib import Path

from quill.core.ai.events import AgentEvent, AgentEventKind

__all__ = [
    "DEFAULT_MODE",
    "MODES",
    "NARRATION_HELP",
    "NARRATION_LABELS",
    "NARRATION_TITLE",
    "OUTCOMES",
    "QUIET",
    "SETTING",
    "STEPS",
    "STORE_FILE",
    "NarrationBudget",
    "changed_sentence",
    "edit_size_sentence",
    "load_mode",
    "normalize_mode",
    "save_mode",
]

#: The one key every app reads: QUILL and QUILL Lite in their settings, every
#: other app in :data:`STORE_FILE` under its own name.
SETTING = "agent_narration"

OUTCOMES = "outcomes"
STEPS = "steps"
QUIET = "quiet"
MODES: tuple[str, ...] = (OUTCOMES, STEPS, QUIET)
DEFAULT_MODE = OUTCOMES

#: What every chooser in the family calls the setting and its three modes.
NARRATION_TITLE = "Spoken progress of AI tasks"
NARRATION_LABELS: dict[str, str] = {
    OUTCOMES: "Outcomes",
    STEPS: "Steps",
    QUIET: "Quiet",
}
NARRATION_HELP = (
    "How much an AI task says aloud while it works. Outcomes, the default, says "
    "what each turn came to and each problem once. Steps also says each finished "
    "step and the size of each edit. Quiet says only failures, results that "
    "carry a count, and questions for you. Every step stays in the conversation "
    "and in Agent Activity whichever you choose."
)

#: Where the apps without a settings field keep their mode, one row per app.
STORE_FILE = "ai-narration.json"

#: The step events Steps speaks: a finished step, never a request or a text piece.
_STEP_KINDS = frozenset({AgentEventKind.TOOL_CALL_COMPLETED, AgentEventKind.PATCH_APPLIED})


def normalize_mode(value: object) -> str:
    """A stored mode, or :data:`DEFAULT_MODE` for anything unknown."""
    text = str(value or "").strip().lower()
    return text if text in MODES else DEFAULT_MODE


def _read(data_dir: Path) -> dict[str, object]:
    from quill.core.storage import read_json

    raw = read_json(data_dir / STORE_FILE, default={})
    return raw if isinstance(raw, dict) else {}


def load_mode(data_dir: Path, app: str) -> str:
    """*app*'s mode, from :data:`STORE_FILE`. Outcomes when nothing is stored."""
    return normalize_mode(_read(data_dir).get(str(app or "").strip()))


def save_mode(data_dir: Path, app: str, mode: str) -> None:
    """Store *app*'s mode, leaving every other app's row as it was."""
    from quill.core.storage import write_json_atomic

    rows = _read(data_dir)
    rows[str(app or "").strip()] = normalize_mode(mode)
    write_json_atomic(data_dir / STORE_FILE, rows)


# -- the size of an edit ------------------------------------------------------------- #


def _lines(count: int) -> str:
    return "1 line" if count == 1 else f"{count} lines"


def edit_size_sentence(before: str, after: str, name: str = "") -> str:
    """How big an edit was, from the diff's opcodes: lines changed, added, removed.

    ``replace`` opcodes count as changed lines (the longer side), ``insert`` as
    added and ``delete`` as removed, so the three numbers are the ones a person
    would count reading the diff.
    """
    old, new = before.splitlines(), after.splitlines()
    changed = added = removed = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
        None, old, new, autojunk=False
    ).get_opcodes():
        if tag == "replace":
            changed += max(i2 - i1, j2 - j1)
        elif tag == "insert":
            added += j2 - j1
        elif tag == "delete":
            removed += i2 - i1
    parts = []
    if changed:
        parts.append(f"{_lines(changed)} changed")
    if added:
        parts.append(f"{_lines(added)} added")
    if removed:
        parts.append(f"{_lines(removed)} removed")
    subject = f"Changed {name}" if name else "Changed"
    if not parts:
        return f"{subject}: no lines differ."
    return f"{subject}: {', '.join(parts)}."


def changed_sentence(kind: str, before: str, after: str, name: str) -> str:
    """One applied file change as a sentence: created, deleted, or an edit's size."""
    if kind == "create":
        return f"Created {name}: {_lines(len(after.splitlines()))}."
    if kind == "delete":
        return f"Deleted {name}."
    if kind == "rename":
        return f"Renamed {name}."
    return edit_size_sentence(before, after, name)


# -- what is spoken ------------------------------------------------------------------ #


class NarrationBudget:
    """One turn's speech: what the mode allows, and nothing said twice."""

    def __init__(self, mode: str = DEFAULT_MODE) -> None:
        self.mode = normalize_mode(mode)
        self._said: set[str] = set()

    def _once(self, sentence: str) -> str | None:
        sentence = sentence.strip()
        if not sentence or sentence in self._said:
            return None
        self._said.add(sentence)
        return sentence

    def problem(self, sentence: str) -> str | None:
        """A failure: spoken once in every mode. No mode silences it."""
        return self._once(sentence)

    def step(self, sentence: str) -> str | None:
        """A finished step or an applied edit: spoken in Steps only."""
        return self._once(sentence) if self.mode == STEPS else None

    def notice(self, sentence: str) -> str | None:
        """Worth knowing, not a failure (the plan is ready): not in Quiet."""
        return self._once(sentence) if self.mode != QUIET else None

    def message(self, event: AgentEvent) -> str | None:
        """What to say for an engine event, or ``None`` to stay silent."""
        if event.kind is AgentEventKind.ERROR:
            return self.problem(event.summary)
        if event.kind is AgentEventKind.WARNING and event.detail.get("announce") == "true":
            return self.problem(event.summary)
        if event.kind in _STEP_KINDS:
            return self.step(event.summary)
        return None

    def outcome(self, summary: str, *, failed: bool = False, counts: bool = False) -> str | None:
        """The turn's closing summary.

        Quiet drops a plain success. A failure (*failed*: an error, or a turn
        held for the person) and a summary that carries a count (*counts*:
        files changed, changes declined) are spoken in every mode.
        """
        if self.mode == QUIET and not failed and not counts:
            return None
        return summary.strip() or None
