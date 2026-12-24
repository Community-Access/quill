"""What is on each of QUILL Capture's tabs, in tab order (capture.md, "The
window, tab by tab"; the notebook itself is capture_pages).

* **What to Record** -- the one-line summary, Filter apps, the Sources list
  (apps and running screen readers), the screen, the microphone and its level,
  the camera, then Check and Record. Stop and save, Pause, Mute microphone and
  Hide screen replace Check and Record only while recording.
* **Mix and Rehearse** -- Sources being recorded, with the selected source's
  level, stereo position, track and effects (capture_mix_list), the rehearsal
  tools, Hear my microphone. Stop rehearsal and the other rehearsal-only
  buttons appear only while they apply.
* **Recordings** -- the last result (Recording details), Play last file,
  Open save folder, Check last recording, Ask about a moment, Edit in Studio,
  Record again and Discard last rehearsal, each shown only when it applies.
* **Options** (Alt+O) -- what is set once: recording mode, all system audio,
  the app list's filter, microphone channels and sound, window choices,
  camera framing, the save folder, presets, and Refresh sources.
"""

from __future__ import annotations

import wx

from quill.ui.spoken_name import set_spoken_name

__all__ = ["CaptureLayout"]


class CaptureLayout:
    def _build_capture_window(self, home: wx.Window, home_layout: wx.Sizer) -> None:
        self._init_pages(home, home_layout)  # type: ignore[attr-defined]
        label, place, button = self._label, self._place, self._button  # type: ignore[attr-defined]
        options = self._page("Options")  # type: ignore[attr-defined]
        self.mode = wx.Choice(
            self._caption("Recording mode"),  # type: ignore[attr-defined]
            choices=["Audio only", "Video only", "Video and audio"],
        )
        self.mode.SetHelpText(
            "Use the arrow keys to choose whether to record sound, picture, or both."
        )
        self._labelled(self.mode)  # type: ignore[attr-defined]
        self.mode.SetSelection(2)

        # -- What to Record -------------------------------------------------------
        record = self._page("What to Record")  # type: ignore[attr-defined]
        self._source_panel = record
        self.summary = wx.TextCtrl(self._caption("What will be recorded"), style=wx.TE_READONLY)  # type: ignore[attr-defined]
        self.summary.SetHelpText(
            "One line, always current: the screen, the apps, your screen reader and the "
            "microphone you chose. The Recordings tab has the full Recording details."
        )
        self._labelled(self.summary)  # type: ignore[attr-defined]
        self._build_app_audio()  # type: ignore[attr-defined]
        self._page("What to Record")  # type: ignore[attr-defined]
        self.target = wx.Choice(self._caption("Screen source"))  # type: ignore[attr-defined]
        self.target.SetHelpText(
            "Choose a display, the full desktop, or no screen for camera-only video. "
            "Anything shown on the chosen display can be recorded."
        )
        self._labelled(self.target)  # type: ignore[attr-defined]
        self.pair_fields = []
        for side in ("Left", "Right"):
            title = f"{side} window"
            choice = wx.Choice(self._caption(title))  # type: ignore[attr-defined]
            choice.SetHelpText(
                f"Choose the exact window to show on the {side.lower()} of a side-by-side "
                "recording. Use a different window in each slot."
            )
            self._labelled(choice)  # type: ignore[attr-defined]
            choice.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())  # type: ignore[attr-defined]
            self.pair_fields.append((self._captions[choice], choice))  # type: ignore[attr-defined]
        self.mic = wx.CheckBox(record, label="Include microphone")
        place(self.mic)
        self.mic.SetHelpText(
            "Off by default. Select to include sound picked up by your microphone."
        )
        self.mic_device = wx.Choice(
            self._caption("Microphone device"),  # type: ignore[attr-defined]
            choices=["Choose a microphone"],
        )
        self.mic_device.SetHelpText(
            "Choose a microphone, or Windows default microphone for whichever one Windows "
            "has as its default when you press Check. Capture never switches on its own."
        )
        self._labelled(self.mic_device)  # type: ignore[attr-defined]
        self.mic_device.SetSelection(0)
        self.mic_device.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())  # type: ignore[attr-defined]
        self._build_mic_level()  # type: ignore[attr-defined]
        self.camera = wx.Choice(self._caption("Camera"))  # type: ignore[attr-defined]
        self.camera.SetHelpText(
            "Off by default. Choose a camera for full video with no screen, or to "
            "add a presenter inset to a screen recording."
        )
        self._labelled(self.camera)  # type: ignore[attr-defined]
        self.camera.Set(["No camera"])
        self.camera.SetSelection(0)
        self.camera.Bind(wx.EVT_CHOICE, self._choose_camera)  # type: ignore[attr-defined]
        self.check_btn = button(
            "&Check",
            self._check,
            "Test the chosen sources and review what will be recorded.",  # type: ignore[attr-defined]
        )
        self.record_btn = button(
            "Recor&d",
            self._record_from_window,  # type: ignore[attr-defined]
            "Start recording only the chosen sources.",
        )
        # While recording only (hidden otherwise).
        self.stop_btn = button(
            "S&top and save",
            self._stop,
            "Stop capturing and write a playable recording.",  # type: ignore[attr-defined]
        )
        self.pause_btn = button(
            "Pa&use",
            self._toggle_pause,  # type: ignore[attr-defined]
            "Pause or resume adding picture and sound to this recording.",
        )
        self.mute_btn = button(
            "&Mute microphone",
            self._mute,  # type: ignore[attr-defined]
            "Mute or unmute the microphone without stopping the recording.",
        )
        self.hide_btn = button(
            "Hide scree&n",
            self._hide,  # type: ignore[attr-defined]
            "Replace screen video with black during the recording. The microphone "
            "has its own control.",
        )

        # -- Mix and Rehearse -----------------------------------------------------
        mix = self._page("Mix and Rehearse")  # type: ignore[attr-defined]
        self._load_mic_sound()  # type: ignore[attr-defined]
        # Sources being recorded, and the selected one's level, position, track
        # and effects (capture_mix_list).
        self._build_mix_list()  # type: ignore[attr-defined]
        # No access key (GATE-14): Alt+O is Options, and every other letter of
        # the name is taken. The Recording menu's Five-second rehearsal has one.
        self.trial_btn = button(
            "Five-second rehearsal",
            lambda: self._start(rehearsal=True),  # type: ignore[attr-defined]
            "Record locally for five seconds, then use Play last file on Recordings to review.",
        )
        self._build_hear_microphone(mix)  # type: ignore[attr-defined]
        self._build_audio_mix(mix, label, place, button)  # type: ignore[attr-defined]

        # -- Recordings -----------------------------------------------------------
        self._page("Recordings")  # type: ignore[attr-defined]
        self.details = wx.TextCtrl(
            self._caption("Recording details"),  # type: ignore[attr-defined]
            style=wx.TE_MULTILINE | wx.TE_READONLY,
        )
        self.details.SetHelpText(
            "The last result, the selected sources and the live status, to read line by "
            "line with the arrow keys."
        )
        self._labelled(self.details)  # type: ignore[attr-defined]
        self._add_after_save_buttons(button)  # type: ignore[attr-defined]
        self.open_folder_btn = button(
            "Open save folder",
            self._open_output_folder,  # type: ignore[attr-defined]
            "Open the folder of the last recording, or the save folder, in File Explorer.",
        )
        self.review_btn = button(
            "Chec&k last recording",
            self._review_last,  # type: ignore[attr-defined]
            "Read what the last saved recording holds: its picture and sound, moment "
            "by moment. Ctrl+Shift+F5 from anywhere.",
        )
        self.ask_btn = button(
            "Ask about a moment",
            self.cmd_capture_ask_moment,  # type: ignore[attr-defined]
            "Ask the AI a question about a moment of the last recording, on your "
            "ChatGPT plan or your own key. Ctrl+F5 from anywhere.",
        )
        self.discard_btn = button(
            "Discard &last rehearsal",
            self._discard_rehearsal,  # type: ignore[attr-defined]
            "Delete only the last rehearsal and its diagnostic files. This cannot "
            "delete a full recording.",
        )

        # -- Options ----------------------------------------------------------------
        self._page("Options")  # type: ignore[attr-defined]
        self._build_app_options()  # type: ignore[attr-defined]
        self._build_mic_options(label, button)  # type: ignore[attr-defined]
        self.new_windows = wx.CheckBox(options, label="Include new windows from this app")
        place(self.new_windows)
        self.new_windows.SetHelpText(
            "Off by default. Only new windows in a reviewed app process can join. "
            "A new process must be reviewed separately."
        )
        self.new_windows.Bind(wx.EVT_CHECKBOX, lambda _evt: self._show_selection())  # type: ignore[attr-defined]
        self.group_btn = button(
            "Choose &windows…",
            self._choose_group_windows,
            "Leave out some of this app's windows.",  # type: ignore[attr-defined]
        )
        self.camera_btn = button(
            "Check C&amera Framing",
            self._camera_check,  # type: ignore[attr-defined]
            "Look or listen for face-in-view directions. Nothing is recorded or sent online.",
        )
        # No access keys on these two (GATE-14): Record again (Alt+G) and Edit in
        # Studio (Alt+S) on Recordings are used right after every take; these are
        # set once, and File > Choose save folder and Save choices as preset reach them.
        self.folder_btn = button(
            "Change save folder",
            self._choose_folder,  # type: ignore[attr-defined]
            "Choose a local folder. Nothing is uploaded.",
        )
        self.preset_btn = button(
            "Save choices as preset",
            self._save_preset,  # type: ignore[attr-defined]
            "Save mode, microphone choice and folder locally. Never save process "
            "IDs or reuse them.",
        )
        self.refresh_btn = button(
            "R&efresh sources",
            self._refresh_sources,  # type: ignore[attr-defined]
            "Look again for displays, apps, screen readers and devices; you will need "
            "to confirm your selection again.",
        )
        self._finish_pages()  # type: ignore[attr-defined]
        self.camera.Bind(wx.EVT_CONTEXT_MENU, self._device_context)  # type: ignore[attr-defined]
        self.mic_device.Bind(wx.EVT_CONTEXT_MENU, self._device_context)  # type: ignore[attr-defined]
        self.mode.Bind(wx.EVT_CHOICE, lambda _evt: self._set_mode())  # type: ignore[attr-defined]
        self.target.Bind(wx.EVT_CHOICE, self._choose_target)  # type: ignore[attr-defined]
        self.mic.Bind(wx.EVT_CHECKBOX, lambda _evt: self._mic_toggled())
        set_spoken_name(self.summary, "What will be recorded")

    def _mic_toggled(self) -> None:
        self._enable_controls()  # type: ignore[attr-defined]
        self._show_selection()  # type: ignore[attr-defined]

    def _fallback_focus(self, lost: wx.Window | None = None) -> wx.Window | None:
        """Where focus goes when the control it was on is hidden: the control
        that takes its place on the same tab, else Stop, else Record."""
        rehearsal = self._mix_rehearsal.fallback(lost)  # type: ignore[attr-defined]
        if rehearsal is not None:
            return rehearsal
        if lost is self.discard_btn:
            return self.play_btn if self.play_btn.IsShown() else self.open_folder_btn  # type: ignore[attr-defined]
        for control in (self.stop_btn, self.record_btn):
            if control.IsShown() and control.IsEnabled():
                return control
        return None

    def _go_to_options(self) -> None:
        self.pages.SetSelection(self.pages.FindPage(self._page_panels["Options"][0]))  # type: ignore[attr-defined]

    def _mode_visibility(self) -> None:
        """Hide what does not apply now (called at the end of _enable_controls)."""
        recording = getattr(self, "_session", None) is not None
        mode = self.mode.GetSelection()
        sound, picture = mode != 1, mode != 0
        group = self._window_groups.get(self.target.GetSelection() - 1)  # type: ignore[attr-defined]
        saved = getattr(self, "_saved_recording", lambda: None)() is not None
        self._show_when(  # type: ignore[attr-defined]
            (
                (self.target, picture),
                (self.camera, picture),
                (self.mic, sound),
                (self.mic_device, sound and self.mic.GetValue()),
                (self.mic_level, sound and self.mic.GetValue()),
                (self.app_find, sound),
                (self.app_audio, sound),
                (self.stop_btn, recording),
                (self.pause_btn, recording and getattr(self, "_active_rehearsal", None) is None),
                (self.mute_btn, recording and sound and self.mic.GetValue()),
                (self.hide_btn, recording and picture and self.target.GetSelection() > 0),
                (self.check_btn, not recording),
                (self.record_btn, not recording),
                (self.play_btn, getattr(self, "_path", None) is not None),  # type: ignore[attr-defined]
                (self.save_as_btn, saved),  # type: ignore[attr-defined]
                (self.studio_btn, saved),  # type: ignore[attr-defined]
                (self.again_btn, saved),  # type: ignore[attr-defined]
                (self.review_btn, saved),
                (self.ask_btn, saved),
                (self.discard_btn, getattr(self, "_last_rehearsal", None) is not None),
                (self.camera_btn, picture and self.camera.GetSelection() > 0),
                (self.new_windows, bool(group) and picture),
                (self.group_btn, bool(group) and picture),
                *self._mix_rehearsal.visibility(),  # type: ignore[attr-defined]
            )
        )
