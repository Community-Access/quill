"""Audition with Auphonic: its own consent, the run, and the player.

An audition is **a separate, billable production** of the first three minutes
of every track (:mod:`quill.core.publish.auphonic_audition`). Three steps, each
in its own window or phase, none of them silent:

1. **Audition with Auphonic?** -- the audition's own consent. It says it is
   separate from the full production, names the credit it uses and every track
   in order, and the default button is Cancel. It is asked every time: the
   consent given for a full production never covers an audition.
2. **Auphonic Audition** -- the run. The samples are cut on this computer first
   (all or nothing), then uploaded, processed and downloaded; a read-only status
   says where it is, and Stop gives up before the production starts or waits no
   longer after it has. Progress is announced at most every fifteen seconds.
3. **The same window** -- once the WAV is back, Play, Pause, Back, Forward and
   Stop play it through the family's shared audio engine (the one the Media
   Player uses); Back and Forward move ten seconds. Where no engine can start,
   Play and Stop fall back to the system's sound player and Pause, Back and
   Forward are dimmed, and the status says so. Return to Settings closes the window. Closing
   deletes the temporary WAV. Returning to the settings does **not** send the
   full production: that is the ordinary Review and its own confirmation, which
   asks again and uses credit again.

Access keys are unique within each window (GATE-14); Cancel and Return carry
none. Every control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

import shutil
import tempfile
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.audio.convert import CancelToken
from quill.core.publish import auphonic_audition as audition_core
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices, problem
from quill.core.publish.auphonic_run import SAVED, Outcome
from quill.ui.accessible_names import set_accessible_name
from quill.ui.audio.audio_engine import create_engine
from quill.ui.converter_auphonic_actions import start_audition
from quill.ui.converter_auphonic_consent_dialog import consent
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

CONSENT_TITLE = "Audition with Auphonic?"
AUDITION_TITLE = "Auphonic Audition"
#: Progress is spoken at most this often; the status text still updates every time.
ANNOUNCE_EVERY_SECONDS = 15.0


def play_wav(path: Path) -> None:
    """Play *path* with the system sound player (the Converter's own preview path)."""
    import winsound

    winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)


def stop_wav() -> None:
    """Stop whatever :func:`play_wav` started."""
    import winsound

    winsound.PlaySound(None, 0)


