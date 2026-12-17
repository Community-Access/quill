"""Review the exact local pixels and optional text before saving a share copy."""

from __future__ import annotations

import io
from pathlib import Path

import wx

from quill.core.ai.reviewed_picture_alt import DECORATIVE_COPY_NOTE, PURPOSE_KEY, is_decorative
from quill.io.picture_clean_copy import prepare_share_picture
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog


def review_frame_copy(parent, host, label, pixels, drafts):
    """Take a snapshot of the expressly selected frame. The source stays read-only."""
    with wx.TextEntryDialog(
        parent,
        "Optional black rectangles, one per line: left, top, width, height as percentages. "
        "Leave blank to keep all visible pixels.",
        f"Redact {label}",
        style=wx.OK | wx.CANCEL | wx.TE_MULTILINE,
    ) as entry:
        if show_modal_dialog(entry, "Redact selected picture") != wx.ID_OK:
            return False
        locations = entry.GetValue().strip()
    try:
        regions = [
            tuple(map(float, line.split(","))) for line in locations.splitlines() if line.strip()
        ]
        picture = prepare_share_picture(io.BytesIO(pixels), "PNG", regions)
    except (OSError, ValueError) as error:
        show_message_box(str(error), "Could not prepare picture", wx.OK | wx.ICON_ERROR, parent)
        return False

    with wx.Dialog(parent, title=f"Review safe picture copy — {label}") as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        preview = wx.Image(io.BytesIO(picture.encoded), wx.BITMAP_TYPE_PNG)
        width, height = preview.GetSize()
        scale = min(1, 440 / width, 230 / height)
        bitmap = wx.StaticBitmap(
            dialog,
            bitmap=wx.Bitmap(
                preview.Scale(max(1, int(width * scale)), max(1, int(height * scale)))
            ),
        )
        bitmap.SetName(label + " safe copy")
        layout.Add(bitmap)
        layout.Add(
            wx.StaticText(
                dialog,
                label=f"{label}: {width} by {height} pixels. "
                f"Black rectangles in percent: {locations or 'none'}.",
            )
        )
        key = (label, picture.version)
        reviewed = drafts.setdefault(key, {})
        fields = []
        for name, value in zip(
            ("Short alternative text", "Extended description"),
            (reviewed.get("Short", ""), reviewed.get("Long / extended description", "")),
            strict=True,
        ):
            layout.Add(wx.StaticText(dialog, label=name))
            field = wx.TextCtrl(dialog, value=value, name=name, style=wx.TE_MULTILINE)
            field.SetHelpText("Edit locally. Select and copy reviewed text with Ctrl+A and Ctrl+C.")
            layout.Add(field, flag=wx.EXPAND)
            fields.append(field)
        alternatives = wx.Button(dialog, label="Review or &suggest alt text...")
        alternatives.SetHelpText(
            "Edit four lengths locally, copy or save reviewed text, or approve one paid suggestion."
        )

        def review_text(event):
            from quill.ui.reviewed_picture_alt import PictureAltDialog

            if not is_decorative(reviewed.get(PURPOSE_KEY)):  # empty boxes keep nothing
                reviewed["Short"], reviewed["Long / extended description"] = (
                    f.GetValue() for f in fields
                )
            with PictureAltDialog(dialog, host, label, picture, reviewed) as alt:
                try:
                    show_modal_dialog(alt, "Review alternative text")
                finally:
                    alt.stop()
            show_reviewed()
            embed.SetValue(False)

        alternatives.Bind(wx.EVT_BUTTON, review_text)
        layout.Add(alternatives)
        revise = wx.Button(dialog, label="Re&vise this copy with AI...")
        revise.SetHelpText(
            "Approve a source-guided edit of this non-sensitive still as a new candidate."
        )

        def revise_selected(_event):
            from quill.ui.reviewed_picture_revision import review_revision

            review_revision(dialog, host, label, picture)
            revise.SetFocus()

        revise.Bind(wx.EVT_BUTTON, revise_selected)
        layout.Add(revise)
        copy = wx.Button(dialog, label="&Copy picture with description...")
        copy.SetHelpText(
            "Copy this safe copy, black rectangles and all, so its short alternative text "
            "arrives as alt text in Word, Outlook or a web editor. Choose the format first. "
            "A decorative picture copies with empty alt text. Nothing is sent or saved."
        )

        def copy_selected(_event):
            from quill.ui.picture_copy import copy_picture_with_description

            copy_picture_with_description(
                dialog,
                host._announce,
                picture.encoded,
                fields[0].GetValue(),
                purpose=reviewed.get(PURPOSE_KEY, ""),
                name=label + " safe copy",
                show=show_modal_dialog,
            )

        copy.Bind(wx.EVT_BUTTON, copy_selected)
        layout.Add(copy)
        embed = wx.CheckBox(dialog, label="&Embed this reviewed text in this PNG copy")
        embed.SetHelpText("Off by default. Approve only the text reviewed for this exact picture.")
        layout.Add(embed)
        note = wx.StaticText(dialog, label="")
        layout.Add(note)

        def show_reviewed():
            # A decorative picture has nothing to embed: its alternative text is
            # empty on purpose. The words kept for it stay in *reviewed*, never
            # in these boxes, so Embed cannot write them into the copy.
            decorative = is_decorative(reviewed.get(PURPOSE_KEY))
            for field, key in zip(fields, ("Short", "Long / extended description"), strict=True):
                field.ChangeValue("" if decorative else reviewed.get(key, ""))
                field.SetEditable(not decorative)
            if decorative:
                embed.SetValue(False)
            embed.Enable(not decorative)
            note.SetLabel(DECORATIVE_COPY_NOTE if decorative else "")
            note.Wrap(dialog.FromDIP(440))
            dialog.Layout()

        show_reviewed()
        layout.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL))
        apply_modal_ids(
            dialog,
            affirmative_id=wx.ID_OK,
            cancel_id=wx.ID_CANCEL,
            affirmative_label="Choose new file...",
        )
        dialog.SetSizerAndFit(layout)
        fields[0].SetFocus()
        if show_modal_dialog(dialog, "Review safe picture copy") != wx.ID_OK:
            return False
        short, extended = (field.GetValue() for field in fields)
        if is_decorative(reviewed.get(PURPOSE_KEY)):
            approval = None  # nothing is embedded, and the kept words stay as they were
        else:
            reviewed["Short"], reviewed["Long / extended description"] = short, extended
            approval = (picture.version, short, extended) if embed.IsChecked() else None
    with wx.FileDialog(
        parent,
        "Save safe picture copy to a new file",
        defaultFile="safe-frame.png",
        wildcard="PNG picture (*.png)|*.png",
        style=wx.FD_SAVE,
    ) as picker:
        if show_modal_dialog(picker, "Save safe picture copy") != wx.ID_OK:
            return False
        try:
            picture.save(Path(picker.GetPath()), approval, app="Quill Converter")
        except (OSError, ValueError) as error:
            show_message_box(str(error), "Could not save safe copy", wx.OK | wx.ICON_ERROR, parent)
            return False
    return True
