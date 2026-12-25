"""Ask Aside: a question about the conversation or task that is not recorded (#2534).

In a long conversation a person wants to ask "what did you just change in
cli.py?" or "what was the second option again?" without that question, and its
answer, becoming part of the record the AI reads on every later turn, the
transcript somebody exports, or the saved conversation. An aside is that
question:

* it is **sent with the conversation so far**, so the AI can answer about it;
* **neither the question nor the answer is added** to the conversation, the
  transcript or the saved session -- the next real message goes out exactly as
  if the aside had never been asked;
* it can **change nothing**. In a conversation there are no tools at all. In a
  task, only the tools that read (:data:`READ_ONLY_TOOLS`) are offered, chosen
  by name from a fixed list -- a tool that is not on the list is not read-only,
  whatever it says about itself;
* the answers are kept **for the session**, in the window that asked, so an
  earlier aside can be heard again without asking twice.

The idea of a side question that is not recorded comes from Kelly Ford's The
Chat Place (MIT, TheIdeaPlace), its ``/btw`` question; it is written here in
QUILL's own code, none of it copied.

wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "ASIDE_FRAMING",
    "READ_ONLY_TOOLS",
    "Aside",
    "AsideHistory",
    "aside_prompt",
    "read_only_tools",
]

#: What goes in front of the question, so the AI answers it and stops there.
ASIDE_FRAMING = (
    "This is a side question about the conversation so far. Answer only this question, "
    "briefly. It is not part of the conversation: do not carry on with the task, and do "
    "not treat it as an instruction to change, write, run or send anything."
)

#: The only tools an aside may use in a task: the ones that read the project.
READ_ONLY_TOOLS: frozenset[str] = frozenset({"project.read", "project.search", "project.list"})


def aside_prompt(question: str) -> str:
    """*question* as it is sent: the framing, then the question."""
    return f"{ASIDE_FRAMING}\n\nThe side question:\n{question.strip()}"


def read_only_tools(tools: Iterable[Any]) -> list[Any]:
    """The tools of *tools* an aside may use: those named in :data:`READ_ONLY_TOOLS`.

    By exact name. A tool with no name, another name, or a name that merely
    starts the same way ("project.read_and_delete") is left out.
    """
    return [tool for tool in tools if str(getattr(tool, "name", "")) in READ_ONLY_TOOLS]


@dataclass(frozen=True, slots=True)
class Aside:
    """One side question and its answer."""

    question: str
    answer: str

    def row(self) -> str:
        """A list row: the question, then the whole answer as words."""
        from quill.core.ai.spoken_answer import speakable_line

        return f"You asked: {' '.join(self.question.split())} Answer: {speakable_line(self.answer)}"


@dataclass(slots=True)
class AsideHistory:
    """The asides asked in one window, oldest first. Never saved anywhere."""

    asides: list[Aside] = field(default_factory=list)

    def add(self, question: str, answer: str) -> Aside:
        aside = Aside(question.strip(), answer.strip())
        self.asides.append(aside)
        return aside

    def rows(self) -> list[str]:
        """Newest first, the way the list shows them."""
        return [aside.row() for aside in reversed(self.asides)]

    def __len__(self) -> int:
        return len(self.asides)