class AuphonicAuditionDialog(wx.Dialog):
    """Runs the audition, then plays its result. See the module docstring."""

    def __init__(
        self,
        parent: Any,
        *,
        choices: AuphonicChoices,
        files: list[Path],
        token: str,
        ffmpeg: str,
        announce: Callable[[str], None],
        start: Callable[..., None] = start_audition,
        play: Callable[[Path], None] = play_wav,
        stop_playing: Callable[[], None] = stop_wav,
        clock: Callable[[], float] = time.monotonic,
        out_dir: Path | None = None,
        engine_factory: Callable[..., Any] = create_engine,
    ) -> None:
        super().__init__(
            parent,
            title=AUDITION_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_audition",
        )
        self._choices = choices
        self._files = files
        self._token = token
        self._ffmpeg = ffmpeg
        self._announce = announce
        self._start = start
        self._play = play
        self._stop_playing = stop_playing
        self._clock = clock
        self._owns_dir = out_dir is None
        self._out_dir = out_dir or Path(tempfile.mkdtemp(prefix="quill-auphonic-audition-out-"))
        self._cancel = CancelToken()
        self._running = False
        self._playing = False
        self._paused = False
        self._engine: Any = None
        self._engine_factory = engine_factory
        self._wav: Path | None = None
        self._last_said = -ANNOUNCE_EVERY_SECONDS
        self._outcome: Outcome | None = None

        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Status:"), 0, wx.ALL, 8)
        self._status = wx.TextCtrl(
            self,
            value="Preparing the samples on this computer.",
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self, 520, 150),
        )
        set_accessible_name(self._status, "Status")
        self._status.SetHelpText(
            "Where the audition is: preparing the samples, uploading, processing, "
            "downloading, then ready to play, or what went wrong. Read-only."
        )
        root.Add(self._status, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._play_btn = wx.Button(self, label="&Play")
        self._play_btn.SetHelpText(
            "Plays the audition's processed sound from the start. Available once it has "
            "come back from Auphonic."
        )
        self._stop_btn = wx.Button(self, label="S&top")
        self._stop_btn.SetHelpText(
            "While the audition is running, gives up on it (a production already started "
            "at Auphonic keeps going there and still uses credit). Once it is ready, stops "
            "the sound."
        )
        self._pause_btn = wx.Button(self, label="Pa&use")
        self._pause_btn.SetHelpText(
            "Pauses the audition where it is. Play carries on from the same place."
        )
        self._back_btn = wx.Button(self, label="&Back 10 Seconds")
        self._back_btn.SetHelpText(
            "Moves the audition ten seconds earlier, or to its start. The new place is spoken."
        )
        self._forward_btn = wx.Button(self, label="&Forward 10 Seconds")
        self._forward_btn.SetHelpText(
            "Moves the audition ten seconds later, or to its end. The new place is spoken."
        )
        row.Add(self._play_btn, 0, wx.RIGHT, 6)
        row.Add(self._pause_btn, 0, wx.RIGHT, 6)
        row.Add(self._back_btn, 0, wx.RIGHT, 6)
        row.Add(self._forward_btn, 0, wx.RIGHT, 6)
        row.Add(self._stop_btn, 0)
        root.Add(row, 0, wx.ALL, 8)
        # The window's way out: no access key (Enter and Escape already serve it).
        root.Add(self.CreateStdDialogButtonSizer(wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
        apply_modal_ids(self, cancel_id=wx.ID_CANCEL, cancel_label="Return to Settings")
        back = self.FindWindow(wx.ID_CANCEL)
        if back is not None:
            back.SetHelpText(
                "Closes the audition and returns to the settings. The temporary sound is "
                "deleted. It does not send the full production."
            )
        self.SetSizerAndFit(root)
        self._play_btn.Bind(wx.EVT_BUTTON, lambda _e: self.play())
        self._stop_btn.Bind(wx.EVT_BUTTON, lambda _e: self.stop())
        self._pause_btn.Bind(wx.EVT_BUTTON, lambda _e: self.pause())
        self._back_btn.Bind(wx.EVT_BUTTON, lambda _e: self.seek(-audition_core.SEEK_STEP_MS))
        self._forward_btn.Bind(wx.EVT_BUTTON, lambda _e: self.seek(audition_core.SEEK_STEP_MS))
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_BUTTON, self._on_return, id=wx.ID_CANCEL)
        for button in (self._play_btn, self._pause_btn, self._back_btn, self._forward_btn):
            button.Enable(False)
        self._status.SetFocus()

    # -- the run -----------------------------------------------------------------------------

    def begin(self) -> None:
        """Start the audition on a worker thread (once)."""
        if self._running or self._outcome is not None:
            return
        self._running = True
        self._announce("Preparing the audition.")
        self._start(
            self._token,
            self._choices,
            self._files,
            self._out_dir,
            self._ffmpeg,
            on_progress=self.progress,
            deliver=self.finished,
            is_cancelled=self._cancel.is_cancelled,
        )

    def progress(self, text: str, fraction: float) -> None:
        """A progress line, on the UI thread: always written, spoken every 15 seconds."""
        if not self or not self._running:
            return
        self._status.SetValue(f"{text} ({int(fraction * 100)} percent of the audition).")
        now = self._clock()
        if now - self._last_said >= ANNOUNCE_EVERY_SECONDS:
            self._last_said = now
            self._announce(text)

    def finished(self, outcome: Outcome) -> None:
        """The audition's end, on the UI thread (also called directly by tests)."""
        if not self:
            self._cleanup()
            return
        self._running = False
        self._outcome = outcome
        self._status.SetValue(outcome.message)
        wav = next((p for p in outcome.files if p.suffix.lower() == ".wav"), None)
        if outcome.state == SAVED and wav is not None:
            self._wav = wav
            self._play_btn.Enable(True)
            self._open_engine(wav)
            self._announce("The audition is ready. Press Play to hear it.")
            self._play_btn.SetFocus()
        else:
            self._announce(f"The audition did not finish. {outcome.message}")

    # -- playing -----------------------------------------------------------------------------

    def _open_engine(self, wav: Path) -> None:
        """Load the result into the shared audio engine, when one can start.

        Without one the window keeps the old Play and Stop and dims the rest,
        and says so, rather than showing buttons that do nothing.
        """
        try:
            engine = self._engine_factory(
                self,
                on_loaded=lambda _ms: None,
                on_finished=self._on_play_finished,
                on_error=lambda text: self._announce(f"Could not play the audition: {text}"),
            )
            if engine is not None and not engine.load(str(wav)):
                engine.close()
                engine = None
        except Exception:  # noqa: BLE001 - no media backend; the fallback still plays
            engine = None
        self._engine = engine
        for button in (self._pause_btn, self._back_btn, self._forward_btn):
            button.Enable(engine is not None)
        if engine is None:
            self._status.SetValue(
                self._status.GetValue()
                + " Pause and seek are not available: no audio engine could start."
            )

    def _on_play_finished(self) -> None:
        self._playing = self._paused = False
        if self:
            self._announce("The audition has finished.")

    def play(self) -> None:
        """Play from the start, or carry on from where Pause left it."""
        if self._wav is None:
            return
        if self._engine is not None:
            try:
                self._engine.play()
            except Exception as error:  # noqa: BLE001 - the backend failed under us
                self._announce(f"Could not play the audition: {error}")
                return
            self._playing, self._paused = True, False
            return
        try:
            self._play(self._wav)
        except Exception as error:  # noqa: BLE001 - no sound device, or not Windows
            self._announce(f"Could not play the audition: {error}")
            return
        self._playing = True

    def pause(self) -> None:
        """Hold the audition where it is; Play carries on."""
        if self._engine is None or not self._playing:
            return
        self._engine.pause()
        self._playing, self._paused = False, True
        self._announce(self._place("Paused at"))

    def seek(self, delta_ms: int) -> None:
        """Move the playhead by *delta_ms* (negative is earlier), staying paused or playing."""
        if self._engine is None:
            return
        length = int(self._engine.length_ms() or 0)
        target = audition_core.seek_target(int(self._engine.position_ms()), length, delta_ms)
        self._engine.seek(target)
        self._announce(self._place("At", target, length))

    def _place(self, lead: str, position: int | None = None, length: int | None = None) -> str:
        if position is None:
            position = int(self._engine.position_ms())
        if length is None:
            length = int(self._engine.length_ms() or 0)
        words = f"{lead} {audition_core.clock_words(position)}"
        return f"{words} of {audition_core.clock_words(length)}." if length > 0 else f"{words}."

    def stop(self) -> None:
        """Give up while running; stop the sound once it is ready."""
        if self._running:
            self._cancel.cancel()
            self._announce(
                "Stopping the audition. A production already started at Auphonic keeps going there."
            )
            return
        if self._playing or self._paused:
            if self._engine is not None:
                self._engine.stop()
            else:
                self._stop_playing()
            self._playing = self._paused = False
            self._announce("Stopped.")

    # -- leaving -----------------------------------------------------------------------------

    def _on_return(self, event: Any) -> None:
        if self._running:
            self.stop()  # give up first; the window closes once the run has ended
            return
        event.Skip()

    def _on_close(self, event: Any) -> None:
        if self._running:
            self.stop()
            event.Veto()
            return
        event.Skip()

    def _cleanup(self) -> None:
        """Stop the sound and delete the temporary result (never the person's files)."""
        engine, self._engine = self._engine, None
        if engine is not None:
            try:
                engine.stop()
                engine.close()
            except Exception:  # noqa: BLE001 - nothing to stop
                pass
        elif self._playing:
            try:
                self._stop_playing()
            except Exception:  # noqa: BLE001 - nothing to stop
                pass
        self._playing = self._paused = False
        if self._owns_dir:
            shutil.rmtree(self._out_dir, ignore_errors=True)

    def Destroy(self) -> bool:  # noqa: N802 - wx naming
        self._cleanup()
        return bool(super().Destroy())

    @property
    def outcome(self) -> Outcome | None:
        return self._outcome


def audition(
    parent: Any,
    *,
    choices: AuphonicChoices,
    files: list[Path],
    token: str,
    account: str,
    show_modal: Callable[[wx.Dialog, str], int] | None,
    refuse: Callable[[str], None],
    announce: Callable[[str], None],
    find_ffmpeg: Callable[[], str | None] | None = None,
    start: Callable[..., None] = start_audition,
) -> None:
    """Check, ask (consent, default Cancel), then run and play an audition."""
    if not token:
        refuse("Type or paste your Auphonic API token first.")
        return
    if not files:
        refuse("There is no file to audition.")
        return
    if reason := problem(choices, files):
        refuse(reason)
        return
    if find_ffmpeg is None:
        from quill.core.speech.ffmpeg import find_ffmpeg as _find

        find_ffmpeg = _find
    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        refuse(
            "Quill Converter cannot find FFmpeg, which cuts the three-minute samples. It is "
            "normally installed with the app; Help > Get FFmpeg puts it back."
        )
        return
    multitrack = choices.mode == MULTITRACK
    names = choices.tracks.ids if multitrack and choices.tracks is not None else []
    text = audition_core.consent_text(choices, files, [], account=account, names=names)
    if not consent(
        parent,
        show_modal,
        title=CONSENT_TITLE,
        text=text,
        ok_label="Upload Samples and Audition",
        ok_help="Prepares the samples, uploads them to Auphonic and uses credit now.",
        cancel_help="Sends nothing and goes back to the settings.",
        name="converter.auphonic_audition_consent",
        body_help=(
            "Everything this audition does, read-only: it is a separate production that "
            "uses credit, the tracks it samples in order, and what comes back. Nothing has "
            "been uploaded yet."
        ),
    ):
        announce("Nothing was sent to Auphonic.")
        return
    dialog = AuphonicAuditionDialog(
        parent,
        choices=choices,
        files=files,
        token=token,
        ffmpeg=ffmpeg,
        announce=announce,
        start=start,
    )
    try:
        dialog.begin()
        if show_modal is not None:
            show_modal(dialog, AUDITION_TITLE)  # dialog_button_contract: exempt
    finally:
        dialog.Destroy()
