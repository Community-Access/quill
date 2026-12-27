"""Tools > AI, the rows for seeing what an AI task is doing (QUILL Lite).

Spliced into :data:`quill.core.lite.commands_ai.AI_ROWS` beside Choose Your
AI. Every handler is the shared
:class:`quill.ui.agent_insight_commands.AgentInsightCommandsMixin`'s, so QUILL
has each one under the id in :data:`INSIGHT_EQUIVALENTS`. No key here: no
plain chord is free in both editors, so QUILL has them on its leader and
these are reached from the menu (``quill/core/keymap_agent_insight.py``
says what was measured; rules 6, 8 and 9).

Their own module because ``parity.py`` sits at the line cap (GATE-11).
"""

from __future__ import annotations

_AI = "&Tools|&AI"

#: The rows, spliced into the AI menu's table.
INSIGHT_ROWS: tuple[tuple[str, str, str, str, str], ...] = (
    # What Shapes the AI (#2538): the read-only inventory.
    (_AI, "What &Shapes the AI...", "", "cmd_ai_what_shapes", ""),
    # Agent Activity and Answer Waiting Request (#2576).
    (_AI, "Answer &Waiting Request", "", "cmd_ai_answer_waiting", ""),
    (_AI, "Agent Acti&vity...", "", "cmd_ai_agent_activity", ""),
    # Turn Status (#2607).
    (_AI, "Tur&n Status", "", "cmd_ai_turn_status", ""),
    # Exact one-use Workbench return receipt, menu-only as in QUILL (rules 2, 8 and 9).
    (_AI, "Return to A&gent", "", "cmd_ai_return_to_agent", ""),
    (_AI, "Find &Messages in Open Agent Tasks...", "", "cmd_ai_find_open_tasks", ""),
    (_AI, "&Originating Agent Status", "", "cmd_ai_originating_agent_status", ""),
)

#: QUILL Lite handler -> QUILL command id, for parity.py's COMMAND_EQUIVALENTS.
INSIGHT_EQUIVALENTS: dict[str, str] = {
    "cmd_ai_what_shapes": "tools.ai_what_shapes",
    "cmd_ai_answer_waiting": "tools.ai_answer_waiting",
    "cmd_ai_agent_activity": "tools.ai_agent_activity",
    "cmd_ai_turn_status": "tools.ai_turn_status",
    "cmd_ai_return_to_agent": "tools.ai_return_to_agent",
    "cmd_ai_find_open_tasks": "tools.ai_find_open_tasks",
    "cmd_ai_originating_agent_status": "tools.ai_originating_agent_status",
}
