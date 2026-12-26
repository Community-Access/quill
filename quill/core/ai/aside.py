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
    "TASK_ASIDE_FRAMING",
    "Aside",
    "AsideHistory",
    "aside_prompt",
    "aside_registry",
    "read_only_tools",
    "start_task_aside",
    "task_aside_prompt",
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


# -- an aside in a task window ---------------------------------------------------- #

#: What a task aside is told: the same rule, said for a task.
TASK_ASIDE_FRAMING = (
    "This is a side question about the task so far. Answer only this question, briefly. "
    "It is not part of the task: do not carry on with the task, and do not change, "
    "write, run or send anything. You may only read."
)


class _RefuseEverything:
    """The approver an aside runs with: every question is answered Don't allow."""

    def ask(self, tool: Any, summary: str) -> Any:
        from quill.core.ai.approvals import ApprovalChoice

        return ApprovalChoice.DENY


def task_aside_prompt(question: str, transcript: str) -> str:
    """*question* as a task aside sends it: the framing, the task so far, the question."""
    so_far = transcript.strip() or "(Nothing has happened in the task yet.)"
    return (
        f"{TASK_ASIDE_FRAMING}\n\nThe task so far:\n{so_far}\n\n"
        f"The side question:\n{question.strip()}"
    )


def aside_registry(source: Any, broker: Any, activity: Any, identity: Any) -> Any:
    """A fresh tool registry holding only the read-only tools of *source*.

    *source* is the task's own registry (or ``None`` before any task ran, which
    gives an aside no tools at all). Nothing the engine offers of its own is
    turned on: ``vendor_tools`` stays empty, so the engine has QUILL's three
    reading tools and nothing else.
    """
    from quill.core.ai.family_tools import FamilyToolRegistry

    scope = str(getattr(getattr(source, "gate", None), "app_scope", "") or "")
    registry = FamilyToolRegistry(broker, activity, identity, app_scope=scope)
    tools = source.tools() if source is not None else []
    for tool in read_only_tools(tools):
        registry.register(tool)
    return registry


def start_task_aside(runner: Any, question: str, transcript: str) -> Any:
    """Start an aside on the engine *runner* uses; returns its tool session.

    A separate session, so nothing reaches the task's own history, transcript
    or saved record. The caller runs it on a worker (``session.run()``) and
    cancels it for Escape (``session.cancel()``); ``final_text`` is the answer.
    """
    from dataclasses import replace

    from quill.core.ai.harness import AIContext
    from quill.core.ai.tool_gateway import AgentIdentity

    agent = getattr(runner, "agent", None) or runner.spec.agent()  # an app task's spec
    source = getattr(runner, "registry", None)
    identity = getattr(source, "identity", None) or AgentIdentity(
        agent.id, agent.risk, harness=str(getattr(runner.harness, "id", "native"))
    )
    registry = aside_registry(source, runner.broker, runner.activity, identity)
    spec = replace(agent, system_prompt=TASK_ASIDE_FRAMING)
    ctx = AIContext(prompt=task_aside_prompt(question, transcript))
    return runner.harness.start_tool_session(
        spec, ctx, registry, _RefuseEverything(), lambda _event: None
    )
