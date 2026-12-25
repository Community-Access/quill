"""What a task window shows about itself, for every AI task window in the family.

Mixed into :class:`~quill.ui.agent_window.AgentWindow`, and so into every
document, app and project task window. One row of controls, above Send:

* **Loaded** (Alt+D, #2538) opens What Shapes the AI on what this task's
  latest turn was actually sent.
* **Activity** (Alt+V, #2576) opens Agent Activity on this task.
* **Turn Status** (Alt+Shift+8) and **Spoken progress** (Alt+G), #2607.

The row is built by :meth:`_add_insight_row`; the app's half of each control
is ``hooks.insight`` (:class:`~quill.ui.agent_insight_commands.TaskInsight`).
A window built without one -- a test, an app that predates it -- keeps the
controls and says plainly what is missing rather than doing nothing.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.agent_window_activity import AgentWindowActivityMixin
from quill.ui.agent_window_narration import AgentWindowNarrationMixin
from quill.ui.agent_window_usage import AgentWindowUsageMixin

__all__ = ["AgentWindowInsightMixin"]

_PAD = 8

NO_INSIGHT = "This window cannot show that here."


class AgentWindowInsightMixin(
    AgentWindowNarrationMixin, AgentWindowUsageMixin, AgentWindowActivityMixin
):
    """The Loaded button, and what this window knows about its own task."""

    _hooks: Any
    _runner: Any
    _running: bool

    def _add_insight_row(self, panel: Any, sizer: Any) -> None:
        """One row of controls above Send, and before it in tab order."""
        import wx

        row = wx.BoxSizer(wx.HORIZONTAL)
        self.loaded_button = wx.Button(panel, label="Loa&ded...")
        self.loaded_button.SetHelpText(
            "Opens What Shapes the AI on what this task's latest turn was actually "
            "sent: its instruction files, what it was told about earlier turns, and "
            "how full its context is when the engine reports that."
        )
        self.loaded_button.Bind(wx.EVT_BUTTON, lambda _e: self.show_loaded())
        row.Add(self.loaded_button, 0, wx.RIGHT, _PAD)
        self._add_activity_button(panel, row)  # quill/ui/agent_window_activity.py
        self._add_narration_controls(panel, row)  # quill/ui/agent_window_narration.py
        self._insight_row = row
        sizer.Insert(sizer.GetItemCount() - 1, row, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        self._insight_tab_order()
        self._bind_insight_keys()

    def _insight_controls(self) -> list[Any]:
        return [
            self.loaded_button,
            self.activity_button,
            self.status_button,
            self._narration_label,  # with its choice, or Alt+G lands elsewhere
            self.narration_choice,
        ]

    def _insight_tab_order(self) -> None:
        """The row reads before Send, as it sits above it."""
        send = getattr(self, "send_button", None)
        if send is None:
            return
        for control in self._insight_controls():
            control.MoveBeforeInTabOrder(send)

    # -- what this window knows about its task ------------------------------------ #

    def _task_kind(self) -> str:
        """``document``, ``app`` or ``project``: what the task works on."""
        from quill.core.ai import agent_task_words as words

        return "document" if self.GetTitle() == words.TITLE else "app"  # type: ignore[attr-defined]

    def task_load(self) -> Any:
        """What this task's latest turn was sent (:class:`TaskLoad`), from the runner."""
        from quill.core.ai.shaping_inventory import task_load_from_runner

        runner = self._runner
        data_dir = getattr(runner, "data_dir", None)
        return task_load_from_runner(
            runner,
            kind=self._task_kind(),
            title=self.GetTitle(),  # type: ignore[attr-defined]
            connection=str(self._hooks.connection or ""),
            running=bool(self._running),
            data_dir=Path(data_dir) if data_dir else None,
        )

    def show_loaded(self) -> None:
        """Open What Shapes the AI on this task's latest turn."""
        insight = getattr(self._hooks, "insight", None)
        if insight is None:
            self._hooks.announce(NO_INSIGHT)
            return
        insight.show_loaded(self)
