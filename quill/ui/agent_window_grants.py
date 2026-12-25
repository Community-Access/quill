"""The task window's broader approvals: Ask First, and Allowed for This Task (#2578, #2540).

"Allow for this task" is a grant a person cannot glance at. This mixin gives
:class:`quill.ui.agent_window.AgentWindow` the two buttons that keep it in
hand: **Ask First** drops every broader approval at once, and **Allowed for
This Task...** (Alt+K) opens the list of what was granted, with when, where
one grant or all of them can be taken back.

The host supplies ``_hooks`` (with ``announce``), ``_runner`` (whose
``registry.gate`` is the task's :class:`~quill.core.ai.approvals.ApprovalGate`,
and in a project task whose ``allow_list`` holds the project's rules),
``_granted``, ``_write`` and ``_set_status``.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.ai import agent_task_words as words
from quill.core.ai import task_grants

__all__ = ["AgentGrantsMixin"]


class AgentGrantsMixin:
    """Ask First and the grants viewer for an agent task window."""

    _hooks: Any
    _runner: Any
    _granted: bool
    _running: bool

    def _build_grant_buttons(self, panel: Any) -> tuple[Any, Any]:
        """The two buttons, for the window's button row."""
        self.ask_first_button = wx.Button(panel, label="Ask &First")
        self.ask_first_button.SetHelpText(
            "Turns off every broader approval at once: steps allowed for this task, "
            "and in a project, running commands without asking. Every step that "
            "changes something asks first again."
        )
        self.ask_first_button.Bind(wx.EVT_BUTTON, lambda _e: self.ask_first())  # type: ignore[attr-defined]
        self.grants_button = wx.Button(panel, label="Allowed for This Tas&k...")
        self.grants_button.SetHelpText(
            "Lists what you allowed with Allow for this task, each with when you "
            "allowed it. Remove takes one back and Remove All takes them all; a "
            "removal counts from the next step."
        )
        self.grants_button.Bind(wx.EVT_BUTTON, lambda _e: self.show_grants())
        return self.ask_first_button, self.grants_button

    def _task_gate(self) -> Any:
        return getattr(getattr(self._runner, "registry", None), "gate", None)

    def _project_rule_rows(self) -> list[str] | None:
        """The project's rules as sentences, or None where there is no project."""
        allow = getattr(self._runner, "allow_list", None)
        if allow is None:
            return None
        try:
            return task_grants.rule_rows(allow.rules(), allow.policy_rules())
        except Exception:  # noqa: BLE001 - unreadable rules are shown as none, never raised
            return []

    def show_grants(self) -> None:
        """Allowed for This Task: read what was granted, and take any of it back."""
        from quill.ui.agent_grants_dialog import show_task_grants

        show_task_grants(
            self,
            self._task_gate(),
            self._hooks.announce,
            rule_rows=self._project_rule_rows(),
            on_removed=self._grant_removed,
        )
        self._grants_changed()

    def _grant_removed(self, grant: Any) -> None:
        self._write(task_grants.removed_note(grant.summary))  # type: ignore[attr-defined]

    def _grants_changed(self) -> None:
        """Keep the status line's "Some steps allowed for this task" true."""
        gate = self._task_gate()
        granted = bool(gate is not None and gate.grants())
        if granted == self._granted or not self:
            return
        self._granted = granted
        self._set_status(words.WORKING if self._running else "")  # type: ignore[attr-defined]
