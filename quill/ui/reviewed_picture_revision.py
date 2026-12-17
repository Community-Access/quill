"""Review a source-guided edit and save a separate candidate on explicit request."""

import io
from pathlib import Path

import wx

from quill.core.ai.model_manager import load_ai_enabled
from quill.core.ai.reviewed_picture_revision import RevisionApproval, revise_picture, revision_route
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.surface_lifetime import lifetime_for
from quill.ui.wordpress_picture_ai import own_key_provider


def review_revision(parent, host, label, picture):
    def current_route():
        return revision_route(
            own_key_provider(host),
            safe_mode=host._safe_mode,
            ai_enabled=load_ai_enabled(),
        )

    route = current_route()
    if route is None:
        host._announce("Revision requires a supported edit service and a billing-enabled own key.")
        return
    with wx.Dialog(parent, title=f"Revise this copy with AI — {label}") as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        eligible = wx.CheckBox(dialog, label="I confirm this is a &non-sensitive picture")
        eligible.SetHelpText("Private paperwork and sensitive images are ineligible.")
        layout.Add(eligible)
        layout.Add(wx.StaticText(dialog, label="Requested &change"))
        prompt = wx.TextCtrl(dialog, style=wx.TE_MULTILINE, name="Requested change")
        prompt.SetHelpText("Describe a change, such as removing an object from the background.")
        layout.Add(prompt, flag=wx.EXPAND)
        send = wx.Button(dialog, label="&Review request...")
        send.SetHelpText("Review the service, cost notice and exact instructions before sending.")
        layout.Add(send)
        choice = GroupedRadioBox(dialog, label="Compare versions", choices=[label, "AI candidate"])
        choice.SetSelection(0)
        choice.Enable(False)
        layout.Add(choice)
        bitmap = wx.StaticBitmap(dialog)
        layout.Add(bitmap)
        status = wx.StaticText(dialog, label="Reviewing the original selected frame.")
        layout.Add(status)
        save = wx.Button(dialog, label="&Save candidate as a new PNG...")
        save.SetHelpText("Save the generated candidate as a new file, without descriptions.")
        save.Disable()
        layout.Add(save)
        layout.Add(dialog.CreateButtonSizer(wx.CANCEL))
        apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        dialog.SetSizer(layout)
        dialog.SetSize(dip_size(dialog, 520, 550))
        candidate = None
        task = None
        lifetime = lifetime_for(dialog)

        def say(message):
            status.SetLabel(message)
            host._announce(message)

        def display(event=None):
            chosen = candidate if choice.GetSelection() == 1 else picture
            if chosen is None:
                return
            version = choice.GetStringSelection()
            image = wx.Image(io.BytesIO(chosen.encoded), wx.BITMAP_TYPE_PNG)
            scale = min(1, 420 / image.Width, 210 / image.Height)
            bitmap.SetBitmap(
                wx.Bitmap(
                    image.Scale(max(1, int(image.Width * scale)), max(1, int(image.Height * scale)))
                )
            )
            bitmap.SetName(version)
            say(f"{version}, {image.Width} by {image.Height} pixels.")
            dialog.Layout()

        def returned(_op, result):
            nonlocal candidate
            candidate = result
            choice.Enable()
            choice.SetSelection(1)
            save.Enable()
            display()
            say("AI candidate selected. Review it and write fresh descriptions before sharing.")
            choice.SetFocus()

        def failed(_op, error):
            say(str(error))
            for control in (send, eligible, prompt):
                control.Enable()
            send.SetFocus()

        def request(_event):
            instructions = prompt.GetValue().strip()
            if not eligible.IsChecked() or not instructions:
                say("Confirm that the picture is non-sensitive and enter the requested change.")
                return
            if current_route() != route:
                say("The edit connection changed. Close and review again.")
                return
            approval = RevisionApproval(route, picture.version, instructions)
            question = (
                f"Send only the reviewed PNG of {label} to {route.provider}?\n"
                f"SHA-256: {picture.version}\nModel: {route.model}\nEndpoint: {route.endpoint}\n"
                f"Requested change: {instructions}\n\nA billing-enabled API key is required. "
                "Charges are separate from a chat subscription. The generated candidate may "
                "change more than requested. Use local solid redaction for privacy."
            )
            ask_own = getattr(host, "_confirm_ai_send", None)  # Scan: with "don't ask again"
            if callable(ask_own):
                answer = wx.YES if ask_own(question, "Approve one picture revision") else wx.NO
            else:
                answer = host._show_message_box(
                    question,
                    "Approve one picture revision",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                )
            if answer not in (wx.YES, wx.ID_YES):
                say("Revision declined. Nothing was sent.")
                return
            for control in (send, eligible, prompt):
                control.Disable()
            say("Requesting one revision. Close to discard the result.")

            def worker(*, cancellation_token, **_kwargs):
                return revise_picture(
                    lambda: (picture, True),
                    current_route,
                    approval,
                    lambda: not lifetime.is_alive or cancellation_token.is_cancelled(),
                )

            nonlocal task
            task = host._task_manager.submit(
                "Revise reviewed picture",
                worker,
                on_success=returned,
                on_failure=failed,
                ui_lifetime=lifetime,
            )

        def save_candidate(_event):
            if candidate is None:
                return
            with wx.FileDialog(
                dialog,
                "Save AI candidate",
                defaultFile="candidate.png",
                wildcard="PNG picture (*.png)|*.png",
                style=wx.FD_SAVE,
            ) as picker:
                if host._show_modal_dialog(picker, "Save AI candidate") != wx.ID_OK:
                    return
                try:
                    candidate.save(Path(picker.GetPath()))
                except (ValueError, OSError) as error:
                    say(f"Could not save candidate: {error}")
                    return
            say("Candidate saved as a new PNG.")

        send.Bind(wx.EVT_BUTTON, request)
        save.Bind(wx.EVT_BUTTON, save_candidate)
        choice.Bind(wx.EVT_RADIOBOX, display)
        display()
        eligible.SetFocus()
        try:
            host._show_modal_dialog(dialog, "Revise this copy with AI")
        finally:
            lifetime.invalidate()
            if task is not None:
                host._task_manager.cancel(task.operation_id)
