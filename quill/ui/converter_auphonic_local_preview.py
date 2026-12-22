"""Play or stop a short local-only selected-track sample in the Auphonic editor."""

from __future__ import annotations

import shutil
import tempfile
import threading
from pathlib import Path

import wx

from quill.core.audio.multitrack_preview import EXPLANATION, PREVIEW_SECONDS, render_selection
from quill.core.speech.ffmpeg import find_ffmpeg
from quill.ui.accessible_names import set_accessible_name
from quill.ui.converter_auphonic_audition_dialog import play_wav, stop_wav
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

TITLE = "Preview Selected Tracks"


class _Cancellation:
    def __init__(self):
        self.event = threading.Event()

    def is_cancelled(self):
        return self.event.is_set()


class LocalTrackPreview(wx.Dialog):
    def __init__(self, parent, ffmpeg, paths, tracks, announce, *, submit=None):
        super().__init__(parent, title=TITLE, name="converter.auphonic_local_preview")
        self._ffmpeg, self._paths, self._tracks = ffmpeg, paths, tracks
        self._announce = announce
        self._submit = submit
        self._folder = None
        self._cancel = None
        self._closed = False
        self._timer = None
        self._playing = False
        root = wx.BoxSizer(wx.VERTICAL)
        # The label is built first: on wxMSW it is what names the text box.
        root.Add(wx.StaticText(self, label="&Details:"), 0, wx.ALL, 8)
        self._details = wx.TextCtrl(
            self,
            value=EXPLANATION + "\n\nTracks: " + ", ".join(t.track_id for t in tracks),
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 500, 160),
        )
        set_accessible_name(self._details, "Details")
        self._details.SetHelpText("Read what this local sample can and cannot represent.")
        root.Add(self._details, 1, wx.EXPAND | wx.ALL, 8)
        self._play = wx.Button(self, label="&Play")
        self._play.SetHelpText(
            "Prepare and play up to fifteen seconds of the selected tracks only."
        )
        self._stop = wx.Button(self, label="&Stop")
        self._stop.SetHelpText("Cancel the sample or stop sound. No media is saved.")
        self._stop.Disable()
        root.Add(self._play, 0, wx.ALL, 8)
        root.Add(self._stop, 0, wx.ALL, 8)
        root.Add(self.CreateStdDialogButtonSizer(wx.CANCEL), 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        self.FindWindow(wx.ID_CANCEL).SetHelpText(
            "Stop the preview and return to the track selection."
        )
        self.SetSizerAndFit(root)
        self._play.Bind(wx.EVT_BUTTON, lambda _event: self.start())
        self._stop.Bind(wx.EVT_BUTTON, lambda _event: self.stop())
        self.Bind(wx.EVT_CLOSE, self._close)
        self.Bind(wx.EVT_BUTTON, self._close, id=wx.ID_CANCEL)
        self._details.SetFocus()

    def start(self):
        if self._cancel is not None:
            return
        self._folder = Path(tempfile.mkdtemp(prefix="quill-track-preview-"))
        output = self._folder / "sample.wav"
        cancel = self._cancel = _Cancellation()
        folder = self._folder
        self._play.Disable()
        self._stop.Enable()
        self._announce("Preparing the local preview.")

        submit = self._submit
        if submit is None:
            from quill.ui.off_thread import shared_task_manager

            submit = shared_task_manager().submit
        ffmpeg, paths, tracks = self._ffmpeg, self._paths, self._tracks

        def work(**_task):
            try:
                return render_selection(ffmpeg, paths, tracks, output, cancel=cancel)
            finally:
                if cancel.is_cancelled():
                    shutil.rmtree(folder, ignore_errors=True)

        submit(
            "converter-auphonic-local-preview",
            work,
            on_success=lambda _id, notes: self._ready(cancel, output, notes, ""),
            on_failure=lambda _id, error: self._ready(cancel, output, [], str(error)),
        )

    def _ready(self, cancel, output, notes, error):
        if not self or self._closed or cancel is not self._cancel:
            shutil.rmtree(output.parent, ignore_errors=True)
            return
        if error or cancel.is_cancelled():
            stopped = cancel.is_cancelled()
            self.stop()
            shutil.rmtree(output.parent, ignore_errors=True)
            if error and not stopped:
                self._announce(error)
            return
        self._details.SetValue(self._details.GetValue() + "\n" + "\n".join(notes))
        try:
            play_wav(output)
        except Exception:
            self.stop()
            shutil.rmtree(output.parent, ignore_errors=True)
            self._announce("Could not play the local preview.")
            return
        self._playing = True
        self._announce("Playing the local preview.")
        self._timer = wx.CallLater((PREVIEW_SECONDS + 1) * 1000, self.stop)

    def stop(self):
        if self._timer is not None:
            self._timer.Stop()
            self._timer = None
        if self._cancel is not None:
            self._cancel.event.set()
        if self._playing:
            stop_wav()
            shutil.rmtree(self._folder, ignore_errors=True)
        self._playing = False
        self._cancel = None
        self._play.Enable()
        self._stop.Disable()

    def _close(self, event):
        self._closed = True
        self.stop()
        self.EndModal(wx.ID_CANCEL)


def open_preview(parent, editor, selected, *, show_modal, announce, refuse, submit=None):
    if not selected:
        refuse("Choose one or more tracks to preview.")
        return
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        refuse("A local preview needs FFmpeg.")
        return
    dialog = LocalTrackPreview(
        parent,
        ffmpeg,
        tuple(editor.paths[i] for i in selected),
        tuple(editor.plans[i] for i in selected),
        announce,
        submit=submit,
    )
    try:
        if show_modal is not None:
            show_modal(dialog, TITLE)
    finally:
        dialog._closed = True
        dialog.stop()
        dialog.Destroy()
