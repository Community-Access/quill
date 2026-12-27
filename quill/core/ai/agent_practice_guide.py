"""Capability-filtered native look tour; no settings or agent execution."""

from collections.abc import Collection
from dataclasses import dataclass

from quill.core.ai.agent_looks import LOOKS, LookId


@dataclass(frozen=True, slots=True)
class LookGuide:
    look: LookId
    label: str
    read: str
    live: str


# Only keys actually implemented by the native reader are included here.
_GUIDES: dict[LookId, tuple[str, str]] = {
    "classic": (
        "Arrow through the transcript and read the original reply.",
        "F1 explains the current control. Use the task's existing review controls.",
    ),
    "answer_list": (
        "Arrow through Messages. Tab to review the original text; Enter opens a formatted review.",
        "The Sessions list opens an existing session. D reviews recorded changes.",
    ),
    "terminal": (
        "Arrow through tagged event lines. Escape returns to the instruction field.",
        "Shift+Up returns from the prompt to output. Alt+F2 opens the full record. "
        "Prompt Up/Down recalls instructions; local slash commands depend on the host.",
    ),
    "workbench": (
        "Tab between Sessions, Messages, review, Changes and Problems. Enter reads a selected row.",
        "Problems shows real checks when configured; the sample does not run checks.",
    ),
    "outline": (
        "Left and Right collapse and expand the conversation tree. "
        "Enter reviews the selected record.",
        "Q finds the next waiting question; "
        "actual approval is through the task's existing controls.",
    ),
    "document": (
        "H moves to the next heading; Shift+H moves to the previous heading. "
        "Arrow through the text.",
        "Alt+F2 opens Accessible View; Escape or Tab returns to the prompt.",
    ),
    "changes": (
        "Select a file, then Enter to move to its hunks. Enter reads a hunk without applying it.",
        "Use the task's existing review controls to accept or reject real changes.",
    ),
    "braille_first": (
        "Read the compact status or conversation rows; Enter opens the full original message.",
        "Alt+F2 reads the original record or full status. No approval is implied by a compact row.",
    ),
    "guided": (
        "Read the plain result and use the explicit sample review controls to "
        "decide one change at a time.",
        "Only available on a host with supervised execution and Outcomes narration.",
    ),
}


def practice_guides(supported: Collection[str]) -> tuple[LookGuide, ...]:
    """No implicit Guided or other unavailable look, even for stale preferences."""
    return tuple(
        LookGuide(row.id, row.label, *_GUIDES[row.id]) for row in LOOKS if row.id in supported
    )


def guide_for(look: LookId, supported: Collection[str]) -> LookGuide:
    for guide in practice_guides(supported):
        if guide.look == look:
            return guide
    raise ValueError("This practice look is not available in the current host.")
