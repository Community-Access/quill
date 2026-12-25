"""Permission Rules: one project's rules as one readable document (#2616).

The whole of what an agent may do in a project, in a text field a screen
reader reads line by line: ``run  pytest  allow``. Each line is an action
(``run``, ``tool``), a resource and an effect (``allow``, ``ask``, ``deny``);
the last line that matches wins, so an exception is written below the rule
it is an exception to. Reached from Commands Allowed in This Project, Edit as
Text, in QUILL and in QUILL Lite alike.

Nothing is saved until every line reads as a rule. A line that does not is
named by its number in one message, and the caret is put on the first of
them, so the fix is one arrow key away rather than a hunt.

The organization's rules, when there are any, are shown beside the person's
and cannot be edited here: they only ever tighten.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.ai import project_task_words as project_words
from quill.core.ai.command_runner import AllowList
from quill.core.ai.permission_rules import (
    ACTION_RUN,
    Effect,
    RulesError,
    parse,
    parse_strict,
    rule_sentence,
)
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

__all__ = ["RULES_TITLE", "PermissionRulesDialog", "edit_permission_rules", "problems_message"]

RULES_TITLE = "Permission Rules for This Project"
_PAD = 8
_MOST_PROBLEMS = 10  # a pasted file of bad lines must not make a box taller than the screen

ABOUT = (
    "One rule to a line: an action, what it applies to, and an effect. "
    "run pytest allow lets pytest, and any command that starts with pytest and "
    "a space, run without asking. The effect is allow, ask or deny. The action "
    "is run for a command or tool for one of QUILL's tools, which can be ask or "
    "deny. A star stands for anything. The last line that matches wins, so "
    "write an exception below its rule. Anything no line mentions is asked "
    "about. A line that starts with # is a note to yourself."
)


def problems_message(error: RulesError) -> str:
    """Every bad line, by number, and what happens next."""
    count = len(error.problems)
    lead = "One line is not a rule." if count == 1 else f"{count} lines are not rules."
    shown = error.problems[:_MOST_PROBLEMS]
    lines = "\n".join(problem.sentence for problem in shown)
    more = count - len(shown)
    if more:
        lines += f"\nAnd {more} more {'line' if more == 1 else 'lines'}."
    first = error.problems[0].line
    return f"{lead} Nothing was saved.\n\n{lines}\n\nThe cursor is now on line {first}."


class PermissionRulesDialog(wx.Dialog):
    """The rule document for one project: edit, Save, or Cancel."""

    def __init__(self, parent: Any, allow: AllowList, project: str) -> None:
        super().__init__(
            parent,
            title="Permission Rules for This Project",  # RULES_TITLE
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._allow = allow
        self.saved = False
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        about = wx.TextCtrl(
            self,
            value=f"What an agent may do in {project}. {ABOUT}",
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        set_spoken_name(about, "About these rules")  # no label before it
        about.SetHelpText("How a rule is written, and which rule wins when two match.")
        about.SetMinSize(dip_size(self, -1, 90))
        sizer.Add(about, 0, wx.EXPAND | wx.ALL, _PAD)
        sizer.Add(
            wx.StaticText(self, label="Permission &rules"), 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD
        )
        # No TE_PROCESS_TAB: Tab must move focus. TE_DONTWRAP keeps a line a line.
        self.rules = wx.TextCtrl(self, value=allow.text(), style=wx.TE_MULTILINE | wx.TE_DONTWRAP)
        set_accessible_name(self.rules, "Permission rules")
        self.rules.SetHelpText(
            "This project's rules, one to a line: action, resource, effect. The last "
            "line that matches wins. Ctrl+S saves: Save checks every line and names "
            "any that is not a rule by its line number."
        )
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        sizer.Add(self.rules, 1, wx.EXPAND | wx.ALL, _PAD)
        policy = allow.policy_rules()
        if policy:
            sizer.Add(
                wx.StaticText(self, label="Your &organization's rules"),
                0,
                wx.LEFT | wx.RIGHT | wx.TOP,
                _PAD,
            )
            self.policy = wx.TextCtrl(
                self,
                value="\n".join(rule_sentence(rule) for rule in policy),
                style=wx.TE_MULTILINE | wx.TE_READONLY,
            )
            set_accessible_name(self.policy, "Your organization's rules")
            self.policy.SetHelpText(
                "Rules your organization set. They apply as well as yours and can "
                "only make a rule stricter. They cannot be changed here."
            )
            self.policy.SetMinSize(dip_size(self, -1, 70))
            sizer.Add(self.policy, 0, wx.EXPAND | wx.ALL, _PAD)
        end = wx.BoxSizer(wx.HORIZONTAL)
        end.AddStretchSpacer(1)
        save = wx.Button(self, wx.ID_OK, "&Save")
        save.SetHelpText(
            "Checks every line and saves the rules. If a line is not a rule, nothing "
            "is saved and QUILL tells you which lines."
        )
        save.Bind(wx.EVT_BUTTON, lambda _e: self.save())
        cancel = wx.Button(self, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes this window and keeps the rules as they were.")
        bind_close_button(self, cancel, modeless=False)
        cancel.Bind(wx.EVT_BUTTON, self._on_cancel)  # Escape and Alt+F4 arrive here too
        end.Add(save, 0, wx.RIGHT, _PAD)
        end.Add(cancel, 0)
        sizer.Add(end, 0, wx.EXPAND | wx.ALL, _PAD)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetInitialSize(dip_size(self, 620, 520))
        self.Centre()
        self.rules.SetFocus()
        self.rules.SetInsertionPoint(0)

    def _on_char_hook(self, event: Any) -> None:
        if event.GetKeyCode() == ord("S") and event.GetModifiers() == wx.MOD_CONTROL:
            self.save()  # anywhere in the window; AltGr+S (Ctrl+Alt) is left alone
            return
        event.Skip()

    def _on_cancel(self, event: Any) -> None:
        """Cancel, Escape or Alt+F4: one key must not throw away typed rules unasked."""
        if self.rules.IsModified():
            answer = show_message_box(
                "Close without saving your changes to the rules?",
                "Discard Changes?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            if answer != wx.YES:
                self.rules.SetFocus()
                return
        event.Skip()  # bind_close_button ends the dialog

    def _turns_on_bypass(self, text: str) -> bool:
        """True when *text* would start running every command without asking."""
        if self._allow.bypass:
            return False  # already on, and already confirmed
        rules, _problems = parse(text)
        return any(
            r.action == ACTION_RUN and r.resource == "*" and r.effect is Effect.ALLOW for r in rules
        )

    def save(self) -> bool:
        """Save when every line is a rule; otherwise say which lines, and go to the first."""
        text = self.rules.GetValue()
        try:
            parse_strict(text)
            if self._turns_on_bypass(text):
                # The check box asks before this is turned on; so does the text.
                answer = show_message_box(
                    project_words.BYPASS_CONFIRM,
                    "Run Commands Without Asking?",
                    wx.YES_NO | wx.NO_DEFAULT,
                    self,
                )
                if answer != wx.YES:
                    self.rules.SetFocus()
                    return False
            self._allow.set_text(text)
        except RulesError as error:
            show_message_box(
                problems_message(error), "Rules Not Saved", wx.OK | wx.ICON_WARNING, self
            )
            self.go_to_line(error.problems[0].line)
            return False
        self.saved = True
        if self.IsModal():
            self.EndModal(wx.ID_OK)
        return True

    def go_to_line(self, line: int) -> None:
        """Put the caret at the start of *line* (1-based) and the focus in the rules."""
        position = self.rules.XYToPosition(0, max(0, line - 1))
        if position >= 0:
            self.rules.SetInsertionPoint(position)
            self.rules.ShowPosition(position)
        self.rules.SetFocus()


def edit_permission_rules(parent: Any, allow: AllowList, project: str) -> bool:
    """Open the rule document; True when it was saved."""
    dialog = PermissionRulesDialog(parent, allow, project)
    try:
        show_modal_dialog(dialog, RULES_TITLE)
        return dialog.saved
    finally:
        dialog.Destroy()
