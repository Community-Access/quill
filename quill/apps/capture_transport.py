"""Recording transport for QUILL Capture's native frame."""

from __future__ import annotations

import os
import shutil
from dataclasses import replace
from pathlib import Path
from tempfile import mkdtemp

import wx

from quill.core.quick_capture import CAPTURE_MODES, build_plan


class CaptureTransport:
    def _submit(self, name, worker, callback, *, progress=None, failure=None):
        self._busy = True
        # Named for the tray and status bar ("Saving"); a new action clears
        # the last failure they show as Error.
        self._busy_task, self._last_failure = name, ""
        self._enable_controls()

        def ready(_task, result):
            self._busy = False
            callback(result)
            self._enable_controls()
            if self._pending_stop and self._session:
                reason, self._pending_stop = self._pending_stop, ""
                self._auto_stop(reason)

        def failed(_task, error):
            self._busy = False
            self._last_failure = f"{name} failed. {error}"
            self._enable_controls()
            self._set_message(self._last_failure)
            if failure is not None:
                failure()
            if not self._session:
                self._pending_stop = ""
                if self._record_starting:
                    self._release_capture_stop()
                self._record_starting = False

        self._task_manager.submit(
            name,
            worker,
            on_success=ready,
            on_failure=failed,
            on_progress=(lambda _task, payload: progress(payload)) if progress else None,
        )

    def _check(self):
        if (mix := getattr(self, "_mix_rehearsal", None)) and not mix.before_take():
            return
        self._checked_request = None
        request = self._request()

        def work(**_kwargs):
            from quill.platform.windows.quick_capture import QuickCaptureSession

            return QuickCaptureSession(request).check()

        def ready(result):
            message, okay = result
            if okay and self._request() == request:
                self._checked_request = request
            self._set_message(message)
            # The result is spoken; focus stays on What to Record, on its summary.
            self._focus_if_active(self.summary)

        self._submit("Check recording", work, ready)

    def _start(self, rehearsal=False):
        if (mix := getattr(self, "_mix_rehearsal", None)) and not mix.before_take():
            return
        request = self._request()
        if rehearsal and self._last_rehearsal:
            self._set_message("Discard the previous rehearsal before starting another.")
            return
        try:
            build_plan(request, recorder_pid=os.getpid())
        except ValueError as error:
            self._set_message(str(error))
            return

        def work(**_kwargs):
            from quill.platform.windows.quick_capture import QuickCaptureSession

            folder = None
            session_request = request
            if rehearsal:
                self._rehearsal_folder.mkdir(parents=True, exist_ok=True)
                folder = Path(mkdtemp(prefix="rehearsal-", dir=self._rehearsal_folder))
                session_request = replace(request, folder=folder)
            try:
                session = QuickCaptureSession(session_request)
                session.start(
                    lambda message, failure: wx.CallAfter(self._recording_event, message, failure),
                    lambda message: wx.CallAfter(self._auto_stop, message),
                )
            except Exception:
                if folder is not None:
                    try:
                        folder.rmdir()  # Never delete partial recovery data.
                    except OSError:
                        wx.CallAfter(self._remember_rehearsal, folder)
                raise
            return session, folder

        def ready(result):
            self._record_starting = False
            self._session, self._active_rehearsal = result
            self._muted_apps = set(request.muted_source_ids)
            self._muted = False
            self._hidden = False
            self.hide_btn.SetLabel("Hide scree&n")
            self.mute_btn.SetLabel("&Mute microphone")
            start = (
                "Recording the five-second rehearsal."
                if rehearsal
                else "Recording. Use Stop and save when done."
            )
            if request.camera_device and request.mode != "audio":
                start += f" Camera included: {request.camera_device}."
            self._set_message(start)
            self._capture_cue("start")
            if rehearsal:
                wx.CallLater(5000, self._finish_rehearsal, self._session)
            wx.CallAfter(self._focus_if_active, self.stop_btn)

        self._record_starting = True
        self._activate_capture_stop()
        self._submit("Start recording", work, ready)

    def _focus_if_active(self, control):
        from quill.ui import modal_stack

        if self.frame.IsActive() and modal_stack.stack_of(self).top() is None:
            self._reveal(control)

    def _finish_rehearsal(self, session):
        if self._session is session:
            self._stop_from_anywhere()

    def _stop_from_anywhere(self):
        if self._busy and (self._session is not None or self._record_starting):
            self._pending_stop = "Stop requested while Capture was working."
            self._announce("Stop requested. Capture will save when the current operation finishes.")
        elif self._session is not None:
            self._stop()
        else:
            self._announce("No recording is running.")

    def _auto_stop(self, message):
        if self._busy:
            self._pending_stop = message
        elif self._session is not None:
            self._set_message(message)
            self._stop()

    def _recording_event(self, message, _failure):
        if self._session is not None:
            self._enable_controls()
            self._set_message(message)

    def _toggle_pause(self):
        session = self._session
        if session is None or self._busy or self._active_rehearsal is not None:
            self._announce("Pause or resume is only available during a full recording.")
            return
        resume = session.paused

        def work(**_kwargs):
            if resume:
                session.resume()
            else:
                session.pause()

        def ready(_result):
            self._set_message(
                "Recording resumed."
                if resume
                else "Recording paused. No picture or audio is being added."
            )
            wx.CallAfter(self._focus_if_active, self.pause_btn)

        self._submit("Resume recording" if resume else "Pause recording", work, ready)

    def _mute(self):
        if self._session is not None and self._session.mute_microphone(not self._muted):
            self._muted = not self._muted
            self.mute_btn.SetLabel("Un&mute microphone" if self._muted else "&Mute microphone")
            self._set_message("Microphone muted." if self._muted else "Microphone is recording.")

    def _mark_label(self):
        """Recording > Mark this moment, with whatever key it answers to."""
        return self._menu_label("Mar&k this moment", "capture.mark")

    def _mark(self):
        """Mark this moment: a chapter point in the .cue beside the recording."""
        from quill.core.demo_recording import spoken_duration

        session = self._session
        if session is None or self._active_rehearsal is not None:
            self._announce("Nothing marked. Marks are for a full recording that is running.")
            return
        try:
            number, seconds = session.mark()
        except Exception as error:  # noqa: BLE001 - say why, keep recording
            self._announce(f"Nothing marked. {error}")
            return
        where = ", where recording resumes" if session.paused else ""
        # Studio's words for the same act (studio_demo.mark_demonstration): one family.
        self._set_message(f"Marker {number} at {spoken_duration(seconds)}{where}.")

    def _hide(self, hide=None):
        session = self._session
        if session is None or self._busy or session.paused or not self.hide_btn.IsEnabled():
            self._announce("Screen privacy is only available during an active screen recording.")
            return
        hidden = not self._hidden if hide is None else hide
        if hidden == self._hidden:
            self._announce(
                "The screen is already hidden."
                if hidden
                else "The screen picture is already visible."
            )
            return
        self._set_message(
            "Hiding screen. Wait for confirmation before showing private content."
            if hidden
            else "Checking the display before restoring the picture."
        )

        def work(**_kwargs):
            session.set_picture_hidden(hidden)

        def ready(_result):
            self._hidden = hidden
            self.hide_btn.SetLabel("Show scree&n" if hidden else "Hide scree&n")
            microphone = (
                "muted"
                if self._muted
                else (
                    "recording"
                    if self.mic.GetValue() and CAPTURE_MODES[self.mode.GetSelection()] != "video"
                    else "not included"
                )
            )
            camera = (
                "Camera inset remains enabled." if self._request().camera_device else "Camera off."
            )
            self._set_message(
                f"Screen {'hidden' if hidden else 'recording'}. {camera} Microphone {microphone}."
            )
            wx.CallAfter(self._focus_if_active, self.hide_btn)

        self._submit("Change screen privacy", work, ready)

    def _stop(self):
        session = self._session
        if session is None or self._busy:
            return
        self._set_message("Stopping capture.")
        self._path = None

        def stopped():
            self._release_capture_stop()
            self._set_message("Capture stopped. Saving recording.")
            self._capture_cue("stop")

        def work(**_kwargs):
            return session.finish(on_stopped=lambda: wx.CallAfter(stopped))

        def ready(result):
            self._session = None
            self._pending_stop = ""
            if self._active_rehearsal:
                self._remember_rehearsal(self._active_rehearsal)
                self._active_rehearsal = None
            self._path = Path(result.path) if result.path and Path(result.path).is_file() else None
            getattr(self, "_take_finished", lambda _result: None)(result)
            self._set_message(result.sentence)
            # A saved file: focus Play, the next thing most people do (PRD).
            # No file: the details, which say what went wrong.
            self._enable_controls()
            saved = self._path is not None and self.play_btn.IsEnabled()
            self._focus_if_active(self.play_btn if saved else self.details)

        self._submit("Save recording", work, ready)

    def _remember_rehearsal(self, folder):
        self._last_rehearsal = folder
        self._enable_controls()

    def _discard_rehearsal(self):
        folder = self._last_rehearsal
        if folder is None:
            return
        if (
            self._show_message_box(
                "Delete this rehearsal and its diagnostic files? Full recordings are not affected.",
                "Discard last rehearsal",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            != wx.YES
        ):
            return

        def work(**_kwargs):
            root = self._rehearsal_folder.resolve(strict=True)
            if (
                folder.is_symlink()
                or folder.resolve(strict=True).parent != root
                or not folder.name.startswith("rehearsal-")
            ):
                raise ValueError("The rehearsal folder is no longer in the expected location.")
            shutil.rmtree(folder)

        def ready(_result):
            if self._path and self._path.parent == folder:
                self._path = None
            self._last_rehearsal = None
            self._set_message("Rehearsal discarded. Full recordings were not changed.")
            self._reveal(self.trial_btn)

        self._submit("Discard rehearsal", work, ready)

    def _play(self):
        if self._path is None:
            return
        try:
            os.startfile(self._path)
        except OSError as error:
            self._set_message(f"Could not open the recording. {error}")
