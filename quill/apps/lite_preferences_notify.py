"""Preferences: the notification switches (complete.md section 7, R-NOTIFY; #2559).

QUILL's settings ``notify_transcription_finished`` and ``toasts_enabled``
(Settings, Transcription), under QUILL's names and defaults: a Windows
notification when a transcription or a speech model download finishes while
QUILL Lite is not in front, and the switch for every such notification. The
decision itself is the family's (:mod:`quill.core.transcription_notify`).

Built right after the two feedback choosers ("When a command does something,
give me" and "When a search misses"), so Tab goes from how results sound to
how they reach you when you are elsewhere.

Its own module because ``lite_preferences.py`` sits near the line cap (GATE-11).
Neither box has an access key. The only letters Preferences leaves free are J
and Z, and neither is in either label: O, the obvious one, is "Open QUILL Lite
instead of Notepad" (``TextEditorPrefs``, ``notepad_key="o"``), and a duplicate
would make Windows cycle between two controls instead of pressing either
(GATE-14). Tab reaches both.

**Notify me about AI tasks** (#2559) follows them: QUILL's ``notify_ai_task``
(Settings, AI and Assistant), under QUILL's name and default, off. No access
key either, for the same reason.

**Spoken progress of AI tasks** (#2607) follows that: QUILL's
``agent_narration``, under the family's label table.

**Key that sends an AI prompt** (#2549) follows that: QUILL's
``ai_prompt_send_key``, under the family's label table
(:mod:`quill.core.ai.prompt_send`). The check box beside every AI prompt box
switches the same field.
"""

from __future__ import annotations

from typing import Any

import wx

__all__ = ["NotifyPrefs"]

NOTIFY_LABEL = "Notify when a transcription or model download finishes"
NOTIFY_HELP = (
    "Show a Windows notification when a transcript or speech model is ready and "
    "QUILL Lite is in the background. Choose it to open the result. If off, "
    "QUILL Lite speaks instead. Quiet Hours can hold a success. Failures always get through."
)
TOASTS_LABEL = "Show Windows notifications for transcriptions and downloads"
AI_LABEL = "Notify me about AI tasks"
AI_HELP = (
    "Whether a Windows notification tells you when an AI task needs your answer, "
    "stops or finishes while QUILL Lite is in the background. Off is the default. "
    "Only when a task needs me tells you about questions and stopped tasks; Every "
    "finished turn adds each finished answer. Choosing the notification brings the "
    "task back, and each one is also kept in Help, Notifications."
)
TOASTS_HELP = (
    "Turn off all Windows notifications for this work, including failures. "
    "QUILL Lite speaks instead and keeps a record in Help, Notifications."
)


