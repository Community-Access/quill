"""Speech Models guidance. Recording downloads never change a dictation preference."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

import wx

from quill.core.windows_dictation import model_advice
from quill.core.windows_dictation.model_catalog import DownloadableModel


@dataclass
class RecordingOffer:
    """Browsing is independent of choosing a model or starting a recording."""

    models: tuple[DownloadableModel, ...]
    recommended: DownloadableModel | None
    title: str
    subject: str
    language: str
    preferred: bool
    safe_mode: Callable[[], bool]
    translating: bool
    item_id: str = ""
    failed: str = ""
    start: bool = False
    use: bool = False
    start_button: Any = field(init=False, default=None)

    def add_controls(self, dialog: Any, root: Any, pad: int) -> None:
        recommendation = self.explanation()
        if self.safe_mode():
            recommendation += "Safe Mode blocks model downloads. "
        description = wx.StaticText(
            dialog,
            label=(
                recommendation + "Only models for this language are listed. Your recording "
                "stays on this computer. Download keeps your current selection. "
                "Use for Recording selects an installed model without starting."
            ),
        )
        description.Wrap(dialog.FromDIP(560))
        root.Add(description, 0, wx.ALL, pad)

    def add_start(self, dialog: Any, root: Any, pad: int) -> None:
        self.start_button = wx.Button(dialog, label="Download and Transcri&be...")
        self.start_button.SetHelpText(
            "Confirm the download, then transcribe just this recording or chapter on this "
            "computer. This requires one selected file and compatible settings."
        )
        self.start_button.Bind(wx.EVT_BUTTON, lambda event: dialog._on_download(event, start=True))
        root.Add(self.start_button, 0, wx.ALL, pad)

    def controls(self, dialog: Any, close: Any) -> None:
        dialog.remove.Hide()
        close.SetLabel("Use &Another Model")
        close.SetHelpText("Return to your selection. This stops a download in progress.")
        dialog.use.SetLabel("&Use for Recording")
        dialog.use.SetHelpText("Select this installed model. Choose Transcribe to start.")

    def action(self, start: bool) -> str:
        if start:
            return f"After verification, transcribe {self.title} once on this computer."
        return "Keep the current selection. Transcription will not start."

    def explanation(self) -> str:
        if self.recommended is None:
            return ""
        reason = (
            "your saved model for this language"
            if self.preferred
            else f"the smallest available download for {self.language}"
        )
        return f"Suggested: {self.recommended.name}, {reason}. "

    def can_start(self, model: DownloadableModel | None) -> bool:
        return bool(
            self.title
            and model
            and not self.safe_mode()
            and (not self.translating or "translate" in model.tasks)
        )

    def kept(self) -> str:
        if not self.subject:
            return "Your choices are unchanged."
        return f"Your {self.subject} is still selected."

    def failure(self, model: DownloadableModel, reason: str) -> str:
        self.start = False
        self.failed = model.id
        return f"{reason.rstrip('.')}. {self.kept()} Choose Retry Download or Use Another Model."

    def stopped(self, model: DownloadableModel, installed: bool) -> str:
        if installed:
            return f"Model ready. {self.kept()} Transcription was cancelled."
        return self.failure(model, f"Download of {model.name} stopped. Partial files are kept")

    def update_actions(self, dialog: Any, model: DownloadableModel | None, allowed: bool) -> bool:
        retry = model is not None and model.id == self.failed
        dialog.download.SetLabel("Retry &Download..." if retry else "&Download...")
        allowed = allowed and not self.safe_mode()
        self.start_button.Enable(allowed and self.can_start(model))
        return allowed

    def blocked(self, dialog: Any, model: DownloadableModel, reason: str) -> None:
        message = self.failure(model, reason)
        dialog._show_details()
        dialog._tell(message, wx.ICON_WARNING)
        dialog.download.SetFocus()


def add_advice(dialog: Any, root: Any, pad: int) -> None:
    """Dictation settings only. These recommendations include built-in models."""
    intro = wx.StaticText(
        dialog,
        label=(
            "Dictation already works with the built-in engines. These are optional, "
            "larger models for better accuracy, in our suggested order; your voice "
            "never leaves this computer."
        ),
    )
    intro.Wrap(620)
    root.Add(intro, 0, wx.ALL, pad)

    # D-22: one model suggested for this computer, with its reasons as text
    # to read, never a switch.
    priority_label = wx.StaticText(dialog, label="&What matters most:")
    dialog.priority = wx.Choice(dialog, choices=[label for _v, label in model_advice.PRIORITIES])
    dialog.priority.SetName("What matters most")
    dialog.priority.SetHelpText(
        "What the recommendation below aims for: a balance of speed and accuracy, "
        "the quickest response after you pause, or the fewest mistakes this "
        "computer can keep up with. It only changes the advice, never your model."
    )
    dialog.priority.SetSelection(0)
    dialog.priority.Bind(wx.EVT_CHOICE, dialog._on_priority)
    advice_label = wx.StaticText(dialog, label="Re&commendation:")
    dialog.advice = wx.TextCtrl(dialog, style=wx.TE_MULTILINE | wx.TE_READONLY)
    dialog.advice.SetName("Recommendation")
    dialog.advice.SetHelpText(
        "The model that suits this computer and why: whether it keeps up, about "
        "how soon your words appear after you pause, its tier and its download "
        "size. The figures are estimates. Nothing changes until you choose a model."
    )
    dialog.show_recommended = wx.Button(dialog, label="&Show Recommended Model")
    dialog.show_recommended.SetHelpText(
        "Move to the recommended model in the list below, to read its details and "
        "download or use it. It does not download or choose anything."
    )
    dialog.show_recommended.Bind(wx.EVT_BUTTON, dialog._on_show_recommended)
    priority_row = wx.BoxSizer(wx.HORIZONTAL)
    priority_row.Add(priority_label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, pad)
    priority_row.Add(dialog.priority, 1)
    root.Add(priority_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, pad)
    root.Add(advice_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, pad)
    root.Add(dialog.advice, 0, wx.EXPAND | wx.ALL, pad)
    dialog.switch_recommended = wx.Button(dialog, label="Switc&h to Recommended Model")
    dialog.switch_recommended.SetHelpText(
        "Choose the recommended model as the speech engine, changing nothing else. "
        "From Dictation Settings, press OK there to keep it. A model not yet on this "
        "computer is not downloaded: you are told, and taken to its row."
    )
    dialog.switch_recommended.Bind(wx.EVT_BUTTON, dialog._on_switch_recommended)
    recommended_row = wx.BoxSizer(wx.HORIZONTAL)
    recommended_row.Add(dialog.show_recommended, 0, wx.RIGHT, pad)
    recommended_row.Add(dialog.switch_recommended, 0)
    root.Add(recommended_row, 0, wx.LEFT | wx.RIGHT, pad)
