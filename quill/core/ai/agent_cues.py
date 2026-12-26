"""The sounds of an AI task: ten events, and the clip each one plays (#2587, #2617).

Every task window in the family posts the same ten named events, in both
editors and every app. Each row of :data:`AGENT_CUES` says what the event
means, its tier, how often it can fire in one turn, and which **existing**
sound-scheme event's clip it plays.

**Why existing clips.** A new sound is a sound-design decision for each pack,
and no clip is generated or replaced here. So an agent event borrows the clip
of the scheme event that already means the same thing, which keeps one note
identity across every pack that has that event, and keeps the person's own
switches: turning a scheme event off in Sound Scheme turns the agent cue off
with it. Two events (**command passed** and **stopped**) play nothing until a
pack has a clip of their own: no clip in today's packs means either without
also meaning something else. Each still has its row, and is still said in
words when the spoken-progress setting allows.

**The convention**: rising is started or arrived, falling is failed or taken
back, a repeated note wants you (:mod:`quill.core.sound_design`). A row's
``shape`` is what its clip actually does, computed from the recipe, and
``meets`` says whether that is what the convention asks; a row that does not
meet it says why.

**No cue loops**: nothing plays while a task is only thinking. **A cue never
replaces words**: failures and counts are still spoken and brailled by the
announcement path, whatever plays.

The flood rules are :class:`quill.core.sound_flood.CueGate`'s, with
:data:`PRIORITY`.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core import sound_design

__all__ = [
    "AGENT_CUES",
    "CHANGES_READY",
    "COMMAND_FAILED",
    "COMMAND_PASSED",
    "ERROR",
    "LIMIT_REACHED",
    "NEEDS_YOU",
    "PLAN_READY",
    "PRIORITY",
    "STOPPED",
    "TASK_DONE",
    "TASK_STARTED",
    "AgentCue",
    "clip_for",
    "design_table",
    "roster",
]

TASK_STARTED = "agent_task_started"
NEEDS_YOU = "agent_needs_you"
COMMAND_PASSED = "agent_command_passed"
COMMAND_FAILED = "agent_command_failed"
PLAN_READY = "agent_plan_ready"
CHANGES_READY = "agent_changes_ready"
TASK_DONE = "agent_task_done"
STOPPED = "agent_stopped"
ERROR = "agent_error"
LIMIT_REACHED = "agent_limit_reached"

TIER_NEEDS_YOU = "needs you"
TIER_WORTH_KNOWING = "worth knowing"
TIER_ROUTINE = "routine"


@dataclass(frozen=True)
class AgentCue:
    """One agent event: its meaning, its tier, and the clip it plays."""

    event: str
    name: str
    meaning: str
    tier: str
    #: How often it can fire in one turn.
    per_turn: str
    #: The sound-scheme event whose clip plays; ``""`` plays nothing.
    clip: str
    #: What the convention asks of it: rising, falling or repeated.
    asks: str
    #: Why this clip, or why none.
    why: str

    @property
    def shape(self) -> str:
        """What the clip actually does, from its recipe; ``""`` with no clip."""
        recipe = sound_design.recipe_for(self.clip) if self.clip else None
        return sound_design.direction(recipe) if recipe is not None else ""

    @property
    def meets(self) -> bool:
        """Whether the clip does what the convention asks."""
        return bool(self.clip) and self.shape == self.asks


AGENT_CUES: tuple[AgentCue, ...] = (
    AgentCue(
        TASK_STARTED,
        "Task started",
        "A turn has begun.",
        TIER_ROUTINE,
        "Once.",
        "ai_thinking_started",
        sound_design.RISING,
        "The AI family's own start: four notes up.",
    ),
    AgentCue(
        NEEDS_YOU,
        "Needs you",
        "The task is waiting for an approval or an answer.",
        TIER_NEEDS_YOU,
        "Once for each request.",
        "question",
        sound_design.REPEATED,
        "The message tone that already means an answer is needed. It rises "
        "rather than repeats: a repeated-note clip is a new sound, which is the "
        "pack owner's to add. It outranks every other cue instead.",
    ),
    AgentCue(
        COMMAND_PASSED,
        "Command passed",
        "A command the task ran succeeded.",
        TIER_ROUTINE,
        "Once for each command; often many.",
        "",
        sound_design.RISING,
        "No clip yet. It is the most frequent event of a turn, and every free "
        "clip already means something else; Steps says it in words.",
    ),
    AgentCue(
        COMMAND_FAILED,
        "Command failed",
        "A command the task ran failed; the task goes on.",
        TIER_WORTH_KNOWING,
        "Once for each failed command.",
        "warning",
        sound_design.FALLING,
        "One soft falling glide: a step failed, the task did not.",
    ),
    AgentCue(
        PLAN_READY,
        "Plan ready",
        "The task has written its plan.",
        TIER_WORTH_KNOWING,
        "Once, sometimes again when the plan changes.",
        "information",
        sound_design.RISING,
        "The message tone for a fact. One bell that does not move, so it does "
        "not rise: nothing is asked and nothing has finished.",
    ),
    AgentCue(
        CHANGES_READY,
        "Changes ready",
        "Proposed changes are waiting for your review.",
        TIER_NEEDS_YOU,
        "Once for each review.",
        "question",
        sound_design.REPEATED,
        "A review is a request for you, so it is the needs-you cue.",
    ),
    AgentCue(
        TASK_DONE,
        "Task done",
        "The turn ended and did what it could.",
        TIER_WORTH_KNOWING,
        "Once.",
        "task_complete",
        sound_design.RISING,
        "Two ticks and a bell above them: a job finishing, not an answer arriving.",
    ),
    AgentCue(
        STOPPED,
        "Stopped",
        "You stopped the task.",
        TIER_ROUTINE,
        "Once.",
        "",
        sound_design.FALLING,
        "No clip yet. Stop is your own press and its result is spoken; no "
        "falling clip in today's packs means taken back without also meaning failed.",
    ),
    AgentCue(
        ERROR,
        "Error",
        "The turn could not finish.",
        TIER_WORTH_KNOWING,
        "Once.",
        "ai_error",
        sound_design.FALLING,
        "The AI family's failure: three notes down over a buzz.",
    ),
    AgentCue(
        LIMIT_REACHED,
        "Limit reached",
        "A usage or rate limit paused the task; it waits for Resume or Stop.",
        TIER_WORTH_KNOWING,
        "Once.",
        "conversation_error",
        sound_design.FALLING,
        "Two soft bells falling: the task stopped where it stood. Not the AI "
        "error's buzz, because nothing failed, and not the question, because "
        "nothing is needed until the limit resets. It borrows the clip Talking "
        "to QUILL plays when it has to stop.",
    ),
)

#: Which cue wins when several arrive together: needs you, then failure, then
#: the end of the turn, then the rest.
PRIORITY: dict[str, int] = {
    NEEDS_YOU: 5,
    CHANGES_READY: 5,
    ERROR: 4,
    LIMIT_REACHED: 4,
    COMMAND_FAILED: 3,
    TASK_DONE: 3,
    PLAN_READY: 2,
    STOPPED: 1,
    TASK_STARTED: 1,
    COMMAND_PASSED: 0,
}

_BY_EVENT = {cue.event: cue for cue in AGENT_CUES}


def clip_for(event: str) -> str:
    """The sound-scheme event whose clip *event* plays, or ``""`` for none."""
    cue = _BY_EVENT.get(event)
    return cue.clip if cue is not None else ""


def roster() -> tuple[sound_design.Recipe, ...]:
    """The distinct clips an AI task can play, as recipes."""
    seen: list[sound_design.Recipe] = []
    for cue in AGENT_CUES:
        recipe = sound_design.recipe_for(cue.clip) if cue.clip else None
        if recipe is not None and recipe not in seen:
            seen.append(recipe)
    return tuple(seen)


def design_table() -> str:
    """The cue table as Markdown, one block an event: generated, so it cannot drift."""
    blocks: list[str] = []
    for cue in AGENT_CUES:
        recipe = sound_design.recipe_for(cue.clip) if cue.clip else None
        lines = [
            f"### {cue.name}",
            "",
            f"- Meaning: {cue.meaning}",
            f"- Tier: {cue.tier}. In one turn: {cue.per_turn}",
            f"- The convention asks for: {cue.asks}.",
        ]
        if recipe is None:
            lines.append("- Plays: nothing yet.")
        else:
            lines += [
                f"- Plays: the {cue.clip} clip ({recipe.family} family), which is {cue.shape}.",
                f"- Notes: {recipe.notes_text()}.",
                f"- Level: {recipe.level:g}. Length: {recipe.duration_ms:g} ms.",
            ]
            if recipe.avoids:
                lines.append(f"- Its shape avoids: {recipe.avoids}")
        lines.append(f"- Why: {cue.why}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"
