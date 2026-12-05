"""Native keyboard-accessible OCR settings for QUILL Scan."""

import wx

from quill.io.scanning.recognition import Preferences
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.spoken_name import set_spoken_name


def edit_preferences(parent, prefs):
    with wx.Dialog(parent, title="OCR settings") as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        engine = wx.Choice(dialog, choices=["Windows OCR", "Tesseract"])
        engine.SetStringSelection(prefs.engine)
        executable = wx.TextCtrl(dialog, value=prefs.executable)
        language = wx.TextCtrl(dialog, value=prefs.language)
        data = wx.TextCtrl(dialog, value=prefs.tessdata)
        set_spoken_name(engine, "Recognition engine")
        set_spoken_name(executable, "Tesseract executable")
        set_spoken_name(language, "Language code")
        set_spoken_name(data, "Language data folder")
        for label, control, help_text in [
            (
                "Recognition engine",
                engine,
                "Save to check Tesseract and its languages. Missing items prompt for setup.",
            ),
            (
                "Tesseract executable",
                executable,
                "Enter its full path or leave blank for automatic discovery.",
            ),
            ("Language code", language, "Enter an installed Tesseract language, for example eng."),
            (
                "Language data folder",
                data,
                "Enter the tessdata folder or leave blank for the engine default.",
            ),
        ]:
            layout.Add(wx.StaticText(dialog, label=label), 0, wx.ALL, 4)
            control.SetHelpText(help_text)
            layout.Add(control, 0, wx.EXPAND | wx.ALL, 4)
        layout.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL, 6)
        dialog.SetSizerAndFit(layout)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_CANCEL)
        engine.SetFocus()
        if show_modal_dialog(dialog, "OCR settings") == wx.ID_OK:
            return Preferences(
                engine.GetStringSelection(),
                executable.Value.strip(),
                language.Value.strip(),
                data.Value.strip(),
            )
    return None
