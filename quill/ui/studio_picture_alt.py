"""Version-bound local alternative text review in the Screenshot Inspector."""

import json
from pathlib import Path

import wx

from quill.core.ai.vision_prompts import PROMPT_AIALTTEXT
from quill.core.studio_capture import verify_capture
from quill.core.studio_capture_ai import inspection_prompt
from quill.stability.task_manager import UiLifetimeToken
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, set_accessible_name
from quill.ui.dpi import dip_size

LENGTHS = {
    "Concise": "a compact phrase",
    "Short": "one purpose-aware sentence",
    "Medium": "two or three sentences with relevant context",
    "Long / extended description": "a separate structured description for a complex picture",
}


class PictureAltDialog(wx.Dialog):
    def __init__(self, parent, host, evidence, drafts):
        super().__init__(parent, title=f"Alternative text — {Path(evidence.path).name}")
        self.host = host
        self.evidence = evidence
        self.drafts = drafts
        self.proposals = {}
        self.lifetime = UiLifetimeToken()
        self.task = None
        layout = wx.BoxSizer(wx.VERTICAL)

        def add(control):
            layout.Add(control, 0, wx.EXPAND | wx.ALL, 4)

        layout.Add(wx.StaticText(self, label="&Purpose"), 0, wx.ALL, 4)
        self.purpose = wx.Choice(
            self, choices=["Informative", "Functional", "Decorative", "Image of text", "Complex"]
        )
        set_accessible_name(self.purpose, "Purpose")
        self.purpose.SetHelpText(
            "Choose how the picture will be used. Decorative pictures can have empty text."
        )
        add(self.purpose)
        self.purpose.SetSelection(0)
        layout.Add(
            wx.StaticText(self, label="Nearby &context or intended use (optional)"), 0, wx.ALL, 4
        )
        self.context = wx.TextCtrl(self)
        set_accessible_name(self.context, "Nearby context or intended use")
        self.context.SetHelpText(
            "Optional nearby words help tailor suggestions to the intended use."
        )
        add(self.context)
        layout.Add(wx.StaticText(self, label="Description &length"), 0, wx.ALL, 4)
        self.length = wx.Choice(self, choices=list(LENGTHS))
        set_accessible_name(self.length, "Description length")
        self.length.SetHelpText("Choose one of four lengths. Short is the default.")
        add(self.length)
        self.length.SetSelection(1)
        # One box, as QUILL Scan's (2026-12-09): a suggestion lands here to be
        # read and changed, not in a second read-only box to be copied across.
        layout.Add(wx.StaticText(self, label="Alternative &text"), 0, wx.ALL, 4)
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 480, 120))
        set_accessible_name(self.text, "Alternative text")
        add(self.text)
        self.text.ChangeValue(drafts.get("Short", ""))
        self.length.Bind(wx.EVT_CHOICE, self._change_length)
        self.text.Bind(wx.EVT_TEXT, self._remember)
        self.purpose.Bind(wx.EVT_CHOICE, self._clear_proposals)
        self.context.Bind(wx.EVT_TEXT, self._clear_proposals)
        self.suggest = wx.Button(self, label="&Suggest alt text...")
        self.suggest.Bind(wx.EVT_BUTTON, self._suggest)
        layout.Add(self.suggest, 0, wx.ALL, 4)
        save = wx.Button(self, label="Save alternative text &as...")
        save.SetHelpText("Save the alternative text for the chosen length to a new text file.")
        save.Bind(wx.EVT_BUTTON, self._save)
        layout.Add(save, 0, wx.ALL, 4)
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close review. Local text stays with this picture for the session.")
        bind_close_button(self, close, modeless=False)
        layout.Add(close, 0, wx.ALL, 4)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)
        self.text.SetHelpText(
            "The picture's alternative text, for the length chosen above. Write it, or press "
            "Suggest alt text and read and change what arrives here. A decorative picture "
            "keeps empty alternative text."
        )
        self.suggest.SetHelpText(
            "Asks once to send this picture, then puts a suggestion for each length in the "
            "Alternative text box, asking first before replacing words of your own. A "
            "billing-enabled API key is required."
        )
        self.text.SetFocus()

    def _change_length(self, _event):
        self.text.ChangeValue(self.drafts.get(self.length.GetStringSelection(), ""))

    def _clear_proposals(self, event):
        self.proposals.clear()
        event.Skip()

    def _remember(self, _event):
        self.drafts[self.length.GetStringSelection()] = self.text.GetValue()

    def _save(self, _event):
        dialog = wx.FileDialog(
            self,
            "Save alternative text as a new file",
            wildcard="Text files|*.txt",
            style=wx.FD_SAVE,
        )
        try:
            if self.host._show_modal_dialog(dialog, "Save alternative text") != wx.ID_OK:
                return
            with Path(dialog.GetPath()).open("x", encoding="utf-8") as output:
                output.write(self.text.GetValue())
            self.host._announce("Alternative text saved.")
        except OSError as error:
            self.host._announce(f"Could not save alternative text: {error}")
        finally:
            dialog.Destroy()

    def _suggest(self, _event):
        if self.purpose.GetStringSelection() == "Decorative":
            self.host._announce("Decorative use: leave the alternative text empty.")
            return
        evidence = self.evidence
        formats = "\n".join(f"{label}: {instruction}" for label, instruction in LENGTHS.items())
        question = (
            f"Draft four alternatives for {self.purpose.GetStringSelection()} use. "
            f"Return only JSON with these exact keys and string values:\n{formats}\n"
            f"Nearby context: {self.context.GetValue()}. "
            "Do not guess identities, illegible text or quantities."
        )
        try:
            verify_capture(Path(evidence.path), evidence.target, expected_sha256=evidence.sha256)
        except (OSError, ValueError) as error:
            self.host._announce(str(error))
            return
        route = self.host._approve_capture_ai(
            evidence, inspection_prompt(PROMPT_AIALTTEXT, question)
        )
        if route is None:
            return
        for control in (self.length, self.context, self.purpose, self.suggest):
            control.Disable()

        def finish():
            for control in (self.length, self.context, self.purpose, self.suggest):
                control.Enable()

        def ready(_task, result):
            finish()
            try:
                proposals = json.loads(result.strip().removeprefix("```json").removesuffix("```"))
                if not isinstance(proposals, dict) or any(
                    not isinstance(proposals.get(key), str) or not proposals[key].strip()
                    for key in LENGTHS
                ):
                    raise ValueError
            except (TypeError, ValueError):
                self.host._announce("The provider returned incomplete drafts. Your words are kept.")
                return
            self.proposals = {key: proposals[key].strip() for key in LENGTHS}
            take_suggestions(self, self.proposals)

        def failed(_task, error):
            finish()
            self.host._announce(str(error))

        self.task = self.host._studio_send_inspection(
            evidence,
            (PROMPT_AIALTTEXT, question, ""),
            route,
            ready,
            failed,
            self.lifetime,
            raw_answer=True,
        )

    def stop(self):
        self.lifetime.invalidate()
        if self.task is not None:
            self.task.cancellation_token.cancel()


def take_suggestions(dialog, proposals):
    """Suggestions into the one box: asked first only over the person's own words."""
    from quill.core.ai.reviewed_picture_alt import (
        REPLACE_QUESTION,
        merge_suggestions,
        needs_replace_question,
    )

    shown = dialog.length.GetStringSelection()
    replace = True
    if needs_replace_question(dialog.text.GetValue(), proposals.get(shown, "")):
        answer = dialog.host._show_message_box(
            REPLACE_QUESTION, "Use the suggestion?", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION
        )
        replace = answer in (wx.YES, wx.ID_YES)
    said = merge_suggestions(dialog.drafts, proposals, shown, replace_shown=replace)
    dialog.text.ChangeValue(dialog.drafts.get(shown, ""))
    dialog.text.SetInsertionPoint(0)
    dialog.text.SetFocus()
    dialog.host._announce(said)
