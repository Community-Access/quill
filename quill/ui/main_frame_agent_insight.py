"""QUILL's half of the agent insight commands: where the rows sit.

No commands of its own. The shared Agent Insight and Origin Navigation mixins
provide the same handlers QUILL Lite's command table names, so the two editors cannot see a
task two ways (rule 10). What lives here is only where QUILL's AI menu puts
the rows: after Which AI Am I Using and Choose Your AI, in the family's one
AI menu shape (``quill/core/ai/ai_menu_layout.py``), in Basic and Advanced
alike. Assigned keys show through ``_menu_label``; Return to Agent is menu-only
in both editors (a one-use return receipt, not a global task switch). None takes
an access letter, because the AI menu has spent its letters once the advanced rows
are showing and a duplicate
is worse than none (GATE-14).
"""

from __future__ import annotations

from typing import Any

__all__ = ["INSIGHT_ROWS", "AgentInsightRowsMixin"]

#: ``(command id, label, shared handler)``, in menu order.
INSIGHT_ROWS: tuple[tuple[str, str, str], ...] = (
    ("tools.ai_what_shapes", "What Shapes the AI...", "cmd_ai_what_shapes"),
    ("tools.ai_answer_waiting", "Answer Waiting Request", "cmd_ai_answer_waiting"),
    ("tools.ai_agent_activity", "Agent Activity...", "cmd_ai_agent_activity"),
    ("tools.ai_turn_status", "Turn Status", "cmd_ai_turn_status"),
    # Menu-only, like QUILL Lite: an explicit one-use return to the originating task.
    ("tools.ai_return_to_agent", "Return to Agent", "cmd_ai_return_to_agent"),
    ("tools.ai_find_open_tasks", "Find Messages in Open Agent Tasks...", "cmd_ai_find_open_tasks"),
    (
        "tools.ai_originating_agent_status",
        "Originating Agent Status",
        "cmd_ai_originating_agent_status",
    ),
)


class AgentInsightRowsMixin:
    """Mixed into QUILL's hosted-AI adapter; places rows, never a command."""

    def _insight_menu_ids(self) -> dict[str, Any]:
        ids = getattr(self, "_insight_row_ids", None)
        if ids is None:
            import wx

            ids = {command_id: wx.NewIdRef() for command_id, _label, _h in INSIGHT_ROWS}
            self._insight_row_ids = ids
        return ids

    def _append_insight_rows(self, ai_menu: Any) -> None:
        """The insight rows, after Which AI Am I Using and Choose Your AI."""
        import wx

        from quill.core.i18n import _

        ids = self._insight_menu_ids()
        wired: set[str] = self.__dict__.setdefault("_insight_rows_wired", set())
        for command_id, label, handler_name in INSIGHT_ROWS:
            ai_menu.Append(ids[command_id], self._menu_label(_(label), command_id))  # type: ignore[attr-defined]
            if command_id in wired:
                continue
            wired.add(command_id)
            handler = getattr(self, handler_name)
            self.frame.Bind(wx.EVT_MENU, lambda _e, run=handler: run(), id=ids[command_id])  # type: ignore[attr-defined]
            self.commands.try_register(  # type: ignore[attr-defined]
                command_id,
                label.rstrip("."),
                handler,
                self._binding_for(command_id),  # type: ignore[attr-defined]
            )
