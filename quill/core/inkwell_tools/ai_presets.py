"""AI on the selection in any program: the presets and saved prompts (IW-WRITE-2, IW-WRITE-3).

About twenty things people ask of a piece of text, each one sentence the AI
is given with the selection. The answer is only ever text for review: it is
copied, or it replaces the selection after the person has seen it -- whole, or
one change at a time (:mod:`.change_review`). It goes through the AI chosen in
Choose Your AI, behind its agreement and Safe Mode, like every AI request in
the family. A saved prompt (``InkwellToolSettings.saved_prompts``) is the same
thing with your own words.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["AI_PRESETS", "MAX_SELECTION_CHARS", "AiPreset", "clean_answer", "selection_prompt"]

#: The most of a selection that is sent.
MAX_SELECTION_CHARS = 4000


@dataclass(frozen=True, slots=True)
class AiPreset:
    preset_id: str
    name: str
    instruction: str
    #: Whether the answer is a rewrite of the text (reviewable change by
    #: change), rather than something new about it, such as a summary.
    rewrite: bool = True


AI_PRESETS: tuple[AiPreset, ...] = (
    AiPreset(
        "grammar",
        "Fix grammar and spelling",
        "Correct the grammar, spelling and punctuation. Change nothing else.",
    ),
    AiPreset("formal", "Rewrite formally", "Rewrite this in a formal, professional tone."),
    AiPreset("friendly", "Rewrite in a friendly tone", "Rewrite this in a warm, friendly tone."),
    AiPreset("simplify", "Simplify", "Rewrite this in plain, simple words that are easy to read."),
    AiPreset("shorter", "Make it shorter", "Make this shorter, keeping its meaning."),
    AiPreset(
        "longer",
        "Make it longer",
        "Expand this with a little more detail, keeping its meaning and tone.",
    ),
    AiPreset("clearer", "Make it clearer", "Rewrite this so it is clearer and better organised."),
    AiPreset("polite", "Make it more polite", "Rewrite this so it is more polite and tactful."),
    AiPreset(
        "confident",
        "Make it more confident",
        "Rewrite this so it sounds more confident and direct.",
    ),
    AiPreset("summarise", "Summarise", "Summarise this in two or three sentences.", rewrite=False),
    AiPreset(
        "bullets",
        "Turn into a list",
        "Turn this into a short list, one point per line, each starting with a hyphen.",
        rewrite=False,
    ),
    AiPreset(
        "key_points",
        "List the key points",
        "List the key points of this, one per line.",
        rewrite=False,
    ),
    AiPreset(
        "reply", "Draft a reply", "Draft a short, polite reply to this message.", rewrite=False
    ),
    AiPreset(
        "explain", "Explain it simply", "Explain what this means in simple words.", rewrite=False
    ),
    AiPreset("title", "Suggest a title", "Suggest one short title for this text.", rewrite=False),
    AiPreset("english", "Translate into English", "Translate this into English."),
    AiPreset("spanish", "Translate into Spanish", "Translate this into Spanish."),
    AiPreset("french", "Translate into French", "Translate this into French."),
    AiPreset("german", "Translate into German", "Translate this into German."),
    AiPreset(
        "continue",
        "Continue writing",
        "Continue this text with one more paragraph in the same style.",
        rewrite=False,
    ),
)

_FENCE = re.compile(r"^```[\w-]*\n(.*?)\n```$", re.DOTALL)


def selection_prompt(instruction: str, text: str) -> str:
    """The request for *instruction* on *text*: the answer, and nothing else."""
    body = text if len(text) <= MAX_SELECTION_CHARS else text[:MAX_SELECTION_CHARS]
    return (
        f"{instruction.strip()}\n\nWrite only the result, with nothing before or after it: "
        "no greeting, no explanation, no quotation marks around it.\n\n"
        f"Text:\n{body}"
    )


def clean_answer(answer: str) -> str:
    """The answer without a code fence or the quotation marks some models add."""
    text = answer.strip()
    fenced = _FENCE.match(text)
    if fenced:
        text = fenced.group(1).strip()
    if len(text) > 1 and text[0] in '"“' and text[-1] in '"”' and text.count(text[0]) <= 2:
        text = text[1:-1].strip()
    return text
