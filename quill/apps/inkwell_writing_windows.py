"""The AI windows for a selection in any program (IW-WRITE-2, IW-WRITE-3).

* :class:`AiResultDialog` -- the AI's answer, read-only, and what to do with
  it: Replace the Selection, Review Each Change, or Copy.
* :class:`ReviewChangesDialog` -- every change, word by word; Space accepts or
  rejects the highlighted one (its row says which), Apply puts back the text
  with only the accepted ones. No check boxes in the list: the state is in the
  row's own words, which is what a screen reader reads.
* :class:`SavedPromptsDialog` -- the saved prompts: Add, Edit, Delete.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.dialog_contract import apply_listbox_activation, apply_modal_ids
from quill.ui.dpi import dip_size

__all__ = [
    "COPY",
    "REPLACE",
    "REVIEW",
    "AiResultDialog",
    "ReviewChangesDialog",
    "SavedPromptsDialog",
]

REPLACE = "replace"
REVIEW = "review"
COPY = "copy"
_PAD = 8


class AiResultDialog(wx.Dialog):
    """The answer, and ``action`` -- REPLACE, REVIEW or COPY -- when closed with one."""

    def __init__(self, parent: Any, title: str, answer: str, *, rewrite: bool) -> None:
        super().__init__(
            parent, title=f"AI: {title}", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.action = ""
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="A&nswer:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.text = wx.TextCtrl(self, value=answer, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.text.SetHelpText(
            "What the AI wrote for your selection. Read it with the arrow keys; nothing "
            "is changed in your program until you choose Replace or Review."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, _PAD)
        line = wx.BoxSizer(wx.HORIZONTAL)
        rows = [(REPLACE, "&Replace the Selection", "Puts the result in place of your selection.")]
        if rewrite:
            rows.append((
                REVIEW,
                "Review &Each Change...",
                "Lists every change word by word, to accept or reject each before it goes in.",
            ))
        rows.append((COPY, "&Copy", "Copies the result to the clipboard."))
        for action, label, help_text in rows:
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, a=action: self._finish(a))
            line.Add(button, 0, wx.RIGHT, 6)
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText("Closes this window. Nothing changes.")
        line.Add(close, 0)
        root.Add(line, 0, wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 560, 420))
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.text.SetFocus()

    def _finish(self, action: str) -> None:
        self.action = action
        self.EndModal(wx.ID_OK)


class ReviewChangesDialog(wx.Dialog):
    """Accept or reject each change; ``accepted`` is the set kept on Apply."""

    def __init__(self, parent: Any, review: Any, announce: Callable[[str], None]) -> None:
        super().__init__(parent, title="Review Each Change", style=wx.DEFAULT_DIALOG_STYLE)
        self._review = review
        self._announce = announce
        self.accepted: set[int] = set(range(len(review.changes)))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Changes:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.listbox = wx.ListBox(self, choices=self._rows())
        self.listbox.SetHelpText(
            "Every change the AI made, in reading order, each starting Accepted or "
            "Rejected. Space switches the highlighted one. Apply puts back your text "
            "with only the accepted changes."
        )
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, _PAD)
        line = wx.BoxSizer(wx.HORIZONTAL)
        every = wx.Button(self, label="Accept &All")
        every.SetHelpText("Accepts every change.")
        none = wx.Button(self, label="&Reject All")
        none.SetHelpText("Rejects every change, so Apply changes nothing.")
        every.Bind(wx.EVT_BUTTON, lambda _e: self.set_all(True))
        none.Bind(wx.EVT_BUTTON, lambda _e: self.set_all(False))
        line.Add(every, 0, wx.RIGHT, 6)
        line.Add(none, 0, wx.RIGHT, 6)
        line.AddStretchSpacer(1)
        apply = wx.Button(self, wx.ID_OK, label="Apply")
        apply.SetHelpText("Puts back your text with the accepted changes only.")
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Closes this window. Nothing changes.")
        line.Add(apply, 0, wx.RIGHT, 6)
        line.Add(cancel, 0)
        root.Add(line, 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 560, 420))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.listbox, lambda _e: self.toggle())
        self.listbox.Bind(wx.EVT_KEY_DOWN, self._on_key)
        if review.changes:
            self.listbox.SetSelection(0)
        self.listbox.SetFocus()

    def _rows(self) -> list[str]:
        return [
            f"{'Accepted' if i in self.accepted else 'Rejected'}: {change.spoken()}"
            for i, change in enumerate(self._review.changes)
        ] or ["No changes."]

    def _refresh(self, keep: int) -> None:
        self.listbox.Set(self._rows())
        if 0 <= keep < len(self._review.changes):
            self.listbox.SetSelection(keep)

    def toggle(self, index: int | None = None) -> None:
        at = self.listbox.GetSelection() if index is None else index
        if not 0 <= at < len(self._review.changes):
            return
        self.accepted ^= {at}
        self._refresh(at)
        self._announce("Accepted." if at in self.accepted else "Rejected.")

    def set_all(self, on: bool) -> None:
        self.accepted = set(range(len(self._review.changes))) if on else set()
        self._refresh(max(0, self.listbox.GetSelection()))
        self._announce("Every change accepted." if on else "Every change rejected.")

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_SPACE and not event.HasAnyModifiers():
            self.toggle()
            return
        event.Skip()


class SavedPromptsDialog(wx.Dialog):
    """The saved prompts; ``prompts`` is the edited list, kept on OK."""

    def __init__(
        self,
        parent: Any,
        prompts: list[Any],
        ask_text: Callable[[str, str, str], str | None],
        announce: Callable[[str], None],
    ) -> None:
        from quill.core.inkwell_tools.settings import SavedPrompt

        super().__init__(parent, title="Saved Prompts", style=wx.DEFAULT_DIALOG_STYLE)
        self._make = SavedPrompt
        self.prompts = list(prompts)
        self._ask = ask_text
        self._announce = announce
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Prompts:"), 0, wx.LEFT | wx.TOP, _PAD)
        self.listbox = wx.ListBox(self, choices=self._rows())
        self.listbox.SetHelpText(
            "Your own AI prompts, by name. Run one on a selection in any program with the "
            "Inkwell key and R, or from the AI menu. Enter edits the highlighted one."
        )
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, _PAD)
        line = wx.BoxSizer(wx.HORIZONTAL)
        for label, help_text, handler in (
            ("&Add...", "Adds a prompt: a name, then the words sent with your text.", self.add),
            ("&Edit...", "Changes the highlighted prompt's words.", self.edit),
            ("&Delete", "Deletes the highlighted prompt.", self.delete),
        ):
            button = wx.Button(self, label=label)
            button.SetHelpText(help_text)
            button.Bind(wx.EVT_BUTTON, lambda _e, h=handler: h())
            line.Add(button, 0, wx.RIGHT, 6)
        line.AddStretchSpacer(1)
        ok = wx.Button(self, wx.ID_OK, label="OK")
        ok.SetHelpText("Saves the prompts and closes.")
        cancel = wx.Button(self, wx.ID_CANCEL, label="Cancel")
        cancel.SetHelpText("Closes without saving changes.")
        line.Add(ok, 0, wx.RIGHT, 6)
        line.Add(cancel, 0)
        root.Add(line, 0, wx.EXPAND | wx.ALL, _PAD)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 520, 380))
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        apply_listbox_activation(self.listbox, lambda _e: self.edit())
        if self.prompts:
            self.listbox.SetSelection(0)
        self.listbox.SetFocus()

    def _rows(self) -> list[str]:
        return [f"{p.name}: {p.text[:60]}" for p in self.prompts] or ["No saved prompts yet."]

    def _selected(self) -> int:
        index = self.listbox.GetSelection()
        return index if 0 <= index < len(self.prompts) else -1

    def _refresh(self, keep: int) -> None:
        self.listbox.Set(self._rows())
        if self.prompts:
            self.listbox.SetSelection(min(max(keep, 0), len(self.prompts) - 1))

    def add(self) -> None:
        name = (self._ask("Name of the prompt:", "Add a Prompt", "") or "").strip()
        if not name:
            return
        text = (self._ask("Words sent with your text:", "Add a Prompt", "") or "").strip()
        if not text:
            self._announce("A prompt needs words to send. Nothing was added.")
            return
        self.prompts.append(self._make(name, text))
        self._refresh(len(self.prompts) - 1)
        self._announce(f"Added {name}.")

    def edit(self) -> None:
        index = self._selected()
        if index < 0:
            self._announce("No prompt highlighted.")
            return
        old = self.prompts[index]
        text = (self._ask("Words sent with your text:", f"Edit {old.name}", old.text) or "").strip()
        if text and text != old.text:
            self.prompts[index] = self._make(old.name, text)
            self._refresh(index)
            self._announce(f"Changed {old.name}.")

    def delete(self) -> None:
        index = self._selected()
        if index < 0:
            self._announce("No prompt highlighted.")
            return
        gone = self.prompts.pop(index)
        self._refresh(index)
        self._announce(f"Deleted {gone.name}.")
