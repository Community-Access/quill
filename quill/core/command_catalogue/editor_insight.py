"""QUILL's agent-insight rows: NEVER, named so the palette finds them.

The windows that show what an AI task is doing (What Shapes the AI and the
ones beside it) are opened by a person's own key or menu choice, never by a
sentence: a sentence that opened one would take focus somewhere the person
did not ask to go. They have rows so the palette's aliases and a refusal's
"It's in AI, What Shapes the AI" can find them.
"""

from __future__ import annotations

from quill.core.command_catalogue.spec import CommandSpec, Risk

__all__ = ["INSIGHT_ROWS"]

#: (command id, title, aliases, where)
_TABLE: tuple[tuple[str, str, tuple[str, ...], str], ...] = (
    (
        "tools.ai_what_shapes",
        "What Shapes the AI",
        ("what shapes the ai", "ai instructions", "what the ai loaded"),
        "AI, What Shapes the AI",
    ),
    (
        "tools.ai_answer_waiting",
        "Answer Waiting Request",
        ("answer waiting request", "what is waiting for me", "pending approval"),
        "AI, Answer Waiting Request",
    ),
    (
        "tools.ai_agent_activity",
        "Agent Activity",
        ("agent activity", "what is the ai doing", "task outline"),
        "AI, Agent Activity",
    ),
    (
        "tools.ai_turn_status",
        "Turn Status",
        ("turn status", "is the ai still working", "task status"),
        "AI, Turn Status",
    ),
    (
        "tools.ai_return_to_agent",
        "Return to Agent",
        (),
        "AI, Return to Agent",
    ),
    (
        "tools.ai_find_open_tasks",
        "Find Messages in Open Agent Tasks",
        (),
        "AI, Find Messages in Open Agent Tasks",
    ),
    (
        "tools.ai_originating_agent_status",
        "Originating Agent Status",
        (),
        "AI, Originating Agent Status",
    ),
)

INSIGHT_ROWS: tuple[CommandSpec, ...] = tuple(
    CommandSpec(command, title, aliases=aliases, risk=Risk.NEVER, group="AI", where=where)
    for command, title, aliases, where in _TABLE
)
