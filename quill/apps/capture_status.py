"""Interactive recording status and focus control for QUILL Capture."""

from __future__ import annotations

import os
import sys

import wx


class CaptureStatus:
    def _init_capture_status(self, parent, layout):
        from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar

        self._capture_status = WorkbenchStatusBar(
            self.frame,
            parent,
            (
                StatusCell(
                    "recording",
                    "Recording",
                    self._recording_status,
                    "Whether Capture is ready, working or recording. Enter opens "
                    "the recording controls.",
                    self._focus_recording_control,
                    lambda: tuple(
                        (label, action)
                        for control, label, action in (
                            (self.record_btn, "Record", self._start),
                            (
                                self.pause_btn,
                                self.pause_btn.GetLabel().replace("&", ""),
                                self._toggle_pause,
                            ),
                            (self.stop_btn, "Stop and save", self._stop),
                            (self.check_btn, "Check sources", self._check),
                        )
                        if control.IsEnabled()
                    ),
                ),
                StatusCell(
                    "time",
                    "Time",
                    self._elapsed_status,
                    "How long the recording has run, pauses left out. It is shown, "
                    "never spoken by itself; come here to hear it.",
                    ticking=True,
                ),
                StatusCell(
                    "source",
                    "Sources",
                    self._source_status,
                    "The selected screen and camera. Enter goes to your source "
                    "choices or their read-only details.",
                    self._focus_sources,
                    lambda: (
                        tuple(
                            (label, action)
                            for control, label, action in (
                                (
                                    self.refresh_btn,
                                    "Refresh capture sources",
                                    self._refresh_sources,
                                ),
                                (self.camera_btn, "Check camera framing", self._camera_check),
                            )
                            if control.IsEnabled()
                        )
                        + (
                            (("Say the framing result again", self._say_framing),)
                            if self._framing_text()
                            else ()
                        )
                    ),
                ),
                StatusCell(
                    "privacy",
                    "Privacy",
                    self._privacy_status,
                    "The current screen, camera and microphone choices. Enter "
                    "lists available privacy actions.",
                    menu=lambda: tuple(
                        (control.GetLabel().replace("&", ""), action)
                        for control, action in (
                            (self.hide_btn, self._hide),
                            (self.mute_btn, self._mute),
                        )
                        if control.IsEnabled()
                    ),
                ),
                StatusCell(
                    "saved",
                    "Saved",
                    self._output_status,
                    "The most recent saved recording or the configured save "
                    "folder. Enter opens that folder.",
                    self._open_output_folder,
                    lambda: (
                        (("Open recording folder", self._open_output_folder),)
                        + (("Play last file", self._play),)
                        if self.play_btn.IsEnabled()
                        else (("Open save folder", self._open_output_folder),)
                    ),
                ),
            ),
            copy_text=self._copy_to_clipboard,
            show_help=lambda cell: self._show_message_box(
                cell.help, f"Status bar help: {cell.name}"
            ),
            label_limit=23,
        )
        layout.Add(self._capture_status.panel, 0, wx.EXPAND | wx.ALL, 5)
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._status_key)
        # The clock: once a second, only while a take runs (never announced).
        self._clock = wx.Timer(self.frame)
        self.frame.Bind(wx.EVT_TIMER, self._tick, self._clock)
        self._clock.Start(1000)

    def _tick(self, _event=None):
        if self._session is not None:
            self._capture_status.refresh()

    def _elapsed_status(self):
        session = self._session
        if session is None or not hasattr(session, "elapsed"):
            return ""
        seconds = int(session.elapsed())
        hours, rest = divmod(seconds, 3600)
        minutes, seconds = divmod(rest, 60)
        return f"{hours}:{minutes:02d}:{seconds:02d}" if hours else f"{minutes}:{seconds:02d}"

    def _focus_status_bar(self):
        if self._capture_status.has_focus():
            self._capture_status.leave()
        else:
            self._capture_status.enter(wx.Window.FindFocus() or self.mode)

    def _status_key(self, event):
        if event.GetKeyCode() == wx.WXK_F6 and not (event.ControlDown() or event.AltDown()):
            self._focus_status_bar()
            return
        event.Skip()

    def _recording_status(self):
        return self._state_word()

    def _state_word(self):
        """One word for where a take stands; the tray and the status bar share it."""
        from quill.core.capture_state import state_word

        return state_word(self)

    def _source_status(self):
        request = self._request()
        if request.mode == "audio":
            return "Audio only"
        screen = request.target.label if request.target else "No screen"
        if request.group is not None:
            screen = f"App group, {len(request.group.windows)} reviewed windows"
        if request.pair_requested:
            screen = "Two windows selected" if request.pair else "Two windows; selection incomplete"
        if not request.camera_device:
            return screen
        framing = self._framing_text()
        camera = f"{screen}; camera {request.camera_device}"
        return f"{camera}; framing: {framing}" if framing else camera

    def _framing_text(self):
        """The last framing result, while the same camera is chosen."""
        kept = getattr(self, "_framing_result", None)
        if not kept or kept[0] != self._request().camera_device:
            return ""
        return kept[1].rstrip(".")

    def _say_framing(self):
        text = self._framing_text()
        if text:
            self._announce(f"Last framing check: {text}.")

    def _privacy_status(self):
        if self._session is not None and self._session.paused:
            return "Paused: no picture or sound is being added"
        request = self._request()
        microphone = "on" if request.microphone and request.mode != "video" else "off"
        if self._muted and self._session is not None:
            microphone = "muted"
        screen = (
            "hidden"
            if self._hidden and self._session is not None
            else ("selected" if request.target and request.mode != "audio" else "off")
        )
        camera = "on" if request.camera_device and request.mode != "audio" else "off"
        status = f"Screen {screen}; camera {camera}; microphone {microphone}"
        if getattr(request, "system_audio", False):
            return status + "; all system audio selected, including possible screen-reader speech"
        return status

    def _output_status(self):
        return self._path.name if self._path else str(self._folder)

    def _open_output_folder(self):
        folder = self._path.parent if self._path else self._folder
        try:
            if not folder.is_dir():
                # State first and no full path (UX-013): the path is in the status bar.
                self._announce(f"The save folder {folder.name} does not exist yet.")
                self._set_status(f"The save folder does not exist yet: {folder}")
                return
            if sys.platform == "win32":
                os.startfile(folder)
        except OSError as error:
            self._announce("Could not open the recording folder.")
            self._set_status(f"Could not open the recording folder. {error}")

    def _focus_recording_control(self):
        control = self.stop_btn if self.stop_btn.IsEnabled() else self.record_btn
        self._reveal(control if control.IsEnabled() else self.details)

    def _focus_sources(self):
        control = self.app_audio if self.app_audio.IsShown() else self.target
        self._reveal(control if control.IsEnabled() else self.summary)
