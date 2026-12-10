"""Source selection, device visibility and saved setup for QUILL Capture."""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

import wx

from quill.core.capture_devices import dump_hidden_devices, restore_selection, visible_devices
from quill.core.capture_window_group import WindowGroup, WindowPair
from quill.core.quick_capture import CAPTURE_MODES, QuickCaptureRequest
from quill.core.storage import read_json, write_json_atomic


class CaptureSources:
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
                if os.environ.get("QUILL_CAPTURE_TEST_WINDOW") == "1":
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
            from quill.platform.windows.quick_capture import selectable_audio

            try:
                self._apps, self._readers = selectable_audio()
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
        self.new_windows.SetValue(False)
        self._enable_controls()
        self.app_audio.Set(["No app audio", *(source.label for source in self._apps)])
        self.app_audio.SetSelection(0)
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
            from quill.platform.windows.capture_devices import discover_capture_devices

            return discover_capture_devices()

        def ready(_task, result):
            self._device_refresh_running = False
            if (
                self._devices_closed
                or self._devices_dialog_open
                or self._busy
                or self._session is not None
            ):
                return
            devices, successful = result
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
        group = WindowGroup(group_spec[0], self.new_windows.GetValue()) if group_spec else None
        if group_spec and target:
            target = replace(target, label=group_spec[1][0])
        app = self.app_audio.GetSelection() - 1
        reader = self.reader_audio.GetSelection() - 1
        camera = self._selected_device(self.camera, self._cameras)
        microphone = self._selected_device(self.mic_device, self._microphones)
        return QuickCaptureRequest(
            CAPTURE_MODES[self.mode.GetSelection()],
            self._folder,
            target,
            self.mic.GetValue(),
            self._apps[app] if app >= 0 else None,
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
            video += (
                ". Reviewed windows: "
                + ", ".join(group_spec[1])
                + ". Outside the selected app, the video is black"
            )
        microphone = (
            request.microphone_device or "on but no device selected"
            if request.microphone and request.mode != "video"
            else "off"
        )
        app = (
            request.application_audio.label
            if request.application_audio and request.mode != "video"
            else "none"
        )
        reader = (
            request.reader_audio.label
            if request.reader_audio and request.mode != "video"
            else "not included directly"
        )
        self._set_message(
            f"{video}. Camera: {camera_status}. Microphone {microphone}. "
            f"Application audio: {app}. Screen-reader audio: {reader}. "
            f"A microphone can pick up sound from nearby speakers.\nSave folder: {request.folder}",
            announce=False,
        )

    def _load_preset(self):
        value = read_json(self._preset, {})
        if not isinstance(value, dict):
            return
        mode = value.get("mode")
        if mode in CAPTURE_MODES:
            self.mode.SetSelection(CAPTURE_MODES.index(mode))
        self.mic.SetValue(value.get("microphone") is True)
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
