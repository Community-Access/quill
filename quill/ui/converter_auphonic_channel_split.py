"""The explicit local channel-split and optional Add to Mix workflow."""

from __future__ import annotations

import threading
from pathlib import Path

import wx

from quill.core.audio.multitrack_split import split_channels
from quill.core.speech.ffmpeg import find_ffmpeg
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

TITLE = "Split Selected Track Channels"


class _Cancellation:
    def __init__(self):
        self.event = threading.Event()

    def is_cancelled(self):
        return self.event.is_set()


class ChannelSplitDialog(wx.Dialog):
    def __init__(self, parent, ffmpeg, source, announce, *, submit=None):
        super().__init__(parent, title=TITLE, name="converter.auphonic_channel_split")
        self._ffmpeg, self._source, self._announce = ffmpeg, source, announce
        self._submit = submit
        self._cancel = None
        self._closed = False
        self.files: tuple[Path, ...] = ()
        root = wx.BoxSizer(wx.VERTICAL)
        # The label is built first: on wxMSW it is what names the text box.
        root.Add(wx.StaticText(self, label="&Instructions and result:"), 0, wx.ALL, 8)
        self._status = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 560, 170),
            value=f"Source: {source.name}\nSplit each channel in a single multichannel audio "
            "stream into its own mono WAV. One new folder beside the source is created; "
            "nothing is overwritten. Multiple audio streams are not supported. "
            "Nothing goes to Auphonic. You can add the new files to the mix after splitting; "
            "the source stays in the mix until you remove it.",
        )
        set_accessible_name(self._status, "Instructions and result")
        self._status.SetHelpText(
            "Explains the local file operation and reads its status. Read only."
        )
        root.Add(self._status, 1, wx.EXPAND | wx.ALL, 8)
        self._split = wx.Button(self, label="&Split Channels")
        self._split.SetHelpText(
            "Split every channel of the chosen file and save new local mono WAVs."
        )
        self._stop = wx.Button(self, label="S&top")
        self._stop.SetHelpText("Stop splitting and remove unfinished output files.")
        self._stop.Disable()
        self._add = wx.Button(self, label="&Add Files to Mix")
        self._add.SetHelpText(
            "Add the finished mono files as separate tracks. Keep the source untouched."
        )
        self._add.Disable()
        for button in (self._split, self._stop, self._add):
            root.Add(button, 0, wx.ALL, 8)
        root.Add(self.CreateStdDialogButtonSizer(wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.FindWindow(wx.ID_CANCEL).SetHelpText(
            "Close without adding files. Finished WAVs stay saved."
        )
        self.SetSizerAndFit(root)
        self._status.SetFocus()
        self._split.Bind(wx.EVT_BUTTON, lambda _e: self.begin())
        self._stop.Bind(wx.EVT_BUTTON, lambda _e: self.stop())
        self._add.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_OK))
        self.Bind(wx.EVT_CLOSE, self.close)
        self.Bind(wx.EVT_BUTTON, self.close, id=wx.ID_CANCEL)

    def begin(self):
        if self._cancel is not None or self.files:
            return
        cancel = self._cancel = _Cancellation()
        self._split.Disable()
        self._stop.Enable()
        self._announce("Inspecting the selected track's channels.")

        submit = self._submit
        if submit is None:
            from quill.ui.off_thread import shared_task_manager

            submit = shared_task_manager().submit
        ffmpeg, source = self._ffmpeg, self._source

        def work(**task):
            return split_channels(
                ffmpeg, source, cancel=cancel, on_progress=task["progress_callback"]
            )

        submit(
            "converter-auphonic-channel-split",
            work,
            on_success=lambda _id, files: self.ready(cancel, files, ""),
            on_failure=lambda _id, error: self.ready(cancel, (), str(error)),
            on_progress=lambda _id, words: self.progress(cancel, words),
        )

    def progress(self, cancel, words):
        if self and not self._closed and cancel is self._cancel:
            # Do not replace text under the keyboard focus; announce status once.
            self._announce(words)

    def ready(self, cancel, files, error):
        if not self or self._closed or cancel is not self._cancel:
            return
        self._cancel = None
        self._stop.Disable()
        if error:
            self._status.SetValue(error)
            self._announce(error)
            self._split.Enable()
            return
        self.files = files
        self._status.SetValue(
            f"Saved {len(files)} mono tracks in {files[0].parent}. "
            "Choose Add Files to Mix to keep all channels as separate tracks."
        )
        self._announce(f"Saved {len(files)} mono tracks.")
        self._add.Enable()
        self._add.SetFocus()

    def stop(self):
        if self._cancel is not None:
            self._cancel.event.set()
            self._stop.Disable()
            self._announce("Stopping the channel split.")

    def close(self, event):
        self._closed = True
        self.stop()
        self.EndModal(wx.ID_CANCEL)


def open_channel_split(parent, editor, selected, *, show_modal, announce, refuse, submit=None):
    if len(selected) != 1:
        refuse("Choose exactly one multichannel source track to split.")
        return []
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        refuse("Splitting channels locally needs FFmpeg.")
        return []
    dialog = ChannelSplitDialog(parent, ffmpeg, editor.paths[selected[0]], announce, submit=submit)
    try:
        return list(dialog.files) if show_modal and show_modal(dialog, TITLE) == wx.ID_OK else []
    finally:
        dialog._closed = True
        dialog.stop()
        dialog.Destroy()