class NotifyPrefs:
    """The two check boxes, built into QUILL Lite's Preferences; :meth:`apply` on OK."""

    def __init__(self, dialog: Any, sizer: Any, settings: Any, *, pad: int = 8) -> None:
        self._settings = settings
        self.notify = wx.CheckBox(dialog, label=NOTIFY_LABEL)
        self.notify.SetHelpText(NOTIFY_HELP)
        self.notify.SetValue(bool(getattr(settings, "notify_transcription_finished", True)))
        sizer.Add(self.notify, 0, wx.LEFT | wx.RIGHT, pad)
        self.toasts = wx.CheckBox(dialog, label=TOASTS_LABEL)
        self.toasts.SetHelpText(TOASTS_HELP)
        self.toasts.SetValue(bool(getattr(settings, "toasts_enabled", True)))
        sizer.Add(self.toasts, 0, wx.LEFT | wx.RIGHT, pad)
        from quill.core.ai import task_notify
        from quill.ui.accessible_names import set_accessible_name

        label = wx.StaticText(dialog, label=AI_LABEL)
        self.ai_tasks = wx.Choice(
            dialog, choices=[task_notify.LEVEL_LABELS[level] for level in task_notify.LEVELS]
        )
        set_accessible_name(self.ai_tasks, AI_LABEL)
        self.ai_tasks.SetHelpText(AI_HELP)
        level = task_notify.normalize_level(getattr(settings, task_notify.SETTING, ""))
        self.ai_tasks.SetSelection(task_notify.LEVELS.index(level))
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
        sizer.Add(self.ai_tasks, 0, wx.LEFT | wx.RIGHT, pad)
        from quill.core.ai import agent_narration as narration

        spoken = wx.StaticText(dialog, label=narration.NARRATION_TITLE)
        self.narration = wx.Choice(
            dialog, choices=[narration.NARRATION_LABELS[mode] for mode in narration.MODES]
        )
        set_accessible_name(self.narration, narration.NARRATION_TITLE)
        self.narration.SetHelpText(
            "How much an AI task says aloud while it works. Outcomes, the default, says "
            "what each turn came to and each problem once. Steps also says each finished "
            "step and the size of each edit. Quiet says only failures, results that carry "
            "a count, and questions for you. The task window has the same choice."
        )
        mode = narration.normalize_mode(getattr(settings, narration.SETTING, ""))
        self.narration.SetSelection(narration.MODES.index(mode))
        sizer.Add(spoken, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
        sizer.Add(self.narration, 0, wx.LEFT | wx.RIGHT, pad)
        from quill.core.ai import prompt_send

        send_label = wx.StaticText(dialog, label=prompt_send.SEND_KEY_TITLE)
        self.send_key = wx.Choice(
            dialog, choices=[prompt_send.SEND_KEY_LABELS[mode] for mode in prompt_send.MODES]
        )
        set_accessible_name(self.send_key, prompt_send.SEND_KEY_TITLE)
        self.send_key.SetHelpText(
            "Which key sends what you type in an AI prompt box: the AI Conversation "
            "window, Ask, Ask Aside and the AI task windows. Enter sends is the default; "
            "Shift+Enter then makes a new line, and inside a code block opened with three "
            "backticks Enter makes a new line until the block is closed. With Control+Enter "
            "sends, Enter always makes a new line. Control+Enter always sends, and pasting "
            "never sends."
        )
        chosen = prompt_send.normalize_mode(getattr(settings, prompt_send.SETTING, ""))
        self.send_key.SetSelection(prompt_send.MODES.index(chosen))
        sizer.Add(send_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
        sizer.Add(self.send_key, 0, wx.LEFT | wx.RIGHT, pad)
        from quill.core.ai import task_usage

        self.budgets: dict[str, Any] = {}
        for key, title, counted in (
            (task_usage.STEP_BUDGET_SETTING, "Step budget for a project task", "steps"),
            (task_usage.REQUEST_BUDGET_SETTING, "Request budget for a project task", "requests"),
        ):
            name = wx.StaticText(dialog, label=title)
            spin = wx.SpinCtrl(dialog, min=0, max=task_usage.MAX_BUDGET)
            set_accessible_name(spin, title)
            spin.SetHelpText(
                f"How many {counted} one turn of an AI project task may use before it "
                "stops and asks whether to go on. It tells you once at 80 percent. "
                "0 means no budget."
            )
            spin.SetValue(task_usage.clean_budget(getattr(settings, key, 0)))
            sizer.Add(name, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
            sizer.Add(spin, 0, wx.LEFT | wx.RIGHT, pad)
            self.budgets[key] = spin

    def apply(self) -> bool:
        """Write every control back; ``True`` when any changed."""
        from quill.core.ai import agent_narration as narration
        from quill.core.ai import task_notify
        from quill.ui.spin_value import spin_value

        budgets_changed = False
        for key, spin in self.budgets.items():
            value = int(spin_value(spin))
            budgets_changed |= int(getattr(self._settings, key, 0) or 0) != value
            setattr(self._settings, key, value)
        was = narration.normalize_mode(getattr(self._settings, narration.SETTING, ""))
        self._settings.agent_narration = narration.MODES[max(0, self.narration.GetSelection())]
        from quill.core.ai import prompt_send

        key_was = prompt_send.normalize_mode(getattr(self._settings, prompt_send.SETTING, ""))
        self._settings.ai_prompt_send_key = prompt_send.MODES[max(0, self.send_key.GetSelection())]
        before = (
            bool(getattr(self._settings, "notify_transcription_finished", True)),
            bool(getattr(self._settings, "toasts_enabled", True)),
            task_notify.normalize_level(getattr(self._settings, task_notify.SETTING, "")),
        )
        self._settings.notify_transcription_finished = bool(self.notify.GetValue())
        self._settings.toasts_enabled = bool(self.toasts.GetValue())
        index = max(0, self.ai_tasks.GetSelection())
        self._settings.notify_ai_task = task_notify.LEVELS[index]
        return (
            budgets_changed
            or was != self._settings.agent_narration
            or key_was != self._settings.ai_prompt_send_key
            or before
            != (
                self._settings.notify_transcription_finished,
                self._settings.toasts_enabled,
                self._settings.notify_ai_task,
            )
        )
