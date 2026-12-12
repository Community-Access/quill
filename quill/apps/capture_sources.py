"""Source selection, device visibility and saved setup for QUILL Capture."""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

import wx

from quill.apps.capture_app_audio import level_control, track_control
from quill.core.capture_app_list import db_to_percent, percent_to_db
from quill.core.capture_devices import (
    WINDOWS_DEFAULT,
    dump_hidden_devices,
    resolve_windows_default,
    restore_selection,
    visible_devices,
    windows_default_row,
)
from quill.core.capture_window_group import WindowGroup, WindowPair
from quill.core.demo_recording import MIC_CHANNEL_LABELS
from quill.core.mic_processing import MicProcessing
from quill.core.quick_capture import CAPTURE_MODES, QuickCaptureRequest
from quill.core.storage import read_json, write_json_atomic
from quill.ui.spin_value import spin_value

#: Microphone channels (MX-185, drop.md G2): (saved value, label), from the engine's
#: own table, so Capture, Studio and the check's one-ear advice all say the same.
MIC_CHANNELS = tuple((mode, label) for label, mode in MIC_CHANNEL_LABELS.items())


class CaptureSources:
    # -- the microphone's channels and sound (drop.md G1, G2) ---------------------

    def _build_mic_controls(self, label, button):
        """Microphone channels and Microphone sound, placed after the device choice."""
        self._mic_sound_path = Path(self._preset).with_name("capture-microphone.json")
        self._mic_processing = MicProcessing.from_dict(read_json(self._mic_sound_path, {}))
        self.mic_channels = label(
            "Microphone channels",
            wx.Choice(self._source_panel, choices=[text for _, text in MIC_CHANNELS]),
            "For a two-input interface: record both inputs mixed, which is safe for "
            "most microphones, or only the input your microphone is plugged into.",
        )
        self.mic_channels.SetSelection(0)
        self.mic_channels.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.mic_level = label(
            "Microphone level, percent",
            level_control(
                self._source_panel,
                "Microphone level, percent",
                lambda _percent: self._show_selection(),
            ),
            "How loud your microphone is in the recording, from 0 to 200 percent; 100 "
            "is as it comes in. Arrows change it by 5, Page Up and Page Down by 10, or "
            "type a number. Microphone sound's gain works before its filters; this sets "
            "the balance against the apps in the finished file.",
        )
        self.mic_track = label(
            "Microphone track",
            track_control(
                self._source_panel, "Microphone track", lambda _number: self._show_selection()
            ),
            "With separate tracks (Preferences, File format), the track your microphone "
            "is saved on, 1 to 16. Track 1 to begin with.",
        )
        self.mic_sound_btn = button(
            # No access key (GATE-14): every letter in the name is taken, and Alt+I
            # opens the AI menu in every QuillVille app. Tab reaches it.
            "Microphone sound…",
            self._configure_mic_sound,
            "Gain, rumble filter, gate, compressor and limiter for the microphone, "
            "used when recording and when broadcasting. Changes are heard at once, "
            "even while recording.",
        )

    def _enable_mic_controls(self, idle_with_sound, with_sound):
        self.mic_track.Enable(idle_with_sound and self._tracks_on())
        self.mic_channels.Enable(idle_with_sound)
        self.mic_level.Enable(idle_with_sound)
        self.mic_sound_btn.Enable(with_sound)

    def _mic_channel_mode(self):
        index = self.mic_channels.GetSelection()
        return MIC_CHANNELS[index][0] if 0 <= index < len(MIC_CHANNELS) else "mix"

    def _capture_mic_options(self):
        """The microphone's channels and sound, for a recording and for Broadcast."""
        return {"channel_mode": self._mic_channel_mode(), "processing": self._mic_processing}

    def _running_microphones(self):
        """Microphone captures open now, in a recording or on air."""
        found = []
        session = getattr(self, "_session", None)
        recorder = getattr(session, "_recorder", None)
        live = getattr(self, "_live", None)
        for group in (getattr(recorder, "sources", None), getattr(live, "_captures", None)):
            for capture in group or ():
                source = getattr(capture, "source", None)
                if getattr(source, "kind", "") == "microphone" and hasattr(
                    capture, "set_processing"
                ):
                    found.append(capture)
        return found

    def _apply_mic_sound_live(self, processing):
        for capture in self._running_microphones():
            capture.set_processing(processing)

    def _configure_mic_sound(self):
        from quill.ui.mic_sound_dialog import MicSoundDialog

        microphone = self._chosen_microphone()
        dialog = MicSoundDialog(
            self.frame,
            self._mic_processing,
            on_change=self._apply_mic_sound_live,
            device_label=microphone.label if microphone else "",
            announce=self._announce,
        )
        try:
            if self._show_modal_dialog(dialog, "Microphone sound") != wx.ID_OK:
                dialog.revert()
                return
            chosen = dialog.value
        finally:
            dialog.Destroy()
            self.mic_sound_btn.SetFocus()
        if chosen == self._mic_processing:
            return
        try:
            write_json_atomic(self._mic_sound_path, chosen.to_dict())
        except OSError:
            self._apply_mic_sound_live(self._mic_processing)
            self._set_message("Could not save the microphone sound. Nothing changed.")
            return
        self._mic_processing = chosen
        self._set_message("Microphone sound saved.", announce=False)
        if self._session is None and not self._busy:
            self._show_selection()

    def _refresh_sources(self):
        self._targets = []
        self._window_identities = {}
        self._window_groups = {}
        self._pair_options = []
        self._pair_index = None
        self._apps, self._readers = [], []
        problems = []
        if sys.platform == "win32":
            from quill.platform.windows.studio_capture import list_capture_targets

            try:
                targets = list_capture_targets()
                self._targets = [
                    target for target in targets if target.kind in ("desktop", "display")
                ]
                # Preferences > Experimental (missing.md); never an environment variable.
                if getattr(self, "_capture_window_recording", False):
                    from quill.platform.windows.isolated_capture import identify_window

                    groups = {}
                    for target in targets:
                        if target.kind != "window" or target.process_id == os.getpid():
                            continue
                        identity = identify_window(target.window_handle)
                        if identity is not None:
                            self._targets.append(target)
                            self._pair_options.append((target, identity))
                            self._window_identities[target.window_handle] = identity
                            groups.setdefault(identity.application, []).append((target, identity))
                    for entries in groups.values():
                        target, identity = entries[0]
                        group_name = Path(identity.image_path).stem
                        if not group_name:
                            continue
                        self._window_groups[len(self._targets)] = (
                            tuple(window for _, window in entries),
                            tuple(row.label for row, _ in entries),
                        )
                        self._targets.append(
                            replace(
                                target,
                                label=f"All windows from {group_name} ({len(entries)} reviewed)",
                            )
                        )
            except Exception as error:  # native diagnostics must stay readable
                problems.append(f"Video sources unavailable. {error}")
            from quill.platform.windows.quick_capture import playing_process_ids, selectable_audio

            try:
                self._apps, self._readers = selectable_audio()
                self._playing = playing_process_ids()
            except Exception as error:
                problems.append(f"Application sound list unavailable. {error}")
        target_labels = [
            "No screen (audio or camera only)",
            *(
                f"Experimental: {target.label}" if target.kind == "window" else target.label
                for target in self._targets
            ),
        ]
        if len(self._pair_options) >= 2:
            self._pair_index = len(target_labels)
            target_labels.append("Experimental: Two windows side by side")
        labels = [
            "Choose a window",
            *(
                f"{index}. {target.label}"
                for index, (target, _) in enumerate(self._pair_options, start=1)
            ),
        ]
        for _caption, choice in self.pair_fields:
            choice.Set(labels)
            choice.SetSelection(0)
        self.target.Set(target_labels)
        self.target.SetSelection(0)
        self._reset_group()
        self._enable_controls()
        self._app_rows_refreshed(self._apps, getattr(self, "_playing", frozenset()))
        self.reader_audio.Set([
            "Do not include screen-reader audio",
            *(source.label for source in self._readers),
        ])
        self.reader_audio.SetSelection(0)
        if sys.platform == "win32":
            self._refresh_capture_devices()
        self._show_selection()
        if problems:
            self._set_message("\n".join(problems))

    @staticmethod
    def _selected_device(choice, devices):
        index = choice.GetSelection() - 1
        return devices[index] if 0 <= index < len(devices) else None

    def _refresh_capture_devices(self, _event=None):
        if (
            self._device_refresh_running
            or self._devices_dialog_open
            or self._busy
            or self._session is not None
            or self._devices_closed
            or sys.platform != "win32"
        ):
            return
        self._device_refresh_running = True

        def work(**_kwargs):
            from quill.platform.windows.capture_devices import (
                default_microphone_id,
                discover_capture_devices,
            )

            return (*discover_capture_devices(), default_microphone_id())

        def ready(_task, result):
            self._device_refresh_running = False
            if (
                self._devices_closed
                or self._devices_dialog_open
                or self._busy
                or self._session is not None
            ):
                return
            devices, successful, self._default_mic_id = result
            self._device_inventory = [
                item for item in self._device_inventory if item.kind not in successful
            ] + devices
            self._apply_device_visibility()

        def failed(_task, _error):
            self._device_refresh_running = False

        self._task_manager.submit(
            "Refresh Capture devices", work, on_success=ready, on_failure=failed
        )

    def _apply_device_visibility(self):
        old_cam = self._selected_device(self.camera, self._cameras)
        old_mic = self._selected_device(self.mic_device, self._microphones)
        changed_selection = False
        for kind, choice, attribute, placeholder, old in (
            ("camera", self.camera, "_cameras", "No camera", old_cam),
            ("microphone", self.mic_device, "_microphones", "Choose a microphone", old_mic),
        ):
            devices = visible_devices(self._device_inventory, self._hidden_devices, kind)
            if kind == "microphone" and devices:
                # First after the placeholder: the person's own choice of
                # "whatever Windows has", never a fallback (missing.md).
                default_id = getattr(self, "_default_mic_id", "")
                devices = [windows_default_row(self._device_inventory, default_id), *devices]
            if devices == getattr(self, attribute):
                continue
            selected = restore_selection(devices, old.key if old else None)
            setattr(self, attribute, devices)
            # Label identical-looking devices distinctly, while matching by ID.
            labels = []
            for index, device in enumerate(devices, 1):
                duplicate = sum(d.label == device.label for d in devices) > 1
                labels.append(f"{device.label} (device {index})" if duplicate else device.label)
            choice.Set([placeholder, *labels])
            choice.SetSelection(selected)
            if old and not selected:
                changed_selection = True
                if kind == "camera":
                    self._camera_mirrored = False
        if changed_selection:
            self._show_selection()
            self._set_message(
                "A selected device is no longer available in Capture. No replacement was selected."
            )
        self._enable_controls()

    def _chosen_microphone(self):
        """The microphone to record: the Windows default resolved to its device now.

        Asked again on each request (Check and Start build one), so the pinned
        device is the default at that moment; the take then keeps it.
        """
        chosen = self._selected_device(self.mic_device, self._microphones)
        if chosen is None or chosen.identity != WINDOWS_DEFAULT:
            return chosen
        default_id = getattr(self, "_default_mic_id", "")
        if sys.platform == "win32":
            from quill.platform.windows.capture_devices import default_microphone_id

            default_id = default_microphone_id() or default_id
        return resolve_windows_default(self._device_inventory, default_id)

    def _device_context(self, event):
        if self._busy or self._session is not None:
            return
        context_menu = wx.Menu()
        item = context_menu.Append(wx.ID_ANY, "Manage device visibility…")
        context_menu.Bind(wx.EVT_MENU, self._configure_capture_devices, item)
        try:
            event.GetEventObject().PopupMenu(context_menu)
        finally:
            context_menu.Destroy()

    def _configure_capture_devices(self, _event=None):
        if self._busy or self._session is not None:
            self._set_message("Finish the recording before changing device visibility.")
            return
        from quill.ui.capture_devices_dialog import CaptureDevicesDialog

        self._devices_dialog_open = True
        dialog = CaptureDevicesDialog(
            self.frame,
            self._device_inventory,
            self._hidden_devices,
            announce=self._announce,
        )
        try:
            if self._show_modal_dialog(dialog, "Manage Capture device visibility") != wx.ID_OK:
                return
            try:
                write_json_atomic(self._device_visibility_path, dump_hidden_devices(dialog.hidden))
            except OSError:
                self._set_message("Could not save device visibility. Nothing changed.")
                return
            self._hidden_devices = dialog.hidden
            self._apply_device_visibility()
        finally:
            dialog.Destroy()
            self._devices_dialog_open = False

    def _camera_check(self):
        request = self._request()
        camera = request.camera_device
        if not camera:
            return
        from quill.core.speech.ffmpeg import find_ffmpeg
        from quill.ui.studio_demo_camera import CameraCheckDialog

        ffmpeg = find_ffmpeg()
        if not ffmpeg:
            self._set_message("Camera framing needs QUILL's FFmpeg component.")
            return
        dialog = CameraCheckDialog(
            self.frame,
            ffmpeg,
            request.camera_selector or camera,
            device_label=camera,
            mirrored=self._camera_mirrored,
            announce=self._announce,
            app_name="QUILL Capture",
        )
        try:
            self._show_modal_dialog(dialog, "Check camera framing")
            # Kept for the status bar's Sources cell, for this camera only (PRD).
            result = dialog.advice.GetValue().strip()
            self._framing_result = (camera, result) if result else None
            if self._camera_mirrored != dialog.mirrored:
                self._checked_request = None
                self._camera_mirrored = dialog.mirrored
        finally:
            dialog.Destroy()
            self.camera_btn.SetFocus()

    def _request(self):
        index = self.target.GetSelection() - 1
        pair_requested = self._pair_mode()
        target = (
            self._targets[index] if 0 <= index < len(self._targets) and not pair_requested else None
        )
        pair = None
        if pair_requested:
            left, right = (choice.GetSelection() - 1 for _, choice in self.pair_fields)
            if left >= 0 and right >= 0 and left != right:
                target, left_identity = self._pair_options[left]
                right_target, right_identity = self._pair_options[right]
                pair = WindowPair(left_identity, right_identity, target.label, right_target.label)
        group_spec = self._window_groups.get(index)
        if group_spec:
            group_spec = self._kept_group(group_spec)  # Choose windows… may leave some out
        group = WindowGroup(group_spec[0], self.new_windows.GetValue()) if group_spec else None
        if group_spec and target:
            target = replace(target, label=group_spec[1][0])
        reader = self.reader_audio.GetSelection() - 1
        camera = self._selected_device(self.camera, self._cameras)
        microphone = self._chosen_microphone()
        return QuickCaptureRequest(
            CAPTURE_MODES[self.mode.GetSelection()],
            self._folder,
            target,
            self.mic.GetValue(),
            self._included_apps(),
            self._readers[reader] if reader >= 0 else None,
            self._window_identities.get(target.window_handle) if target else None,
            group,
            camera.label if camera else "",
            self._camera_mirrored,
            pair=pair,
            pair_requested=pair_requested,
            microphone_device=microphone.label if microphone else "",
            microphone_endpoint=microphone.identity if microphone else "",
            camera_selector=camera.identity if camera else "",
            require_named_microphone=True,
            microphone_channels=self._mic_channel_mode(),
            microphone_processing=self._mic_processing,
            microphone_level_db=percent_to_db(spin_value(self.mic_level)),
            system_audio=self.system_audio.GetValue() and self.mode.GetSelection() != 1,
            tracks=getattr(self, "_capture_tracks", "mix"),
            microphone_track=spin_value(self.mic_track),
            sound_format=getattr(self, "_capture_sound_format", "m4a"),
            window_recording=bool(getattr(self, "_capture_window_recording", False)),
        )

    def _show_selection(self):
        self._checked_request = None
        request = self._request()
        video = (
            request.target.label
            if request.target and request.mode != "audio"
            else (
                "No picture"
                if request.mode == "audio"
                else ("Camera-only video" if request.camera_device else "No video source chosen")
            )
        )
        if request.mode != "audio" and request.pair_requested:
            if request.pair:
                video = (
                    f"Two windows side by side. Left: {request.pair.left_label}. "
                    f"Right: {request.pair.right_label}. Other windows are not selected"
                )
            else:
                video = "Two windows side by side. Choose a different window for each slot"
        camera = request.camera_device if request.mode != "audio" else ""
        camera_status = (
            f"{camera}, presenter inset at bottom right"
            if camera and request.target
            else camera or "off"
        )
        group_spec = self._window_groups.get(self.target.GetSelection() - 1)
        if request.mode != "audio" and group_spec:
            kept = self._kept_group(group_spec)[1]
            left = len(group_spec[1]) - len(kept)
            video += (
                ". Reviewed windows: "
                + ", ".join(kept)
                + (f" ({left} left out)" if left else "")
                + ". Outside the selected app, the video is black"
            )
        microphone = (
            request.microphone_device or "on but no device selected"
            if request.microphone and request.mode != "video"
            else "off"
        )
        chosen = self._selected_device(self.mic_device, self._microphones)
        if (
            request.microphone
            and request.mode != "video"
            and chosen is not None
            and chosen.identity == WINDOWS_DEFAULT
        ):
            microphone = (
                f"Windows default, now {request.microphone_device}"
                if request.microphone_device
                else "Windows default, but no microphone is connected"
            )
        if request.microphone and request.mode != "video" and request.microphone_channels != "mix":
            microphone += ", " + dict(MIC_CHANNELS)[request.microphone_channels].lower()
        if request.microphone and request.mode != "video":
            microphone += _at_level(request.microphone_level_db)
        app = (
            ", ".join(
                source.label + _at_level(source.level_db) for source in request.application_audio
            )
            if request.application_audio and request.mode != "video"
            else "none"
        )
        reader = (
            request.reader_audio.label
            if request.reader_audio and request.mode != "video"
            else "not included directly"
        )
        if request.system_audio:
            app, reader = "All system audio", "speech and notifications may be recorded"
        self._set_message(
            f"{video}. Camera: {camera_status}. Microphone {microphone}. "
            f"Application audio: {app}. Screen-reader audio: {reader}. "
            f"{_tracks_line(request)}"
            f"A microphone can pick up sound from nearby speakers.\nSave folder: {request.folder}",
            announce=False,
        )

    def _load_preset(self):
        # A preset cannot carry consent, even if reading it fails.
        self.system_audio.SetValue(False)
        value = read_json(self._preset, {})
        if not isinstance(value, dict):
            return
        mode = value.get("mode")
        if mode in CAPTURE_MODES:
            self.mode.SetSelection(CAPTURE_MODES.index(mode))
        self.mic.SetValue(value.get("microphone") is True)
        channels = [key for key, _ in MIC_CHANNELS]
        if value.get("microphone_channels") in channels:
            self.mic_channels.SetSelection(channels.index(value["microphone_channels"]))
        folder = value.get("folder")
        if isinstance(folder, str) and Path(folder).is_absolute():
            self._folder = Path(folder)

    def _save_preset(self):
        request = self._request()
        try:
            write_json_atomic(
                self._preset,
                {
                    "mode": request.mode,
                    "microphone": request.microphone and request.mode != "video",
                    "microphone_channels": request.microphone_channels,
                    "folder": str(request.folder),
                },
            )
        except OSError as error:
            self._set_message(f"Could not save the preset. {error}")
            return
        self._set_message(
            "Preset saved. Re-select your video and application audio sources when "
            "you next open Capture."
        )


def _at_level(level_db):
    """Words for a level someone set, such as " at 30 percent"; none at 100."""
    percent = db_to_percent(level_db)
    return "" if percent == 100 else f" at {percent} percent"


def _tracks_line(request):
    """Recording details with separate tracks: which source goes on which track."""
    from quill.core.demo_recording import SoundSource
    from quill.core.demo_tracks import describe_tracks

    if request.tracks == "mix" or request.mode == "video":
        return ""
    sources = []
    if request.microphone:
        label = request.microphone_device or "Microphone"
        sources.append(
            SoundSource("microphone", label, "microphone", track=request.microphone_track)
        )
    if request.system_audio:
        from quill.core.quick_capture import system_source

        sources.append(system_source())
    sources += list(request.application_audio)
    if request.reader_audio is not None:
        sources.append(request.reader_audio)
    kept = (
        "separate tracks only"
        if request.tracks == "separate"
        else "a mixed track and separate tracks"
    )
    return f"Sound: {kept}. {describe_tracks(sources)}. " if sources else ""
