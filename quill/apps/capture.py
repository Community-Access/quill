"""QUILL Capture: a small, local-only native recorder."""
from __future__ import annotations

import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path
from tempfile import mkdtemp

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.apps.capture_accessibility import CaptureAccessibility
from quill.core.capture_devices import (
    dump_hidden_devices, load_hidden_devices, restore_selection, visible_devices,
)
from quill.core.capture_documents import DOCUMENTS, TITLES, document_candidates
from quill.core.capture_preferences import CAPTURE_HOTKEY_NAMES
from quill.core.capture_window_group import WindowGroup, WindowPair
from quill.core.paths import app_data_dir
from quill.core.quick_capture import QuickCaptureRequest, build_plan
from quill.core.storage import read_json, write_json_atomic
from quill.ui.app_shell import AppShellFrame
from quill.ui.spoken_name import set_spoken_name

REQUIRED_COMPONENTS = ("ffmpeg",)
_TITLE = "QUILL Capture"
_VERSION = "0.1.0"
_BUILD = 1
_MODES = ("audio", "video", "both")


class CaptureFrame(AppShellFrame, CaptureAccessibility):
    def __init__(self, *, safe_mode=False):
        self._init_app_shell(_TITLE, size=(620, 500), safe_mode=safe_mode)
        self._session = None
        self._busy = False
        self._path: Path | None = None
        self._muted = False
        self._hidden = False
        self._targets = []
        self._window_groups = {}
        self._window_identities = {}
        self._pair_options = []
        self._pair_index = None
        self._pending_stop = ""
        self._record_starting = False
        self._checked_request = None
        self._rehearsal_folder = app_data_dir() / "capture-rehearsals"
        self._active_rehearsal: Path | None = None
        self._last_rehearsal: Path | None = None
        self._preset = app_data_dir() / "capture-preset.json"
        self._apps = []
        self._readers = []
        self._cameras = []
        self._microphones = []
        self._device_inventory = []
        self._device_refresh_running = False
        self._devices_dialog_open = False
        self._devices_closed = False
        self._device_visibility_path = app_data_dir() / "capture-device-visibility.json"
        self._hidden_devices = load_hidden_devices(read_json(self._device_visibility_path, []))
        self._camera_mirrored = False
        self._folder = app_data_dir() / "capture-recordings"
        home = wx.Panel(self.frame)
        home_layout = wx.BoxSizer(wx.VERTICAL)
        panel = ScrolledPanel(home)
        layout = wx.BoxSizer(wx.VERTICAL)

        def place(widget):
            layout.Add(widget, 0, wx.EXPAND | wx.ALL, 5)
            return widget

        def label(text, widget, help_text):
            place(wx.StaticText(panel, label=text))
            set_spoken_name(widget, text)
            widget.SetHelpText(help_text)
            return place(widget)

        def button(text, action, help_text):
            ctrl = place(wx.Button(panel, label=text))
            ctrl.SetHelpText(help_text)
            ctrl.Bind(wx.EVT_BUTTON, lambda _evt: action())
            return ctrl

        self.mode = label("Recording mode", wx.Choice(panel, choices=["Audio only", "Video only", "Video and audio"]), "Use the arrow keys to choose whether to record sound, picture, or both.")
        self.mode.SetSelection(2)
        self.target = label(
            "Screen source", wx.Choice(panel),
            "Choose a display, the full desktop, or no screen for camera-only video. "
            "Private-window choices are developer-only experiments.",
        )
        self.pair_fields = []
        for side in ("Left", "Right"):
            title = f"{side} window"
            caption = place(wx.StaticText(panel, label=title))
            choice = place(wx.Choice(panel))
            set_spoken_name(choice, title)
            choice.SetHelpText(f"Choose the exact window to show on the {side.lower()}. Use a different window in each slot.")
            choice.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
            self.pair_fields.append((caption, choice))
        self._source_panel = panel
        self.camera = label(
            "Camera", wx.Choice(panel),
            "Off by default. Choose a camera for full video with no screen, or to add a presenter inset to a screen recording.",
        )
        self.camera.Set(["No camera"])
        self.camera.SetSelection(0)
        self.camera.Bind(wx.EVT_CHOICE, self._choose_camera)
        self.new_windows = place(wx.CheckBox(panel, label="Include new windows from this app"))
        self.new_windows.SetHelpText("Off by default. Only new windows in a reviewed app process can join. A new process must be reviewed separately.")
        self.new_windows.Bind(wx.EVT_CHECKBOX, lambda _evt: self._show_selection())
        self.mic = place(wx.CheckBox(panel, label="Include microphone"))
        self.mic.SetHelpText("Off by default. Select to include sound picked up by your microphone.")
        self.mic_device = label(
            "Microphone device", wx.Choice(panel, choices=["Choose a microphone"]),
            "Choose a named microphone. Capture does not switch to the Windows default.",
        )
        self.mic_device.SetSelection(0)
        self.mic_device.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.camera.Bind(wx.EVT_CONTEXT_MENU, self._device_context)
        self.mic_device.Bind(wx.EVT_CONTEXT_MENU, self._device_context)
        self.app_audio = label("Application audio", wx.Choice(panel), "Choose one running audio process. If it isn't listed, let it play a sound and refresh.")
        self.reader_audio = label("Screen-reader audio", wx.Choice(panel), "Optional. Use only when your screen-reader speech should be part of the demonstration.")
        self.app_audio.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.reader_audio.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.mode.Bind(wx.EVT_CHOICE, lambda _evt: self._set_mode())
        self.target.Bind(wx.EVT_CHOICE, self._choose_target)
        self.mic.Bind(wx.EVT_CHECKBOX, lambda _evt: self._show_selection())
        self.refresh_btn = button("&Refresh sources", self._refresh_sources, "Refresh displays; you will need to confirm your selection again.")
        self.folder_btn = button("Change save &folder", self._choose_folder, "Choose a local folder. Nothing is uploaded.")
        self.preset_btn = button("Save choices as &preset", self._save_preset, "Save mode, microphone choice and folder locally. Never save process IDs or reuse them.")

        self.camera_btn = button("Check Camera &Framing", self._camera_check, "Look or listen for face-in-view directions. Nothing is recorded or sent online.")
        self.check_btn = button("&Check", self._check, "Test the chosen sources and review what will be recorded.")
        self.trial_btn = button("Five-second &rehearsal", lambda: self._start(rehearsal=True), "Record locally for five seconds, then use Play last file to review.")
        self.record_btn = button("&Record", self._start, "Start recording only the chosen sources.")
        self.mute_btn = button("&Mute microphone", self._mute, "Mute or unmute the microphone without stopping the recording.")
        self.pause_btn = button("P&ause", self._toggle_pause, "Pause or resume adding picture and sound to this recording.")
        self.hide_btn = button("&Hide screen", self._hide, "Replace screen video with black during the recording. The microphone has its own control.")
        self.stop_btn = button("&Stop and save", self._stop, "Stop capturing and write a playable recording.")
        self.discard_btn = button("&Discard last rehearsal", self._discard_rehearsal, "Delete only the last rehearsal and its diagnostic files. This cannot delete a full recording.")
        self.play_btn = button("&Play last file", self._play, "Open the most recent saved result in the system player.")
        self.details = label("Recording details", wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY), "Review the selected sources, live status and last result.")
        panel.SetSizer(layout)
        panel.SetupScrolling(scroll_x=False, scroll_y=True)
        home_layout.Add(panel, 1, wx.EXPAND)
        self._init_capture_status(home, home_layout)
        home.SetSizer(home_layout)
        from quill.apps.capture_tray import CaptureTray

        self._capture_tray = CaptureTray(self)
        self._setup_menu()
        self._init_capture_accessibility()
        from quill.ui import app_context_help

        app_context_help.register_guide_route(
            lambda title: title.startswith(_TITLE),
            "Open QUILL Capture User Guide",
            lambda: self._open_document("userguide"),
        )
        self.frame.Bind(wx.EVT_CLOSE, self._close)
        self._load_preset()
        self._enable_controls()
        self._refresh_sources()
        self._devices_timer = None
        if sys.platform == "win32":
            self._devices_timer = wx.Timer(self.frame)
            self.frame.Bind(wx.EVT_TIMER, self._refresh_capture_devices, self._devices_timer)
            self._devices_timer.Start(6000)
        self._reload_global_hotkeys()
        self.mode.SetFocus()

    def _init_capture_status(self, parent, layout):
        from quill.ui.workbench_status_bar import StatusCell, WorkbenchStatusBar

        self._capture_status = WorkbenchStatusBar(
            self.frame, parent,
            (
                StatusCell(
                    "recording", "Recording", self._recording_status,
                    "Whether Capture is ready, working or recording. Enter opens the recording controls.",
                    self._focus_recording_control,
                    lambda: tuple(
                        (label, action) for control, label, action in (
                            (self.record_btn, "Record", self._start),
                            (self.pause_btn, self.pause_btn.GetLabel().replace("&", ""), self._toggle_pause),
                            (self.stop_btn, "Stop and save", self._stop),
                            (self.check_btn, "Check sources", self._check),
                        ) if control.IsEnabled()
                    ),
                ),
                StatusCell(
                    "source", "Sources", self._source_status,
                    "The selected screen and camera. Enter goes to your source choices or their read-only details.",
                    self._focus_sources,
                    lambda: tuple(
                        (label, action) for control, label, action in (
                            (self.refresh_btn, "Refresh capture sources", self._refresh_sources),
                            (self.camera_btn, "Check camera framing", self._camera_check),
                        ) if control.IsEnabled()
                    ),
                ),
                StatusCell(
                    "privacy", "Privacy", self._privacy_status,
                    "The current screen, camera and microphone choices. Enter lists available privacy actions.",
                    menu=lambda: tuple(
                        (control.GetLabel().replace("&", ""), action) for control, action in (
                            (self.hide_btn, self._hide),
                            (self.mute_btn, self._mute),
                        ) if control.IsEnabled()
                    ),
                ),
                StatusCell(
                    "saved", "Saved", self._output_status,
                    "The most recent saved recording or the configured save folder. Enter opens that folder.",
                    self._open_output_folder,
                    lambda: (("Open recording folder", self._open_output_folder),)
                    + (("Play last file", self._play),) if self.play_btn.IsEnabled()
                    else (("Open save folder", self._open_output_folder),),
                ),
            ),
            copy_text=self._copy_to_clipboard,
            show_help=lambda cell: self._show_message_box(cell.help, f"Status bar help: {cell.name}"),
            label_limit=23,
        )
        layout.Add(self._capture_status.panel, 0, wx.EXPAND | wx.ALL, 5)
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._status_key)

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
        if self._busy:
            return "Working"
        if self._session is None:
            return "Ready"
        return "Paused" if self._session.paused else "Active"

    def _source_status(self):
        request = self._request()
        if request.mode == "audio":
            return "Audio only"
        screen = request.target.label if request.target else "No screen"
        if request.group is not None:
            screen = f"App group, {len(request.group.windows)} reviewed windows"
        if request.pair_requested:
            screen = "Two windows selected" if request.pair else "Two windows; selection incomplete"
        return f"{screen}; camera {request.camera_device}" if request.camera_device else screen

    def _privacy_status(self):
        if self._session is not None and self._session.paused:
            return "Paused: no picture or sound is being added"
        request = self._request()
        microphone = "on" if request.microphone and request.mode != "video" else "off"
        if self._muted and self._session is not None:
            microphone = "muted"
        screen = "hidden" if self._hidden and self._session is not None else (
            "selected" if request.target and request.mode != "audio" else "off"
        )
        camera = "on" if request.camera_device and request.mode != "audio" else "off"
        return f"Screen {screen}; camera {camera}; microphone {microphone}"

    def _output_status(self):
        return self._path.name if self._path else str(self._folder)

    def _open_output_folder(self):
        folder = self._path.parent if self._path else self._folder
        try:
            if not folder.is_dir():
                self._announce(f"The save folder does not exist yet: {folder}")
                return
            if sys.platform == "win32":
                os.startfile(folder)
        except OSError as error:
            self._announce(f"Could not open the recording folder. {error}")

    def _focus_recording_control(self):
        control = self.stop_btn if self.stop_btn.IsEnabled() else self.record_btn
        (control if control.IsEnabled() else self.details).SetFocus()

    def _focus_sources(self):
        control = self.target if self.target.IsEnabled() else self.mode
        (control if control.IsEnabled() else self.details).SetFocus()

    def _setup_menu(self):
        menu_bar = wx.MenuBar()
        self._command_items = []
        for caption, actions in (
            ("&File", (
                ("folder", "Choose save folder", self._choose_folder, self.folder_btn),
                ("preset", "Save choices as preset", self._save_preset, self.preset_btn),
                ("play", "Play last file", self._play, self.play_btn),
                ("output_folder", "Open save folder", self._open_output_folder, None),
                ("preferences", "Preferences…\tCtrl+,", self._configure_capture_preferences, None),
                ("exit", "Exit", self.frame.Close, None),
            )),
            ("&View", (
                ("status", "Interactive status bar", self._focus_status_bar, None),
                ("details", "Recording details", lambda: self.details.SetFocus(), None),
                *self._capture_tray.view_commands(),
            )),
            ("&Recording", (
                ("refresh", "Refresh capture sources", self._refresh_sources, self.refresh_btn),
                ("choose_sources", "Focus capture sources", self._focus_sources, None),
                ("check", "Check sources", self._check, self.check_btn),
                ("camera_framing", "Check Camera Framing…", self._camera_check, self.camera_btn),
                ("rehearse", "Five-second rehearsal", lambda: self._start(rehearsal=True), self.trial_btn),
                ("discard", "Discard last rehearsal", self._discard_rehearsal, self.discard_btn),
                ("record", "Record", self._start, self.record_btn),
                ("global_start", "Start recording a checked setup", self._global_start, None),
                ("global_rehearse", "Rehearse a checked setup", lambda: self._global_start(rehearsal=True), None),
                ("pause_resume", "Pause or resume", self._toggle_pause, self.pause_btn),
                ("recording_report", "Announce recording status", self._recording_report, None),
                ("hide", "Toggle screen privacy", self._hide, self.hide_btn),
                ("hide_screen", "Hide screen picture", lambda: self._hide(True), self.hide_btn),
                ("show_screen", "Show screen picture", lambda: self._hide(False), self.hide_btn),
                ("mute", "Toggle microphone mute", self._mute, self.mute_btn),
                ("stop", "Stop and save", self._stop_from_anywhere, self.stop_btn),
                ("global_hotkeys", "Global Recording Shortcuts…", self._configure_capture_hotkeys, None),
                ("recording_sounds", "Recording Sounds…", self._configure_capture_cues, None),
            )),
            ("&Help", (
                ("palette", "Command Palette…\tCtrl+Shift+P", self.open_command_palette, None),
                *(
                    (stem, title + (f"\t{shortcut}" if shortcut else ""), lambda stem=stem: self._open_document(stem), None)
                    for stem, title, shortcut in DOCUMENTS
                ),
                ("check_updates", "Check for Updates…", self._check_updates, None),
                ("repeat", "Repeat last announcement", self.repeat_last_announcement, None),
            )),
        ):
            menu = wx.Menu()
            for key, title, action, control in actions:
                item = menu.Append(wx.ID_ANY, title)

                def invoke(action=action, control=control, key=key):
                    if key == "stop" or control is None or control.IsEnabled():
                        action()
                    else:
                        self._announce("Not available in the current recording state.")

                self.frame.Bind(wx.EVT_MENU, lambda _event, invoke=invoke: invoke(), item)
                title_text, _separator, shortcut = title.partition("\t")
                command_id = "app.command_palette" if key == "palette" else f"capture.{key}"
                self.commands.try_register(
                    command_id, title_text, invoke,
                    keybinding=shortcut or None, feature_id="core.accessibility",
                )
                if command_id in CAPTURE_HOTKEY_NAMES or key == "hide":
                    self.commands.register_non_repeatable(command_id)
                if control is not None:
                    self._command_items.append((item, control))
            menu_bar.Append(menu, caption)
        self.frame.SetMenuBar(menu_bar)

    def _open_document(self, stem: str) -> None:
        from quill.core.app_folders import app_folders

        self.open_app_document(
            document_candidates(
                stem, app_roots=tuple(app_folders()), repo_root=Path(__file__).resolve().parents[2],
            ),
            title=f"{_TITLE} {TITLES[stem]}",
            cache_name="capture-docs",
        )

    def _check_updates(self) -> None:
        from quill.core.capture_updates import APP_KEY, REPOSITORY, load_capture_releases
        from quill.core.release_catalog import installed_version, product

        if self._session is not None or self._busy:
            self._announce("Finish and save the recording before checking for updates.")
            return
        if not bool(getattr(sys, "frozen", False)) and not os.environ.get("QUILL_LAUNCHER_DIR"):
            self._show_message_box(
                "This is a source preview, not an installed QUILL Capture release. "
                "Use your QUILL source checkout to update this copy. No update was downloaded.",
                "Check for Updates",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        if not product(APP_KEY).released:
            self._show_message_box(
                "No signed QUILL Capture release has been published. Nothing was downloaded.",
                "Check for Updates",
                wx.OK | wx.ICON_INFORMATION,
            )
            return
        self.check_for_app_updates(
            repo_slug=REPOSITORY,
            current_version=installed_version(APP_KEY),
            app_key=APP_KEY,
            release_loader=load_capture_releases,
        )

    def _set_mode(self):
        self._enable_controls()
        self._show_selection()

    def _pair_mode(self):
        return self._pair_index is not None and self.target.GetSelection() == self._pair_index

    def _choose_target(self, _event=None):
        self.new_windows.SetValue(False)
        if not self._pair_mode():
            for _caption, choice in self.pair_fields:
                choice.SetSelection(0)
        self._enable_controls()
        self._show_selection()
        if self._pair_mode():
            self._announce("Choose a left and a right window. Tab to left window.")

    def _choose_camera(self, _event=None):
        self._camera_mirrored = False
        self._enable_controls()
        self._show_selection()

    def _enable_controls(self):
        idle = self._session is None and not self._busy
        for item in (self.mode, self.refresh_btn, self.folder_btn, self.preset_btn, self.check_btn, self.trial_btn, self.record_btn):
            item.Enable(idle)
        mode = _MODES[self.mode.GetSelection()]
        self.target.Enable(idle and mode != "audio")
        show_pair = mode != "audio" and self._pair_mode()
        if show_pair != self.pair_fields[0][1].IsShown():
            for caption, choice in self.pair_fields:
                caption.Show(show_pair)
                choice.Show(show_pair)
            self._source_panel.Layout()
            self._source_panel.FitInside()
        for _caption, choice in self.pair_fields:
            choice.Enable(idle and show_pair)
        self.new_windows.Enable(idle and mode != "audio" and self.target.GetSelection() - 1 in self._window_groups)
        self.camera.Enable(idle and mode != "audio")
        self.camera_btn.Enable(idle and mode != "audio" and self.camera.GetSelection() > 0)
        self.mic.Enable(idle and mode != "video")
        self.mic_device.Enable(idle and mode != "video")
        self.app_audio.Enable(idle and mode != "video")
        self.reader_audio.Enable(idle and mode != "video")
        paused = self._session is not None and self._session.paused
        self.pause_btn.SetLabel("&Resume" if paused else "P&ause")
        self.pause_btn.Enable(self._session is not None and not self._busy and self._active_rehearsal is None)
        self.stop_btn.Enable(self._session is not None and not self._busy)
        self.mute_btn.Enable(self._session is not None and not paused and not self._busy and self.mic.GetValue() and mode != "video")
        if self._session is not None:
            self._hidden = self._session.picture_hidden
            self.hide_btn.SetLabel("&Show screen" if self._hidden else "&Hide screen")
        self.hide_btn.Enable(self._session is not None and not paused and not self._busy and mode != "audio" and self.target.GetSelection() > 0)
        self.play_btn.Enable(idle and self._path is not None)
        self.discard_btn.Enable(idle and self._last_rehearsal is not None)
        for item, control in self._command_items:
            item.Enable(control.IsEnabled())
        self._capture_status.refresh()

    def _set_message(self, message, *, announce=True):
        self.details.ChangeValue(message)
        self._set_status(message.splitlines()[0])
        if announce:
            self._announce(message)
        self._capture_status.refresh()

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
                self._targets = [target for target in targets if target.kind in ("desktop", "display")]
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
                            tuple(window for _, window in entries), tuple(row.label for row, _ in entries)
                        )
                        self._targets.append(replace(target, label=f"All windows from {group_name} ({len(entries)} reviewed)"))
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
        labels = ["Choose a window", *(
            f"{index}. {target.label}" for index, (target, _) in enumerate(self._pair_options, start=1)
        )]
        for _caption, choice in self.pair_fields:
            choice.Set(labels)
            choice.SetSelection(0)
        self.target.Set(target_labels)
        self.target.SetSelection(0)
        self.new_windows.SetValue(False)
        self._enable_controls()
        self.app_audio.Set(["No app audio", *(source.label for source in self._apps)])
        self.app_audio.SetSelection(0)
        self.reader_audio.Set(["Do not include screen-reader audio", *(source.label for source in self._readers)])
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
        if (self._device_refresh_running or self._devices_dialog_open or self._busy
                or self._session is not None or self._devices_closed or sys.platform != "win32"):
            return
        self._device_refresh_running = True

        def work(**_kwargs):
            from quill.platform.windows.capture_devices import discover_capture_devices

            return discover_capture_devices()

        def ready(_task, result):
            self._device_refresh_running = False
            if self._devices_closed or self._devices_dialog_open or self._busy or self._session is not None:
                return
            devices, successful = result
            self._device_inventory = [
                item for item in self._device_inventory if item.kind not in successful
            ] + devices
            self._apply_device_visibility()

        def failed(_task, _error):
            self._device_refresh_running = False

        self._task_manager.submit("Refresh Capture devices", work, on_success=ready, on_failure=failed)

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
            self._set_message("A selected device is no longer available in Capture. No replacement was selected.")
        self._enable_controls()

    def _device_context(self, event):
        if self._busy or self._session is not None:
            return
        menu = wx.Menu()
        item = menu.Append(wx.ID_ANY, "Manage device visibility…")
        menu.Bind(wx.EVT_MENU, self._configure_capture_devices, item)
        try:
            event.GetEventObject().PopupMenu(menu)
        finally:
            menu.Destroy()

    def _configure_capture_devices(self, _event=None):
        if self._busy or self._session is not None:
            self._set_message("Finish the recording before changing device visibility.")
            return
        from quill.ui.capture_devices_dialog import CaptureDevicesDialog

        self._devices_dialog_open = True
        dialog = CaptureDevicesDialog(
            self.frame, self._device_inventory, self._hidden_devices, announce=self._announce,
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
            self.frame, ffmpeg, request.camera_selector or camera,
            device_label=camera,
            mirrored=self._camera_mirrored, announce=self._announce, app_name=_TITLE,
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
        target = self._targets[index] if 0 <= index < len(self._targets) and not pair_requested else None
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
            _MODES[self.mode.GetSelection()], self._folder, target, self.mic.GetValue(),
            self._apps[app] if app >= 0 else None,
            self._readers[reader] if reader >= 0 else None,
            self._window_identities.get(target.window_handle) if target else None,
            group,
            camera.label if camera else "",
            self._camera_mirrored,
            pair=pair, pair_requested=pair_requested,
            microphone_device=microphone.label if microphone else "",
            microphone_endpoint=microphone.identity if microphone else "",
            camera_selector=camera.identity if camera else "",
            require_named_microphone=True,
        )

    def _show_selection(self):
        self._checked_request = None
        request = self._request()
        video = request.target.label if request.target and request.mode != "audio" else (
            "No picture" if request.mode == "audio" else (
                "Camera-only video" if request.camera_device else "No video source chosen"
            )
        )
        if request.mode != "audio" and request.pair_requested:
            if request.pair:
                video = f"Two windows side by side. Left: {request.pair.left_label}. Right: {request.pair.right_label}. Other windows are not selected"
            else:
                video = "Two windows side by side. Choose a different window for each slot"
        camera = request.camera_device if request.mode != "audio" else ""
        camera_status = (
            f"{camera}, presenter inset at bottom right" if camera and request.target else camera or "off"
        )
        group_spec = self._window_groups.get(self.target.GetSelection() - 1)
        if request.mode != "audio" and group_spec:
            video += ". Reviewed windows: " + ", ".join(group_spec[1]) + ". Outside the selected app, the video is black"
        microphone = (
            request.microphone_device or "on but no device selected"
            if request.microphone and request.mode != "video" else "off"
        )
        app = request.application_audio.label if request.application_audio and request.mode != "video" else "none"
        reader = request.reader_audio.label if request.reader_audio and request.mode != "video" else "not included directly"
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
        if mode in _MODES:
            self.mode.SetSelection(_MODES.index(mode))
        self.mic.SetValue(value.get("microphone") is True)
        folder = value.get("folder")
        if isinstance(folder, str) and Path(folder).is_absolute():
            self._folder = Path(folder)

    def _save_preset(self):
        request = self._request()
        try:
            write_json_atomic(self._preset, {
                "mode": request.mode,
                "microphone": request.microphone and request.mode != "video",
                "folder": str(request.folder),
            })
        except OSError as error:
            self._set_message(f"Could not save the preset. {error}")
            return
        self._set_message("Preset saved. Re-select your video and application audio sources when you next open Capture.")

    def _choose_folder(self):
        dialog = wx.DirDialog(self.frame, "Choose the save folder", str(self._folder))
        try:
            if self._show_modal_dialog(dialog, "Choose the save folder") == wx.ID_OK:
                self._folder = Path(dialog.GetPath())
                self._show_selection()
        finally:
            dialog.Destroy()

    def _submit(self, name, worker, callback):
        self._busy = True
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
            self._enable_controls()
            self._set_message(f"{name} failed. {error}")
            if not self._session:
                self._pending_stop = ""
                if self._record_starting:
                    self._release_capture_stop()
                self._record_starting = False

        self._task_manager.submit(name, worker, on_success=ready, on_failure=failed)

    def _check(self):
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
            self._focus_if_active(self.details)

        self._submit("Check recording", work, ready)

    def _start(self, rehearsal=False):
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
            self._muted = False
            self._hidden = False
            self.hide_btn.SetLabel("&Hide screen")
            self.mute_btn.SetLabel("&Mute microphone")
            start = "Recording the five-second rehearsal." if rehearsal else "Recording. Use Stop and save when done."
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
            control.SetFocus()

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
                "Recording resumed." if resume
                else "Recording paused. No picture or audio is being added."
            )
            wx.CallAfter(self._focus_if_active, self.pause_btn)

        self._submit("Resume recording" if resume else "Pause recording", work, ready)

    def _mute(self):
        if self._session is not None and self._session.mute_microphone(not self._muted):
            self._muted = not self._muted
            self.mute_btn.SetLabel("&Unmute microphone" if self._muted else "&Mute microphone")
            self._set_message("Microphone muted." if self._muted else "Microphone is recording.")

    def _hide(self, hide=None):
        session = self._session
        if session is None or self._busy or session.paused or not self.hide_btn.IsEnabled():
            self._announce("Screen privacy is only available during an active screen recording.")
            return
        hidden = not self._hidden if hide is None else hide
        if hidden == self._hidden:
            self._announce("The screen is already hidden." if hidden else "The screen picture is already visible.")
            return
        self._set_message(
            "Hiding screen. Wait for confirmation before showing private content."
            if hidden else "Checking the display before restoring the picture."
        )

        def work(**_kwargs):
            session.set_picture_hidden(hidden)

        def ready(_result):
            self._hidden = hidden
            self.hide_btn.SetLabel("&Show screen" if hidden else "&Hide screen")
            microphone = "muted" if self._muted else ("recording" if self.mic.GetValue() and _MODES[self.mode.GetSelection()] != "video" else "not included")
            camera = "Camera inset remains enabled." if self._request().camera_device else "Camera off."
            self._set_message(f"Screen {'hidden' if hidden else 'recording'}. {camera} Microphone {microphone}.")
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
            self._set_message(result.sentence)
            self._focus_if_active(self.details)

        self._submit("Save recording", work, ready)

    def _remember_rehearsal(self, folder):
        self._last_rehearsal = folder
        self._enable_controls()

    def _discard_rehearsal(self):
        folder = self._last_rehearsal
        if folder is None:
            return
        if self._show_message_box(
            "Delete this rehearsal and its diagnostic files? Full recordings are not affected.",
            "Discard last rehearsal",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        ) != wx.YES:
            return

        def work(**_kwargs):
            root = self._rehearsal_folder.resolve(strict=True)
            if folder.is_symlink() or folder.resolve(strict=True).parent != root or not folder.name.startswith("rehearsal-"):
                raise ValueError("The rehearsal folder is no longer in the expected location.")
            shutil.rmtree(folder)

        def ready(_result):
            if self._path and self._path.parent == folder:
                self._path = None
            self._last_rehearsal = None
            self._set_message("Rehearsal discarded. Full recordings were not changed.")
            self.trial_btn.SetFocus()

        self._submit("Discard rehearsal", work, ready)

    def _play(self):
        if self._path is None:
            return
        try:
            os.startfile(self._path)
        except OSError as error:
            self._set_message(f"Could not open the recording. {error}")

    def _close(self, event):
        if self._session is not None or self._busy:
            if event.CanVeto():
                event.Veto()
                self._set_message("Finish saving before closing QUILL Capture.")
                return
        self._unregister_global_hotkeys()
        self._devices_closed = True
        if getattr(self, "_devices_timer", None):
            self._devices_timer.Stop()
        self._capture_tray.dispose()
        event.Skip()


def main() -> int:
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.safe_mode import should_enable_safe_mode

    enable_dpi_awareness()
    app = wx.App()
    window = CaptureFrame(safe_mode=should_enable_safe_mode(sys.argv[1:], os.environ))
    window.frame.Show()
    app.MainLoop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
