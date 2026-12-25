"""Tools > AI, the rows for seeing what an AI task is doing (QUILL Lite).

Spliced into :data:`quill.core.lite.commands_ai.AI_ROWS` beside Choose Your
AI. Every handler is the shared
:class:`quill.ui.agent_insight_commands.AgentInsightCommandsMixin`'s, so QUILL
has each one under the id in :data:`INSIGHT_EQUIVALENTS`, on the same chord
(rule 2; ``quill/core/keymap_agent_insight.py`` says how the chords were
measured).

Their own module because ``parity.py`` sits at the line cap (GATE-11).
"""

from __future__ import annotations

_AI = "&Tools|&AI"

#: The rows, spliced into the AI menu's table.
INSIGHT_ROWS: tuple[tuple[str, str, str, str, str], ...] = (
    # What Shapes the AI (#2538): the read-only inventory.
    (_AI, "What &Shapes the AI...", "Alt+Shift+4", "cmd_ai_what_shapes", ""),
    # Agent Activity and Answer Waiting Request (#2576).
    (_AI, "Answer &Waiting Request", "Alt+Shift+3", "cmd_ai_answer_waiting", ""),
    (_AI, "Agent Acti&vity...", "Alt+Shift+7", "cmd_ai_agent_activity", ""),
    # Turn Status (#2607).
    (_AI, "Tur&n Status", "Alt+Shift+8", "cmd_ai_turn_status", ""),
)

#: QUILL Lite handler -> QUILL command id, for parity.py's COMMAND_EQUIVALENTS.
INSIGHT_EQUIVALENTS: dict[str, str] = {
    "cmd_ai_what_shapes": "tools.ai_what_shapes",
    "cmd_ai_answer_waiting": "tools.ai_answer_waiting",
    "cmd_ai_agent_activity": "tools.ai_agent_activity",
    "cmd_ai_turn_status": "tools.ai_turn_status",
}
