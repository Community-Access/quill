"""Review the exact bounded excerpt and choose a concrete text-only destination."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import wx

from quill.core.ai.agent_fork import ForkContext
from quill.core.ai.fork_text_draft import ForkConnection
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, ok_cancel_platform_order, show_modal_dialog
from quill.ui.dpi import dip_size, fit_to_work_area
from quill.ui.hosted_ai_dialogs import _PAD, _read_only
from quill.ui.project_task_layout import ProjectTaskPanel
from quill.ui.read_only_text import size_window_for_reading

TITLE = "Review Fork Draft"


class ForkDraftReviewDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        draft: str,
        choices: Sequence[ForkConnection],
        preview: ForkContext,
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._choices = tuple(choices)
        sizer = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(sizer)
        self.body = ProjectTaskPanel(self)
        body_sizer = wx.BoxSizer(wx.VERTICAL)
        self.body.SetSizer(body_sizer)
        sizer.Add(self.body, 1, wx.EXPAND)
        self.scope = _read_only(
            self.body,
            body_sizer,
            "About this fork",
            f"Conversation context through turn {preview.turn}. "
            f"{preview.omitted_turns} earlier turns omitted. "
            + ("Recognized sensitive words were masked. " if preview.redacted else "")
            + "Review the text yourself. Create Draft opens a separate editable text-only "
            "conversation. Nothing is sent. No task tools, grants, attachments, document "
            "or project access, or old conversation history is carried over.",
            "The local scope and what is not carried over into the new draft.",
            grow=False,
        )
        body_sizer.Add(wx.StaticText(self.body, label="Choose text AI"), 0, wx.LEFT | wx.TOP, _PAD)
        self.choice = wx.ListBox(
            self.body,
            choices=[f"{item.name}, {item.model}" if item.model else item.name for item in choices],
            style=wx.LB_SINGLE,
        )
        set_accessible_name(self.choice, "Choose text AI")
        self.choice.SetHelpText(
            "Explicitly choose a ready own-key or GitHub Copilot text-only connection. "
            "Choosing does not change this app's AI setting or send anything."
        )
        self.choice.SetMinSize(dip_size(self.choice, 440, 90))
        self.choice.SetSelection(wx.NOT_FOUND)
        body_sizer.Add(self.choice, 0, wx.EXPAND | wx.ALL, _PAD)
        self.destination = _read_only(
            self.body,
            body_sizer,
            "Destination",
            "Choose an AI first.",
            "Only this destination will receive a message if you later press Send in the draft.",
            grow=False,
        )
        self.preview = _read_only(
            self.body,
            body_sizer,
            "Editable draft preview",
            draft,
            "The exact text that will be placed into the new editable draft, not sent.",
            lines=8,
        )
        row = wx.BoxSizer(wx.HORIZONTAL)
        create = wx.Button(self, wx.ID_OK, label="Create Draft")
        create.SetHelpText("Opens the reviewed text as a new editable draft. Nothing is sent.")
        create.Disable()
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Returns without creating or sending a draft.")
        cancel.SetDefault()
        for button in ok_cancel_platform_order(create, cancel):
            row.Add(button, 0, wx.RIGHT, _PAD)
        sizer.Add(row, 0, wx.ALIGN_RIGHT | wx.ALL, _PAD)

        def changed(_event: Any) -> None:
            choice = self.chosen()
            create.Enable(choice is not None)
            if choice is not None:
                self.destination.ChangeValue(
                    f"Only {choice.destination}. Sending later may use that provider's allowance "
                    "or billing. Nothing is sent now."
                )

        self.choice.Bind(wx.EVT_LISTBOX, changed)
        create.Bind(
            wx.EVT_BUTTON, lambda _event: self.EndModal(wx.ID_OK) if self.chosen() else None
        )
        apply_modal_ids(self, affirmative_id=wx.ID_NONE, escape_id=wx.ID_CANCEL)
        self.body.enable_scrolling()
        size_window_for_reading(self, largest=(700, 650))
        fit_to_work_area(self)
        self.Layout()
        self.body.Layout()
        self.choice.SetFocus()

    def chosen(self) -> ForkConnection | None:
        index = self.choice.GetSelection()
        return self._choices[index] if 0 <= index < len(self._choices) else None


def review_fork_draft(
    parent: wx.Window, draft: str, choices: Sequence[ForkConnection], preview: ForkContext
) -> ForkConnection | None:
    dialog = ForkDraftReviewDialog(parent, draft, choices, preview)
    try:
        return dialog.chosen() if show_modal_dialog(dialog, TITLE) == wx.ID_OK else None
    finally:
        dialog.Destroy()
