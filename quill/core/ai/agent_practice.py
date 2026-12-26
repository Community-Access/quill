"""Safe fixed sample description for each agent look. No execution or storage."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from quill.core.ai.agent_looks import LookId

PracticeAction = Literal["submit", "result", "review", "accept_first", "reject_second"]
PRACTICE_DOCUMENT = """# Practice newsletter

### Community news

The community group meets on Friday.

#### Coming events

Bring a favorite book to share.
"""
PRACTICE_INSTRUCTION = "Make Community news and Coming events level 2 headings."


@dataclass(frozen=True)
class PracticeStep:
    action: PracticeAction
    tip: str


@dataclass(frozen=True)
class PracticeTutorial:
    look: LookId
    title: str
    introduction: str
    sample_document: str
    steps: tuple[PracticeStep, ...]


_REVIEW_TIPS: dict[LookId, str] = {
    "classic": "Read the result in the transcript and open its changes for review.",
    "answer_list": "Select the reply, review its full text and open the suggested changes.",
    "terminal": "Read the tagged result and use Review changes in this sample.",
    "workbench": "Move to Changes and review both suggested heading edits.",
    "outline": "Expand this turn and find its Changes children.",
    "document": "Move to the Changes heading and review the two suggestions.",
    "changes": "Read the list of files and then the two individual change hunks.",
    "braille_first": "Read the compact result and open the two changes in full.",
    "guided": "Read the plain result and use Review changes before deciding.",
}


def tutorial_for(look: LookId) -> PracticeTutorial:
    return PracticeTutorial(
        look,
        "Practice fixing headings",
        "Use only the practice document. No real document should change.",
        PRACTICE_DOCUMENT,
        (
            PracticeStep("submit", f"Try asking: {PRACTICE_INSTRUCTION}"),
            PracticeStep(
                "result", "Wait for the result in this look. Read or review it when ready."
            ),
            PracticeStep("review", _REVIEW_TIPS[look]),
            PracticeStep("accept_first", "Accept the Community news heading suggestion."),
            PracticeStep("reject_second", "Reject the Coming events heading suggestion."),
        ),
    )
