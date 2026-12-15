"""File > Save recording, Save recording as and Save a copy, in QUILL Capture.

Capture finishes every take into its recordings folder under a name it makes
up. These commands make it *your* file (``quill.core.capture_save`` has the
formats and the plan; the shared converter does the writing):

* **Save recording as… (Ctrl+Shift+S, and F12 as Word's second key)** opens
  the standard Save As dialog. "Save as type" is the format *and* its quality:
  WAV 16 or 24-bit, FLAC, MP3 from 32 kbps for speech up to 320, M4A, Opus and
  Ogg Vorbis -- and for a take with a picture, MP4 as recorded. When the take
  has separate track files, one question follows: one mixed file, one file per
  track, or both. The folder, the format and that answer are remembered in
  capture-recording.json.
* **Save recording (Ctrl+S)** writes the take again where Save As last put it,
  or is Save As the first time.
* **Save a copy…** is Save As that leaves the take's own saved place alone.

A save runs in the background with its percentage in the status bar, and says
one sentence when it ends: "Saved interview.mp3, MP3 64 kbps, 12 minutes."

**Cancel save** (File menu, or Escape in the main window while saving) stops
the converter: the FFmpeg process is stopped and only the unfinished temporary
file it was writing is removed -- the shared runner writes to a temp file and
moves it into place only when it succeeds, so the take, a file being replaced
and any file already finished are never touched. "Save cancelled." is said
once and the take stays unsaved. Escape is Capture's only while a save runs,
and even then a playing rehearsal keeps it (Escape stops a rehearsal), as do
the controls that use it themselves (Filter apps clears its text).

Closing while saving asks "Capture is still saving interview.mp3. Stop the
save and close, or keep saving?" -- Keep saving is the default, for Enter and
Escape alike -- instead of refusing to close.

**Unsaved takes.** A finished take is unsaved until Save or Save As writes it.
Closing Capture, or pressing Record or Record again in the window, asks first:
Save, Don't Save or Cancel. Don't Save never deletes anything -- the take stays
in the recordings folder where Capture wrote it, and the question says so. A
rehearsal is never asked about, and neither is a take started by a global
shortcut: a question from a key pressed in another program would appear over
whatever that program is doing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import wx

from quill.core import close_prompt
from quill.core.capture_save import (
    DEFAULT_FORMAT,
    TRACK_CHOICES,
    SaveFormat,
    SavePlan,
    choice_from_settings,
    format_by_key,
    formats_for,
    outcome_sentence,
    plan_save,
    suggested_name,
    take_tracks,
    wildcard,
    with_extension,
)
from quill.core.reported_save import saved
from quill.core.storage import read_json, write_json_atomic
from quill.ui.dialog_contract import apply_modal_ids

__all__ = ["CaptureSaveAs"]

NOTHING_TO_SAVE = "There is no recording to save yet. Record a take first."
SAVE_CANCELLED = "Save cancelled."
NO_SAVE_RUNNING = "No save is running."
SAVE_ANSWER, DISCARD_ANSWER, CANCEL_ANSWER = "save", "discard", "cancel"


class CaptureSaveAs:
    """Mixed into CaptureFrame."""

    def _init_capture_save(self) -> None:
        #: The finished take has not been written by Save or Save As.
        self._take_unsaved = False
        #: How long the take is, from the recorder's own check (0 = unknown).
        self._take_seconds = 0.0
        #: Where Save puts this take: (recording, target, format key, tracks,
        #: the files that save wrote).
        self._saved_as: tuple[Path, Path, str, str, tuple[Path, ...]] | None = None
        #: Close Capture once the save the close question started has finished.
        self._close_after_save = False
        #: The running save's stop switch and file name; None when none runs.
        self._save_cancel: Any = None
        self._saving_name = ""
        #: Close Capture once a save stopped by the close question has stopped.
        self._close_after_cancel = False
        self._save_close_asking = False
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._save_escape)  # type: ignore[attr-defined]
        data = read_json(self._capture_recording_file, {})  # type: ignore[attr-defined]
        self._save_choice = choice_from_settings(data if isinstance(data, dict) else {})

    # -- the menu and the Recordings tab -----------------------------------------------

    def _save_rows(self) -> tuple[tuple[str, str, Any, Any], ...]:
        label = self._menu_label  # type: ignore[attr-defined]
        return (
            ("save", label("&Save recording", "capture.save"), self._save_recording, None),
            (
                "save_as",
                label("Save recording &as…", "capture.save_as"),
                self._save_recording_as,
                None,
            ),
            ("save_copy", "Save a &copy…", self._save_a_copy, None),
            # Escape in the main window too, while saving; not on the label,
            # where wx would make it a menu key that takes Escape everywhere.
            ("cancel_save", "Cancel sa&ve", self._cancel_save, None),
        )

    def _add_save_button(self, button: Any) -> None:
        # No access key (GATE-14): every letter of the name is taken on this tab
        # or by a menu; Ctrl+Shift+S reaches it from anywhere.
        self.save_as_btn = button(
            "Save recording as…",
            self._save_recording_as,
            "Save the last recording where you choose, in the format you choose: WAV, "
            "FLAC, MP3 from 32 kbps for speech to 320, M4A, Opus or Ogg Vorbis. "
            "Ctrl+Shift+S from anywhere; Ctrl+S saves it again.",
        )

    def _add_save_alias(self, items: dict[str, Any]) -> None:
        """F12, Word's Save As key, beside Ctrl+Shift+S (rule 5: free here, so an alias)."""
        item = items.get("save_as")
        if item is not None:
            entry = wx.AcceleratorEntry(wx.ACCEL_NORMAL, wx.WXK_F12, item.GetId())
            self.frame.SetAcceleratorTable(wx.AcceleratorTable([entry]))  # type: ignore[attr-defined]

    # -- the take ------------------------------------------------------------------------

    def _take_finished(self, result: Any) -> None:
        """A take was saved by Stop and save: it is new, and not yet saved by you."""
        self._saved_as = None
        self._take_seconds = float(getattr(result, "duration", 0.0) or 0.0)
        self._take_unsaved = self._saved_recording() is not None  # type: ignore[attr-defined]

    def _savable(self) -> Path | None:
        """The take Save would write, or None after saying why not."""
        if getattr(self, "_session", None) is not None:
            self._announce("Stop and save the recording before saving it as a file of your own.")  # type: ignore[attr-defined]
            return None
        if getattr(self, "_busy", False):
            self._announce("Capture is busy. Save when it has finished.")  # type: ignore[attr-defined]
            return None
        recording = self._saved_recording()  # type: ignore[attr-defined]
        if recording is None:
            self._announce(NOTHING_TO_SAVE)  # type: ignore[attr-defined]
            return None
        if not recording.is_file():
            self._set_message(f"The recording is no longer at {recording}.")  # type: ignore[attr-defined]
            return None
        return Path(recording)

    # -- the commands --------------------------------------------------------------------

    def _save_recording(self) -> bool:
        """Ctrl+S. True when a save started."""
        recording = self._savable()
        if recording is None:
            return False
        if self._saved_as is not None and self._saved_as[0] == recording:
            _recording, target, key, tracks, written = self._saved_as
            row = format_by_key(key)
            if row is not None:
                if all(path.is_file() for path in written) and not self._take_unsaved:
                    name = target.name if target in written else f"{target.stem} tracks"
                    self._announce(f"Already saved as {name}.")  # type: ignore[attr-defined]
                    return False
                return self._run_save(recording, target, row, tracks, copy=False)
        return self._save_recording_as()

    def _save_recording_as(self) -> bool:
        """Ctrl+Shift+S or F12. True when a save started."""
        return self._save_to_chosen(copy=False)

    def _save_a_copy(self) -> bool:
        return self._save_to_chosen(copy=True)

    def _save_to_chosen(self, *, copy: bool) -> bool:
        recording = self._savable()
        if recording is None:
            return False
        chosen = self._ask_save_target(recording, copy=copy)
        if chosen is None:
            return False
        target, row, tracks = chosen
        return self._run_save(recording, target, row, tracks, copy=copy)

    # -- asking --------------------------------------------------------------------------

    def _ask_save_target(
        self, recording: Path, *, copy: bool
    ) -> tuple[Path, SaveFormat, str] | None:
        rows = formats_for(recording.suffix.lower() == ".mp4")
        keys = [row.key for row in rows]
        remembered = self._save_choice.get("save_format", DEFAULT_FORMAT)
        if remembered not in keys:
            remembered = DEFAULT_FORMAT
        start = rows[keys.index(remembered)]
        folder = self._save_choice.get("save_folder") or str(recording.parent)
        if not Path(folder).is_dir():
            folder = str(recording.parent)
        title = "Save a copy of the recording" if copy else "Save recording as"
        dialog = wx.FileDialog(
            self.frame,  # type: ignore[attr-defined]
            title,
            defaultDir=folder,
            defaultFile=suggested_name(recording, start),
            wildcard=wildcard(rows),
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        )
        try:
            dialog.SetFilterIndex(keys.index(remembered))
            if self._show_modal_dialog(dialog, title) != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            index = dialog.GetFilterIndex()
            row = rows[index] if 0 <= index < len(rows) else start
            target = with_extension(Path(dialog.GetPath()), row)
        finally:
            dialog.Destroy()
        if target.resolve() == recording.resolve():
            self._announce(  # type: ignore[attr-defined]
                "That is the recording itself. Choose another name or folder."
            )
            return None
        tracks = "mix"
        has_mix, found = take_tracks(recording)
        if found and not has_mix:
            tracks = "tracks"  # recorded as tracks only: there is no mix to save
        elif found and not row.video:
            answer = self._ask_tracks(len(found))
            if answer is None:
                return None
            tracks = answer
        # The tracks answer is remembered only when it was asked for.
        asked = found and has_mix and not row.video
        remembered_tracks = tracks if asked else self._save_choice.get("save_tracks", "mix")
        self._remember_save_choice(target.parent, row.key, remembered_tracks)
        return target, row, tracks

    def _ask_tracks(self, count: int) -> str | None:
        """One mixed file, a file per track, or both; None when cancelled."""
        keys = [key for key, _label in TRACK_CHOICES]
        dialog = wx.SingleChoiceDialog(
            self.frame,  # type: ignore[attr-defined]
            f"This recording has {count} separate tracks. What do you want to save?",
            "Tracks",
            [label for _key, label in TRACK_CHOICES],
        )
        try:
            dialog.SetHelpText(
                "One mixed file is everything together. A file per track saves each "
                "track on its own, all the same length and starting together, so they "
                "line up in a multitrack editor. Both saves all of them."
            )
            remembered = self._save_choice.get("save_tracks", "mix")
            dialog.SetSelection(keys.index(remembered) if remembered in keys else 0)
            if self._show_modal_dialog(dialog, "Tracks") != wx.ID_OK:  # type: ignore[attr-defined]
                return None
            index = dialog.GetSelection()
            return keys[index] if 0 <= index < len(keys) else "mix"
        finally:
            dialog.Destroy()

    def _remember_save_choice(self, folder: Path, key: str, tracks: str) -> None:
        self._save_choice = {
            "save_folder": str(folder),
            "save_format": key,
            "save_tracks": tracks,
        }
        settings = self._capture_recording_settings()  # type: ignore[attr-defined]
        # A failed write is said by saved(); the save itself still goes ahead.
        saved(lambda: write_json_atomic(self._capture_recording_file, settings))  # type: ignore[attr-defined]

    # -- writing -------------------------------------------------------------------------

    def _run_save(
        self, recording: Path, target: Path, row: SaveFormat, tracks: str, *, copy: bool
    ) -> bool:
        plan = plan_save(
            recording,
            target,
            row,
            tracks=tracks,
            when=date.fromtimestamp(recording.stat().st_mtime),
        )
        seconds = self._take_seconds
        self._set_status(f"Saving {target.name}.")  # type: ignore[attr-defined]
        from quill.core.audio.convert import CancelToken

        cancel = self._save_cancel = CancelToken()
        self._saving_name = target.name

        def work(progress_callback: Any = None, **_kwargs: Any) -> SaveOutcome:
            return _write(plan, progress_callback, cancel)

        def ready(outcome: SaveOutcome) -> None:
            self._save_cancel, self._saving_name = None, ""
            if outcome.cancelled:
                self._save_was_cancelled(outcome)
                return
            done = outcome.plan
            if not copy:
                files = ((target,) if done.mixed else ()) + done.tracks
                self._saved_as = (recording, target, row.key, tracks, files)
                self._take_unsaved = False
            sentence = outcome_sentence(done, seconds, copy=copy)
            self.details.ChangeValue(f"{sentence}\nFolder: {target.parent}")  # type: ignore[attr-defined]
            self._announce(sentence)  # type: ignore[attr-defined]
            if self._close_after_save and not copy:
                self._close_after_save = False
                self._exit_requested = True
                wx.CallAfter(self.frame.Close)  # type: ignore[attr-defined]

        def progress(percent: Any) -> None:
            self._set_status(f"Saving {target.name}, {percent} percent.")  # type: ignore[attr-defined]

        def failed() -> None:
            self._save_cancel, self._saving_name = None, ""
            self._close_after_save = False  # stay open: the take is still unsaved
            if self._close_after_cancel:  # asked to stop and close: close anyway
                self._close_now()

        self._submit("Save", work, ready, progress=progress, failure=failed)  # type: ignore[attr-defined]
        return True

    # -- cancelling ----------------------------------------------------------------------

    def _cancel_save(self) -> bool:
        """File > Cancel save, or Escape while saving. True when a save was stopped."""
        if self._save_cancel is None:
            self._announce(NO_SAVE_RUNNING)  # type: ignore[attr-defined]
            return False
        self._save_cancel.cancel()
        # Said once, when the converter has stopped; only the status bar now.
        self._set_status(f"Cancelling the save of {self._saving_name}.")  # type: ignore[attr-defined]
        return True

    def _save_was_cancelled(self, outcome: SaveOutcome) -> None:
        self._close_after_save = False  # the take is still unsaved
        kept = ", ".join(path.name for path in outcome.kept)
        details = SAVE_CANCELLED + " Nothing half-written was left behind."
        if kept:
            details += f" Finished before you cancelled, and kept: {kept}."
        self.details.ChangeValue(details)  # type: ignore[attr-defined]
        self._announce(SAVE_CANCELLED)  # type: ignore[attr-defined]
        if self._close_after_cancel:
            self._close_now()

    def _close_now(self) -> None:
        self._close_after_cancel = False
        self._exit_requested = True  # no further question: the person chose to close
        wx.CallAfter(self.frame.Close)  # type: ignore[attr-defined]

    def _save_escape(self, event: Any) -> None:
        """Escape cancels a running save, unless a rehearsal is playing."""
        monitor = getattr(getattr(self, "_mix_rehearsal", None), "monitor", None)
        rehearsing = bool(getattr(monitor, "active", False))
        if (
            self._save_cancel is not None
            and event.GetKeyCode() == wx.WXK_ESCAPE
            and not event.HasAnyModifiers()
            and not rehearsing
        ):
            self._cancel_save()
            return
        event.Skip()

    def _saving_now(self) -> bool:
        return self._save_cancel is not None

    def _ask_close_while_saving(self) -> None:
        """Deferred from EVT_CLOSE: stop the save and close, or keep saving."""
        if self._save_close_asking or self._save_cancel is None:
            return
        self._save_close_asking = True
        try:
            dialog = wx.MessageDialog(
                self.frame,  # type: ignore[attr-defined]
                f"Capture is still saving {self._saving_name}. Stop the save and close, "
                "or keep saving?",
                "Still saving",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            try:
                dialog.SetYesNoLabels("&Stop the save and close", "&Keep saving")
                apply_modal_ids(dialog, affirmative_id=wx.ID_NO, escape_id=wx.ID_NO)
                answer = self._show_modal_dialog(dialog, "Still saving")  # type: ignore[attr-defined]
            finally:
                dialog.Destroy()
        finally:
            self._save_close_asking = False
        if answer not in (wx.YES, wx.ID_YES):
            return  # keep saving
        if self._save_cancel is None:  # it finished while the question was open
            self._close_now()
            return
        self._close_after_cancel = True
        self._save_cancel.cancel()

    # -- asking before a take could be lost track of -------------------------------------

    def _ask_unsaved(self, action: str) -> str:
        """Save, Don't Save or Cancel, about the unsaved take; Cancel is the default."""
        recording = self._saved_recording()  # type: ignore[attr-defined]
        where = recording.parent if recording is not None else ""
        dialog = wx.MessageDialog(
            self.frame,  # type: ignore[attr-defined]
            f"Save this recording before {action}?",
            "Unsaved recording",
            wx.YES_NO | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_QUESTION,
        )
        try:
            dialog.SetExtendedMessage(
                "Don't Save deletes nothing. The recording stays where Capture "
                f"recorded it, in {where}."
            )
            if close_prompt.can_relabel_buttons():
                dialog.SetYesNoCancelLabels(
                    close_prompt.SAVE_LABEL, close_prompt.DISCARD_LABEL, close_prompt.CANCEL_LABEL
                )
            apply_modal_ids(dialog, affirmative_id=wx.ID_YES, escape_id=wx.ID_CANCEL)
            answer = self._show_modal_dialog(dialog, "Unsaved recording")  # type: ignore[attr-defined]
        finally:
            dialog.Destroy()
        return {
            wx.YES: SAVE_ANSWER,
            wx.ID_YES: SAVE_ANSWER,
            wx.NO: DISCARD_ANSWER,
            wx.ID_NO: DISCARD_ANSWER,
        }.get(answer, CANCEL_ANSWER)

    def _unsaved_take(self) -> bool:
        return self._take_unsaved and self._saved_recording() is not None  # type: ignore[attr-defined]

    def _record_from_window(self) -> None:
        """Record and Record again: ask about an unsaved take, then start."""
        if self._unsaved_take():
            answer = self._ask_unsaved("recording another")
            if answer == CANCEL_ANSWER:
                return
            if answer == SAVE_ANSWER:
                # Saved, not started: a save can take a while, and a recording
                # that began on its own after it would be a surprise.
                if self._save_recording():
                    return
                if self._take_unsaved:
                    return  # Save As was cancelled: stay put
            else:
                self._take_unsaved = False
        self._start()  # type: ignore[attr-defined]

    def _unsaved_close_confirm(self) -> str | None:
        """Closing with an unsaved take: "exit", or None to stay open."""
        if not self._unsaved_take():
            return "exit"
        answer = self._ask_unsaved("closing QUILL Capture")
        if answer == DISCARD_ANSWER:
            return "exit"
        if answer == SAVE_ANSWER:
            # Set before the save starts, so a save that ends at once still
            # closes; cleared when it fails or never starts.
            self._close_after_save = True
            if not self._save_recording():
                self._close_after_save = False
        return None


@dataclass(frozen=True)
class SaveOutcome:
    """What a save came to: the plan, whether it was stopped, what was finished."""

    plan: SavePlan
    cancelled: bool = False
    #: Files that were finished before a cancel; they are kept.
    kept: tuple[Path, ...] = ()


def _write(plan: SavePlan, progress_callback: Any = None, cancel: Any = None) -> SaveOutcome:
    """Run the plan through the shared converter; raise with the reason on failure.

    *cancel* is the converter's ``CancelToken``: once set, a job not yet started
    is skipped and the running one's FFmpeg is stopped and its temporary file
    removed (``convert_runner``); nothing else is deleted.
    """
    from quill.core.audio.convert import run_conversion_batch
    from quill.core.speech.ffmpeg import find_ffmpeg

    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        raise RuntimeError("FFmpeg was not found, so nothing was saved.")
    total = len(plan.jobs)
    shares: dict[Path, float] = {}
    said = [-1]

    def file_progress(job: Any, fraction: float) -> None:
        shares[job.dest] = max(0.0, min(1.0, fraction))
        percent = int(sum(shares.values()) / max(1, total) * 100) // 10 * 10
        if progress_callback is not None and percent != said[0]:
            said[0] = percent
            progress_callback(percent)

    result = run_conversion_batch(
        ffmpeg, plan.jobs, workers=min(total, 4), on_file_progress=file_progress, cancel=cancel
    )
    if result.cancelled:
        kept = tuple(r.job.dest for r in result.results if r.ok and not r.skipped)
        return SaveOutcome(plan, cancelled=True, kept=kept)
    failed = result.failed
    if failed:
        first = failed[0]
        more = f" {len(failed) - 1} more could not be saved either." if len(failed) > 1 else ""
        raise RuntimeError(f"{first.job.dest.name}: {first.error}.{more}")
    return SaveOutcome(plan)
