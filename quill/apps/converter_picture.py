"""Native Converter command for reviewing and saving a local frame pair."""

from __future__ import annotations

import math
import threading
from pathlib import Path

import wx

from quill.core.audio.convert import CancelToken
from quill.core.audio.picture_preview import compare_picture
from quill.core.speech.ffmpeg import find_ffprobe
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids, show_message_box
from quill.ui.picture_preview import PicturePreview


def preview_picture(host):
    if host._busy:
        host._announce("Stop the current job before preparing a picture preview.")
        return
    source = host._preview_source()
    if source is None:
        host._announce("Select a queued video first.")
        return
    ffmpeg, ffprobe = host._ffmpeg(), find_ffprobe()
    if not ffmpeg or not ffprobe:
        host._announce("Picture preview needs local FFmpeg and FFprobe.")
        return
    with wx.TextEntryDialog(
        host.frame,
        "Seconds from the start of the trimmed output:",
        "Compare converted picture",
        "0",
    ) as dialog:
        if host._show_modal_dialog(dialog, "Compare converted picture") != wx.ID_OK:
            return
        try:
            moment = float(dialog.GetValue())
        except ValueError:
            moment = -1.0
        if not math.isfinite(moment) or moment < 0:  # "nan", "inf" and "-5" parse too
            host._announce("Enter a time in seconds, 0 or more.")
            return
    spec = host.current_spec()
    cancel = CancelToken()
    host._begin_work("Preparing local picture comparison", cancel)

    def finish(result, error):
        if not host.frame or host.frame.IsBeingDeleted():
            return
        host._end_work()
        if error or cancel.is_cancelled():
            message = "Picture preview stopped." if cancel.is_cancelled() else str(error)
            host._set_status(message)
            host._announce(message)
            return
        host._set_status("Picture comparison ready.")
        # Convert > Inspect Compared Frames in Studio reaches this pair (#4154).
        host._last_picture_comparison = (source, result)
        show_comparison(host, source, result)

    def worker():
        try:
            result = compare_picture(ffmpeg, ffprobe, source, spec, moment, cancel.is_cancelled)
        except Exception as error:
            wx.CallAfter(finish, None, str(error))
        else:
            wx.CallAfter(finish, result, None)

    host._work_thread = threading.Thread(target=worker, daemon=True, name="converter-picture")
    host._work_thread.start()


def save_picture_copy(host, parent, label, data):
    """Save *data* (one frame's PNG) to a new file the person names."""
    with wx.FileDialog(
        parent,
        "Save selected picture to a new file",
        defaultFile=label.lower() + ".png",
        wildcard="PNG picture (*.png)|*.png",
        style=wx.FD_SAVE,
    ) as picker:
        if host._show_modal_dialog(picker, "Save selected picture") == wx.ID_OK:
            try:
                with Path(picker.GetPath()).open("xb") as handle:
                    handle.write(data)
            except OSError as error:
                show_message_box(
                    str(error),
                    "Could not save picture",
                    wx.OK | wx.ICON_ERROR,
                    parent=parent,
                    announce=host._announce,
                )


def show_comparison(host, source, result):
    with wx.Dialog(host.frame, title=f"Compare pictures — {source.name}") as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        choice = GroupedRadioBox(dialog, label="Selected picture", choices=["Source", "Converted"])
        # The family's picture panel (Scan, Picture Maker): fits the window, no tab stop.
        bitmap = PicturePreview(dialog, "Selected picture", (480, 270))
        report_label = wx.StaticText(dialog, label="Measured source and encoded sample properties")
        report = wx.TextCtrl(dialog, value=result.report, style=wx.TE_MULTILINE | wx.TE_READONLY)
        report.SetName("Measured source and encoded sample properties")
        save = wx.Button(dialog, label="&Save selected picture as PNG...")
        safe = wx.Button(dialog, label="Save safe copy of selected &frame...")
        safe.SetHelpText(
            "Review flattened redactions and optionally embed approved text in a new PNG."
        )
        studio = wx.Button(dialog, label="&Inspect in QUILL Studio...")
        studio.SetHelpText(
            "Open the selected frame, then the other one, in QUILL Studio's picture "
            "inspector. Nothing is sent anywhere. Without Studio, offers to save a copy."
        )
        drafts = {}

        def share(event):
            from quill.ui.picture_share_review import review_frame_copy

            label = f"{choice.GetStringSelection()} frame of {source.name}"
            if review_frame_copy(dialog, host, label, selected(), drafts):
                host._announce("Safe picture copy saved.")

        safe.Bind(wx.EVT_BUTTON, share)
        choice.SetHelpText("Use the arrow keys to select the source or the encoded picture.")
        report.SetHelpText("Read the measured properties and track losses of the local sample.")
        save.SetHelpText("Save the selected frame to a new local PNG file for inspection.")

        def selected():
            return result.converted if choice.GetSelection() else result.source

        def display(event=None):
            bitmap.show_bytes(selected())
            bitmap.SetName(choice.GetStringSelection() + " picture")

        def save_copy(event):
            save_picture_copy(host, dialog, choice.GetStringSelection(), selected())

        def inspect(event):
            from quill.apps.converter_studio import inspect_frames_in_studio

            inspect_frames_in_studio(host, dialog, source, result, choice.GetStringSelection())

        choice.Bind(wx.EVT_RADIOBOX, display)
        save.Bind(wx.EVT_BUTTON, save_copy)
        studio.Bind(wx.EVT_BUTTON, inspect)
        choice.SetSelection(1)
        display()
        for control in (choice, bitmap, report_label, report, save, safe, studio):
            layout.Add(control, 1 if control in (bitmap, report) else 0, wx.ALL | wx.EXPAND, 4)
        layout.Add(dialog.CreateButtonSizer(wx.OK), 0, wx.ALL | wx.EXPAND, 4)
        dialog.SetSizer(layout)
        dialog.SetSize(dialog.FromDIP((540, 610)))
        # Keep focus on the selected radio button when the shared modal opens.
        dialog._quill_keep_initial_focus = True
        choice.SetFocus()
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        host._show_modal_dialog(dialog, "Compare pictures")
