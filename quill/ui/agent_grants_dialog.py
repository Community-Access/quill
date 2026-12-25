"""Allowed for This Task: what "Allow for this task" granted, and taking it back (#2540).

One list, one sentence to a grant with the time it was given; Remove (or
Delete in the list) takes one back, Remove All takes them all. The window says
up front that removal counts from the next step, because a step already
running is not stopped and a person who cannot see it finish must not be left
to assume otherwise.

In a project task the project's permission rules that apply are listed below,
read-only: Commands Allowed in This Project is where those are changed.

Shared by Do a Document Task, Do a Project Task and every app task, in QUILL
and QUILL Lite alike. What is spoken after a removal goes through the
window's announcer, so it is brailled as well (GATE-BRAILLE); the list's own
rows are left to the screen reader (GATE-13).
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from typing import Any

import wx

from quill.core.ai import task_grants as words
from quill.core.ai.approvals import ApprovalGate, TaskGrant
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["AgentGrantsDialog", "show_task_grants"]

_PAD = 8


class AgentGrantsDialog(wx.Dialog):
    """The task's grants, with Remove and Remove All."""

    def __init__(
        self,
        parent: Any,
        gate: ApprovalGate | None,
        announce: Callable[[str], None],
        *,
        rule_rows: Sequence[str] | None = None,
        on_removed: Callable[[TaskGrant], None] | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(
            parent,
            title="Allowed for This Task",  # words.TITLE
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._gate = gate
        self._announce = announce
        self._on_removed = on_removed
        self._clock = clock
        self._grants: list[TaskGrant] = []
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        self.about = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_NO_VSCROLL)
        set_spoken_name(self.about, "About this list")  # no label before it
        self.about.SetHelpText(
            "How many kinds of step are allowed for this task, and what removing one does."
        )
        self.about.SetMinSize(dip_size(self, -1, 56))
        sizer.Add(self.about, 0, wx.EXPAND | wx.ALL, _PAD)
        sizer.Add(
            wx.StaticText(self, label="&Allowed for this task"),
            0,
            wx.LEFT | wx.RIGHT | wx.TOP,
            _PAD,
        )
        self.grants = wx.ListBox(self)
        set_accessible_name(self.grants, "Allowed for this task")
        self.grants.SetHelpText(
            "What you allowed with Allow for this task: one row to a kind of step, "
            "with when you allowed it. Delete removes the one selected, and it asks "
            "again from the next step."
        )
        self.grants.Bind(wx.EVT_KEY_DOWN, self._on_list_key)
        sizer.Add(self.grants, 1, wx.EXPAND | wx.ALL, _PAD)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.remove_button = wx.Button(self, label="&Remove")
        self.remove_button.SetHelpText(
            "Takes back the selected row. Steps like it ask again from the next "
            "step; a step that is already running is not stopped."
        )
        self.remove_button.Bind(wx.EVT_BUTTON, lambda _e: self.remove())
        self.remove_all_button = wx.Button(self, label="Remove A&ll")
        self.remove_all_button.SetHelpText(
            "Takes back everything allowed for this task. Every step that changes "
            "something asks first again, from the next step."
        )
        self.remove_all_button.Bind(wx.EVT_BUTTON, lambda _e: self.remove_all())
        buttons.Add(self.remove_button, 0, wx.RIGHT, _PAD)
        buttons.Add(self.remove_all_button, 0)
        sizer.Add(buttons, 0, wx.LEFT | wx.RIGHT, _PAD)
        if rule_rows is not None:
            sizer.Add(
                wx.StaticText(self, label="&Project rules that apply"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                _PAD,
            )
            self.rules = wx.ListBox(self, choices=list(rule_rows) or [words.NO_PROJECT_RULES])
            set_accessible_name(self.rules, "Project rules that apply")
            self.rules.SetHelpText(
                "This project's permission rules, one sentence to a rule, for "
                "reading only. They last beyond this task. Change them in Commands "
                "Allowed in This Project."
            )
            sizer.Add(self.rules, 1, wx.EXPAND | wx.ALL, _PAD)
        end = wx.BoxSizer(wx.HORIZONTAL)
        end.AddStretchSpacer(1)
        self.close_button = wx.Button(self, wx.ID_CANCEL, "Close")
        self.close_button.SetHelpText("Closes this window. Every removal has already counted.")
        bind_close_button(self, self.close_button, modeless=False)
        end.Add(self.close_button, 0)
        sizer.Add(end, 0, wx.EXPAND | wx.ALL, _PAD)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        self.SetInitialSize(dip_size(self, 600, 440 if rule_rows is None else 560))
        self.Centre()
        self._reload()
        (self.grants if self._grants else self.about).SetFocus()

    # -- the list ------------------------------------------------------------------ #

    def _reload(self, select: int = 0) -> None:
        self._grants = self._gate.grants() if self._gate is not None else []
        self.grants.Set(words.grant_rows(self._grants, self._clock()))
        if self._grants:
            self.grants.SetSelection(min(max(0, select), len(self._grants) - 1))
        self.about.SetValue(words.about(len(self._grants)))
        self.remove_button.Enable(bool(self._grants))
        self.remove_all_button.Enable(bool(self._grants))

    def _on_list_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_DELETE:
            self.remove()
            return
        event.Skip()

    def _settle(self, select: int, said: str) -> None:
        """After a removal: the list as it now is, focus somewhere real, one sentence."""
        self._reload(select)
        if not self._grants:
            self.close_button.SetFocus()  # the list is empty and Remove is disabled
        self._announce(said)

    def remove(self) -> None:
        """Remove: take back the selected grant; it asks again from the next step."""
        index = self.grants.GetSelection()
        if self._gate is None or index == wx.NOT_FOUND or index >= len(self._grants):
            self._announce(words.NOTHING_TO_REMOVE)
            return
        grant = self._grants[index]
        if self._gate.revoke(grant.tool_name) and self._on_removed is not None:
            self._on_removed(grant)
        left = len(self._gate.grants())
        self._settle(index, words.removed(left))

    def remove_all(self) -> None:
        """Remove All: take back every grant of this task."""
        grants = self._gate.grants() if self._gate is not None else []
        if self._gate is None or not grants:
            self._announce(words.NOTHING_TO_REMOVE)
            return
        for grant in grants:
            if self._gate.revoke(grant.tool_name) and self._on_removed is not None:
                self._on_removed(grant)
        self._settle(0, words.removed_all(len(grants)))


def show_task_grants(
    parent: Any,
    gate: ApprovalGate | None,
    announce: Callable[[str], None],
    *,
    rule_rows: Sequence[str] | None = None,
    on_removed: Callable[[TaskGrant], None] | None = None,
) -> None:
    dialog = AgentGrantsDialog(parent, gate, announce, rule_rows=rule_rows, on_removed=on_removed)
    try:
        show_modal_dialog(dialog, words.TITLE)
    finally:
        dialog.Destroy()
