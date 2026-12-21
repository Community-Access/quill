"""Mix Locally: the multitrack mix made on this computer, with no account (#2200).

Opens from **Mix Locally...** in Multitrack Tracks, over the very same tracks and
settings that would be sent to Auphonic, and mixes them with ffmpeg
(:mod:`quill.core.audio.multitrack_mix`). It needs no Auphonic account, uploads
nothing, uses no credit and works with no network.

**Safe Mode does not block it.** Safe Mode turns off AI, the watch folder and
Quillin contributions; this is purely local work on files the person chose, with
no network and no third-party code, so there is nothing for it to protect
against and a person in Safe Mode is exactly who needs a mix that still works.

The window is honest about what it is: a read-only text says what the local mix
does, what it leaves out and that it is **not Auphonic's result**. A Save as
choice (WAV, FLAC or MP3), an option to also save each processed track on its
own, then **Mix Now**. The mix runs on the shared task manager; progress is
written to a read-only text and spoken at most every fifteen seconds; **Stop**
ends ffmpeg at once and leaves nothing behind. The result is saved beside the
source files under a name that does not exist yet (nothing is overwritten).

Access keys are unique within the window (GATE-14); Close carries none. Every
control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

import wx

from quill.core.audio import multitrack_mix as mix
from quill.core.audio.multitrack_mix_run import MixResult, run_mix
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

TITLE = "Mix Locally"
#: Progress is spoken at most this often; the status text still updates every time.
ANNOUNCE_EVERY_SECONDS = 15.0


class LocalMixDialog(wx.Dialog):
    """Says what a local mix does, runs it, and reports where the file went."""

    def __init__(
        self,
        parent: Any,
        job: mix.MixJob,
        ffmpeg: str,
        *,
        announce: Callable[[str], None],
        submit: Callable[..., Any] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(
            parent,
            title=TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.local_mix",
        )
        self._job = job
        self._ffmpeg = ffmpeg
        self._announce = announce
        self._submit = submit
        self._clock = clock
        self._running = False
        self._stop = threading.Event()
        self._last_said = -ANNOUNCE_EVERY_SECONDS
        self._result: MixResult | None = None

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&What this does on this computer:"), 0, wx.ALL, 8)
        self._about = wx.TextCtrl(
            self,
            value="\n".join(mix.what_it_does(job.plan)),
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 580, 230),
        )
        set_accessible_name(self._about, "What this does on this computer")
        self._about.SetHelpText(
            "In plain words: that this is a local mix made with ffmpeg and not Auphonic's "
            "result, every track in order with its settings, the loudness steps, and what "
            "a local mix leaves out or does differently. Nothing is sent anywhere and no "
            "credit is used. Read-only."
        )
        root.Add(self._about, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        root.Add(wx.StaticText(self, label="Save the mix &as:"), 0, wx.LEFT | wx.TOP, 8)
        self._format = wx.Choice(self, choices=[f.label for f in mix.OUTPUT_FORMATS])
        self._format.SetSelection(0)
        set_accessible_name(self._format, "Save the mix as")
        self._format.SetHelpText(
            "The kind of file the mix is saved as: WAV keeps everything, FLAC keeps "
            "everything in a smaller file, MP3 is the smallest. It is saved beside the "
            "first track, and an existing file is never replaced."
        )
        root.Add(self._format, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        self._tracks = wx.CheckBox(self, label="Also save each processed &track as its own WAV")
        self._tracks.SetHelpText(
            "Besides the mix, saves every track on its own after its own settings (gain, "
            "noise, compression and so on), still lined up with the others, so you can "
            "finish the edit in another editor. A ducking track is saved without its "
            "ducking, because that depends on the other tracks."
        )
        root.Add(self._tracks, 0, wx.ALL, 8)

        root.Add(wx.StaticText(self, label="Pro&gress:"), 0, wx.LEFT, 8)
        self._status = wx.TextCtrl(
            self,
            value="Ready. Nothing has been mixed yet.",
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 580, 80),
        )
        set_accessible_name(self._status, "Progress")
        self._status.SetHelpText(
            "Where the mix is: measuring loudness, mixing, saving tracks, then where the "
            "file was saved, or what went wrong. Read-only."
        )
        root.Add(self._status, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)

        row = wx.BoxSizer(wx.HORIZONTAL)
        self._go = wx.Button(self, label="&Mix Now")
        self._go.SetHelpText(
            "Mixes the tracks on this computer with the settings shown above. No upload, "
            "no account and no credit; it can take a little while for a long recording."
        )
        self._halt = wx.Button(self, label="&Stop")
        self._halt.SetHelpText(
            "Stops the mix at once. Nothing is saved from a stopped mix, and your own "
            "files are never changed."
        )
        self._halt.Enable(False)
        row.Add(self._go, 0, wx.RIGHT, 6)
        row.Add(self._halt, 0)
        root.Add(row, 0, wx.ALL, 8)
        # The window's way out: no access key (Enter and Escape already serve it).
        root.Add(self.CreateStdDialogButtonSizer(wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Close")
        close = self.FindWindow(wx.ID_CANCEL)
        if close is not None:
            close.SetHelpText("Closes this window. A mix already saved stays where it is.")
        self.SetSizerAndFit(root)

        self._go.Bind(wx.EVT_BUTTON, lambda _e: self.start())
        self._halt.Bind(wx.EVT_BUTTON, lambda _e: self.stop())
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_BUTTON, self._on_return, id=wx.ID_CANCEL)
        self._about.SetFocus()

    # -- the run -----------------------------------------------------------------------------

    def current_job(self) -> mix.MixJob:
        """The job with this window's choices applied."""
        fmt = mix.OUTPUT_FORMATS[max(0, int(self._format.GetSelection()))].key
        options = mix.MixOptions(format=fmt, export_tracks=bool(self._tracks.GetValue()))
        return mix.MixJob(self._job.plan, self._job.paths, options)

    def start(self) -> None:
        """Start the mix on the shared task manager (once at a time)."""
        if self._running:
            return
        job = self.current_job()
        problems = job.problems()
        if problems:
            self._status.SetValue("The mix cannot be made yet: " + " ".join(problems))
            self._announce(problems[0])
            return
        submit = self._submit
        if submit is None:
            from quill.ui.off_thread import shared_task_manager

            submit = shared_task_manager().submit
        self._running = True
        self._stop.clear()
        self._go.Enable(False)
        self._halt.Enable(True)
        self._status.SetValue("Starting the mix on this computer.")
        self._announce("Mixing on this computer.")
        ffmpeg, stop = self._ffmpeg, self._stop

        def work(**_task: Any) -> MixResult:
            progress = _task["progress_callback"]
            return run_mix(
                job,
                ffmpeg,
                on_progress=lambda text, fraction: progress((text, fraction)),
                is_cancelled=stop.is_set,
            )

        submit(
            "converter-local-mix",
            work,
            on_success=lambda _id, result: self.finished(result),
            on_failure=lambda _id, error: self.finished(
                MixResult(False, f"The mix could not be made: {error}")
            ),
            on_progress=lambda _id, payload: self.progress(*payload),
        )

    def progress(self, text: str, fraction: float) -> None:
        """A progress line, on the UI thread: always written, spoken every 15 seconds."""
        if not self or not self._running:
            return
        self._status.SetValue(f"{text} ({int(fraction * 100)} percent).")
        now = self._clock()
        if now - self._last_said >= ANNOUNCE_EVERY_SECONDS:
            self._last_said = now
            self._announce(text)

    def finished(self, result: MixResult) -> None:
        """The mix's end, on the UI thread (also called directly by tests)."""
        if not self:
            return
        self._running = False
        self._result = result
        self._go.Enable(True)
        self._halt.Enable(False)
        text = result.message
        if result.ok and result.notes:
            text += "\n" + "\n".join(result.notes)
        self._status.SetValue(text)
        self._announce(result.message)
        self._go.SetFocus()

    def stop(self) -> None:
        if not self._running:
            return
        self._stop.set()
        self._announce("Stopping the mix.")

    @property
    def result(self) -> MixResult | None:
        return self._result

    # -- leaving -----------------------------------------------------------------------------

    def _on_return(self, event: Any) -> None:
        if self._running:
            self.stop()  # stop first; the window closes on the next Close
            return
        event.Skip()

    def _on_close(self, event: Any) -> None:
        if self._running:
            self.stop()
            event.Veto()
            return
        event.Skip()


def run_local_mix(
    parent: Any,
    editor: Any,
    *,
    show_modal: Callable[[wx.Dialog, str], int] | None,
    refuse: Callable[[str], None],
    announce: Callable[[str], None],
    find_ffmpeg: Callable[[], str | None] | None = None,
    submit: Callable[..., Any] | None = None,
) -> None:
    """Check, then open Mix Locally over *editor*'s tracks (a ``TrackEditor``)."""
    problems = mix.local_problems(editor.plan())
    if problems:
        refuse(problems[0])
        return
    if find_ffmpeg is None:
        from quill.core.speech.ffmpeg import find_ffmpeg as _find

        find_ffmpeg = _find
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        refuse(
            "Quill Converter cannot find FFmpeg, which does the mixing. It is normally "
            "installed with the app; Help > Get FFmpeg puts it back."
        )
        return
    job = mix.MixJob(editor.plan(), tuple(editor.paths))
    dialog = LocalMixDialog(parent, job, ffmpeg, announce=announce, submit=submit)
    try:
        if show_modal is not None:
            show_modal(dialog, TITLE)  # dialog_button_contract: exempt
    finally:
        dialog.Destroy()
