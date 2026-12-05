"""Shared, version-bound local alternative text review for a prepared picture."""

import threading
from pathlib import Path

import wx

from quill.core.ai.reviewed_picture_alt import LENGTHS, AltRequest, alt_prompt, suggest_drafts
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, set_accessible_name
from quill.ui.dpi import dip_size


class PictureAltDialog(wx.Dialog):
    def __init__(self, parent, host, label, picture, drafts):
        super().__init__(parent, title=f"Alternative text — {label}")
        self.host = host
        self.picture = picture
        self.picture_label = label
        self.drafts = drafts
        self.proposals = {}
        self.closed = threading.Event()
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
        layout.Add(
            wx.StaticText(self, label="&Reviewed text (Ctrl+A, Ctrl+C to copy)"), 0, wx.ALL, 4
        )
        self.text = wx.TextCtrl(self, style=wx.TE_MULTILINE, size=dip_size(self, 480, 80))
        set_accessible_name(self.text, "Reviewed text")
        add(self.text)
        self.text.ChangeValue(drafts.get("Short", ""))
        self.length.Bind(wx.EVT_CHOICE, self._change_length)
        self.text.Bind(wx.EVT_TEXT, self._remember)
        layout.Add(wx.StaticText(self, label="AI &draft for review"), 0, wx.ALL, 4)
        self.proposal = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 480, 80)
        )
        set_accessible_name(self.proposal, "AI draft for review")
        self.proposal.SetHelpText(
            "Read the selected AI draft. Copy reviewed words into the reviewed text field."
        )
        add(self.proposal)
        self.purpose.Bind(wx.EVT_CHOICE, self._clear_proposals)
        self.context.Bind(wx.EVT_TEXT, self._clear_proposals)
        self.suggest = wx.Button(self, label="&Suggest alt text...")
        self.suggest.Bind(wx.EVT_BUTTON, self._suggest)
        layout.Add(self.suggest, 0, wx.ALL, 4)
        save = wx.Button(self, label="Save reviewed text &as...")
        save.SetHelpText("Save only the selected reviewed text to a new local text file.")
        save.Bind(wx.EVT_BUTTON, self._save)
        layout.Add(save, 0, wx.ALL, 4)
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close review. Local text stays with this picture for the session.")
        bind_close_button(self, close, modeless=False)
        layout.Add(close, 0, wx.ALL, 4)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.SetSizerAndFit(layout)
        self.text.SetHelpText(
            "Edit locally. Text stays with these exact picture bytes during this session. "
            "Copy and paste reviewed words explicitly. Decorative images can use empty text."
        )
        self.suggest.SetHelpText(
            "Review one image request for four drafts. A billing-enabled API key is required. "
            "Charges are separate from a chat subscription."
        )
        self.text.SetFocus()

    def _change_length(self, _event):
        self.text.ChangeValue(self.drafts.get(self.length.GetStringSelection(), ""))
        self.proposal.ChangeValue(self.proposals.get(self.length.GetStringSelection(), ""))

    def _clear_proposals(self, event):
        self.proposals.clear()
        self.proposal.Clear()
        event.Skip()

    def _remember(self, _event):
        self.drafts[self.length.GetStringSelection()] = self.text.GetValue()

    def _save(self, _event):
        dialog = wx.FileDialog(
            self, "Save reviewed text as a new file", wildcard="Text files|*.txt", style=wx.FD_SAVE
        )
        try:
            if self.host._show_modal_dialog(dialog, "Save reviewed text") != wx.ID_OK:
                return
            with Path(dialog.GetPath()).open("x", encoding="utf-8") as output:
                output.write(self.text.GetValue())
            self.host._announce("Reviewed text saved.")
        except OSError as error:
            self.host._announce(f"Could not save reviewed text: {error}")
        finally:
            dialog.Destroy()

    def _suggest(self, _event):
        if self.purpose.GetStringSelection() == "Decorative":
            self.proposal.ChangeValue("Decorative use: leave the alternative text empty.")
            self.proposal.SetFocus()
            return
        from quill.core.ai.own_key import has_own_key, provider_name
        from quill.core.ai.own_key_providers import host_for, needs_key

        if self.host._safe_mode or not self.host._ai_switched_on():
            self.host._announce("Image suggestions are unavailable in Safe Mode or when AI is off.")
            return
        service = self.host._ai_service()

        def current_route():
            if service.connection_in_use != "own_key" or not service.can_do("pictures"):
                return None
            provider = service.own_key_provider
            if not provider or not needs_key(provider) or not has_own_key(provider):
                return None
            return provider, host_for(provider), service.connection_model("own_key")

        route = current_route()
        if not route or not route[2]:
            self.host._announce(
                "Choose a picture-capable model under My own key and configure "
                "a billing-enabled API key. Manual review is available offline."
            )
            return
        provider, endpoint, model = route
        prompt = alt_prompt(self.purpose.GetStringSelection(), self.context.GetValue())
        picture = self.picture
        approval = AltRequest(provider, endpoint, model, picture.version, prompt)
        confirmed = self.host._show_message_box(
            f"Send the reviewed PNG pixels of {self.picture_label} to {provider_name(provider)}?\n"
            f"Image SHA-256: {picture.version}\nModel: {model}\nEndpoint: {endpoint}\n\n"
            "This requires a billing-enabled API key. Usage may incur charges separately "
            "from a chat subscription.\n\nInstructions and context included:\n" + prompt,
            "Approve one image request",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        )
        if (
            confirmed not in (wx.YES, wx.ID_YES)
            or self.host._safe_mode
            or not self.host._ai_switched_on()
            or current_route() != route
        ):
            return
        for control in (self.purpose, self.context, self.suggest):
            control.Disable()

        def deliver(proposals, message):
            if self.closed.is_set() or not self:
                return
            for control in (self.purpose, self.context, self.suggest):
                control.Enable()
            if message:
                self.host._announce(message)
                return
            self.proposals = proposals
            self.proposal.ChangeValue(proposals[self.length.GetStringSelection()])
            self.proposal.SetFocus()

        def work(**_kwargs):
            if self.closed.is_set():
                return None
            return suggest_drafts(picture.encoded, approval)

        self.host._task_manager.submit(
            "reviewed-picture-alt",
            work,
            on_success=lambda _op, proposals: deliver(proposals, ""),
            on_failure=lambda _op, error: deliver(None, str(error)),
        )

    def stop(self):
        self.closed.set()
