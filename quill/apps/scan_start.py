"""Choose a task before looking for hardware. Explicit Explorer requests win."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.io.scanning.inbox import accepted
from quill.ui.dialog_contract import show_modal_dialog

TASKS = (
    ("files", "Recognize text from a &file...", "Choose pictures or PDFs to read locally."),
    ("clipboard", "Recognize text from the clip&board", "Read a copied picture or screenshot."),
    ("scan", "&Scan a document", "Scan using your usual reading and scanner settings."),
    ("camera", "Capture with a &camera...", "Open the camera to take a picture."),
    ("phone", "Receive from a &phone...", "Receive pictures over Wi-Fi."),
    ("open", "&Open a saved session...", "Choose a saved QUILL Scan session."),
    ("workspace", "Open the full &workspace", "Go to the workspace without starting a task."),
)
STARTUP = {
    "welcome": "Show the start screen",
    "workspace": "Open the workspace with the last selected source",
    "flatbed": "Open the scanning workspace",
    "files": "Choose pictures or PDFs to recognize",
    "camera": "Open the camera",
}


def configure(frame, parent=None):
    title = "Startup preferences"
    with wx.SingleChoiceDialog(
        parent or frame, "When QUILL Scan opens in the foreground", title, list(STARTUP.values())
    ) as dialog:
        dialog.SetHelpText("Use the arrows to choose a task. Tray startup stays separate.")
        dialog.SetSelection(list(STARTUP).index(frame.options.startup))
        if show_modal_dialog(dialog, title) != wx.ID_OK:
            return
        choice = list(STARTUP)[dialog.GetSelection()]
    options = replace(frame.options, startup=choice)
    try:
        options.save(frame.options_path)
    except OSError:
        frame.say("Could not save startup preferences.")
        return
    frame.options = options
    frame.say(f"Startup saved. {STARTUP[choice]}.")


def choose_task(frame):
    title = "Welcome to QUILL Scan"
    with wx.Dialog(frame, title=title) as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        gap = dialog.FromDIP(6)
        layout.Add(wx.StaticText(dialog, label="What would you like to do?"), 0, wx.ALL, gap)
        actions = {}
        for key, label, help_text in TASKS:
            button = wx.Button(dialog, label=label)
            button.SetHelpText(help_text)
            actions[button.GetId()] = key
            button.Bind(wx.EVT_BUTTON, lambda event: dialog.EndModal(event.GetId()))
            layout.Add(button, 0, wx.EXPAND | wx.ALL, gap)
            if key == "files":
                first = button
        settings = wx.Button(dialog, label="Startup prefer&ences...")
        settings.SetHelpText("Choose what to open next time you start QUILL Scan.")
        settings.Bind(wx.EVT_BUTTON, lambda event: configure(frame, dialog))
        layout.Add(settings, 0, wx.EXPAND | wx.ALL, gap)

        def on_key(event):
            if event.GetKeyCode() == wx.WXK_ESCAPE:
                dialog.EndModal(wx.ID_CANCEL)
            else:
                event.Skip()

        dialog.Bind(wx.EVT_CHAR_HOOK, on_key)
        dialog.SetSizerAndFit(layout)
        dialog.CentreOnParent()
        first.SetDefault()
        first.SetFocus()
        return actions.get(show_modal_dialog(dialog, title), "workspace")


def start_screen(frame):
    run_task(frame, choose_task(frame))


def run_task(frame, task):
    if frame.closed or frame.busy:
        if not frame.closed:
            frame.say("Finish the current task first.")
        return
    if task in ("workspace", "flatbed", "scan"):
        if task != "workspace":
            frame.source.select("flatbed")
        frame.source.area().SetFocus()
        if task == "scan":
            frame.go(frame.options.read_after_scan)
        elif not frame.devices:
            frame.refresh()
    elif task in ("files", "clipboard"):
        if task == "files":
            frame.source.select("files")
            frame.run_or_explain("import_images", lambda: frame.import_images(recognize=True))
        else:
            frame.run_or_explain("paste_picture", lambda: frame.paste_picture(recognize=True))
    else:
        if task in ("phone", "camera"):
            frame.source.select(task)
        key = "receive_phone" if task == "phone" else task
        frame.ProcessCommand(frame.commands[key].GetId())


def launch(frame, args):
    explorer = args[:1] == ["--recognize"]
    if not explorer and (frame.tray.start or "--tray" in args):
        frame.tray.launch(hidden=True)
        frame.refresh()
        return
    frame.Show()
    if explorer:
        paths = [Path(arg) for arg in args[1:]]
        # Recovery is still available from File. Never mix two documents.
        if not paths or not all(p.is_absolute() and accepted(p) and p.is_file() for p in paths):
            frame.say("Choose existing pictures or PDFs to recognize.")
            return
        frame.source.select("files")
        wx.CallAfter(frame.add_pictures, paths, recognize=True)
    elif frame.recovery_found is not None:
        return  # start_recovery already queued the recovery prompt
    elif args == ["--workspace"]:
        wx.CallAfter(run_task, frame, "workspace")
    elif frame.options.startup == "welcome":
        wx.CallAfter(start_screen, frame)
    else:
        wx.CallAfter(run_task, frame, frame.options.startup)
