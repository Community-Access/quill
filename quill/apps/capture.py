"""QUILL Capture: a small, local-only native recorder."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.apps.capture_accessibility import CaptureAccessibility, CaptureSettledSpeech
from quill.apps.capture_after_save import CaptureAfterSave
from quill.apps.capture_ai import CaptureAiMixin
from quill.apps.capture_app_audio import CaptureAppAudio, CaptureWhatsRecorded
from quill.apps.capture_broadcast import CaptureBroadcastMixin
from quill.apps.capture_group_windows import CaptureGroupWindows
from quill.apps.capture_sources import CaptureSources
from quill.apps.capture_status import CaptureStatus
from quill.apps.capture_transport import CaptureTransport
from quill.core.capture_devices import load_hidden_devices
from quill.core.capture_documents import DOCUMENTS, TITLES, document_candidates
from quill.core.capture_preferences import CAPTURE_HOTKEY_NAMES
from quill.core.paths import app_data_dir
from quill.core.quick_capture import CAPTURE_MODES
from quill.core.storage import read_json
from quill.ui.app_shell import AppShellFrame
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name

REQUIRED_COMPONENTS = ("ffmpeg",)
_TITLE = "QUILL Capture"
_VERSION = "0.1.0"
_BUILD = 1
_MODES = CAPTURE_MODES


class CaptureFrame(
    CaptureSettledSpeech,
    AppShellFrame,
    CaptureAccessibility,
    CaptureSources,
    CaptureGroupWindows,
    CaptureAfterSave,
    CaptureAppAudio,
    CaptureWhatsRecorded,
    CaptureStatus,
    CaptureTransport,
    CaptureAiMixin,
    CaptureBroadcastMixin,
):
    def __init__(self, *, safe_mode=False):
        self._init_app_shell(_TITLE, size=dip_size(None, 620, 500), safe_mode=safe_mode)
        self._init_capture_ai()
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
            widget.SetName(text)
            set_spoken_name(widget, text)
            widget.SetHelpText(help_text)
            return place(widget)

        def button(text, action, help_text):
            ctrl = place(wx.Button(panel, label=text))
            ctrl.SetHelpText(help_text)
            ctrl.Bind(wx.EVT_BUTTON, lambda _evt: action())
            return ctrl

        self.mode = label(
            "Recording mode",
            wx.Choice(panel, choices=["Audio only", "Video only", "Video and audio"]),
            "Use the arrow keys to choose whether to record sound, picture, or both.",
        )
        self.mode.SetSelection(2)
        self.target = label(
            "Screen source",
            wx.Choice(panel),
            "Choose a display, the full desktop, or no screen for camera-only video. "
            "Anything shown on the chosen display can be recorded.",
        )
        self.pair_fields = []
        for side in ("Left", "Right"):
            title = f"{side} window"
            caption = place(wx.StaticText(panel, label=title))
            choice = place(wx.Choice(panel))
            choice.SetName(title)
            set_spoken_name(choice, title)
            choice.SetHelpText(
                f"Choose the exact window to show on the {side.lower()}. Use a "
                "different window in each slot."
            )
            choice.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
            self.pair_fields.append((caption, choice))
        self._source_panel = panel
        self.camera = label(
            "Camera",
            wx.Choice(panel),
            "Off by default. Choose a camera for full video with no screen, or to "
            "add a presenter inset to a screen recording.",
        )
        self.camera.Set(["No camera"])
        self.camera.SetSelection(0)
        self.camera.Bind(wx.EVT_CHOICE, self._choose_camera)
        self.new_windows = place(wx.CheckBox(panel, label="Include new windows from this app"))
        self.new_windows.SetHelpText(
            "Off by default. Only new windows in a reviewed app process can join. "
            "A new process must be reviewed separately."
        )
        self.new_windows.Bind(wx.EVT_CHECKBOX, lambda _evt: self._show_selection())
        self.group_btn = button(
            "Choose &windows…", self._choose_group_windows, "Leave out some of this app's windows."
        )
        self.mic = place(wx.CheckBox(panel, label="Include microphone"))
        self.mic.SetHelpText(
            "Off by default. Select to include sound picked up by your microphone."
        )
        self.mic_device = label(
            "Microphone device",
            wx.Choice(panel, choices=["Choose a microphone"]),
            "Choose a microphone, or Windows default microphone for whichever one Windows "
            "has as its default when you press Check. Capture never switches on its own.",
        )
        self.mic_device.SetSelection(0)
        self.mic_device.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.camera.Bind(wx.EVT_CONTEXT_MENU, self._device_context)
        self.mic_device.Bind(wx.EVT_CONTEXT_MENU, self._device_context)
        self._build_mic_controls(label, button)
        self._build_audio_mix(panel, label, place, button)
        self.reader_audio = label(
            "Screen-reader audio",
            wx.Choice(panel),
            "Optional. Use only when your screen-reader speech should be part of "
            "the demonstration.",
        )
        self.reader_audio.Bind(wx.EVT_CHOICE, lambda _evt: self._show_selection())
        self.mode.Bind(wx.EVT_CHOICE, lambda _evt: self._set_mode())
        self.target.Bind(wx.EVT_CHOICE, self._choose_target)
        self.mic.Bind(wx.EVT_CHECKBOX, lambda _evt: self._show_selection())
        self.refresh_btn = button(
            "R&efresh sources",
            self._refresh_sources,
            "Refresh displays; you will need to confirm your selection again.",
        )
        self.folder_btn = button(
            "Chan&ge save folder",
            self._choose_folder,
            "Choose a local folder. Nothing is uploaded.",
        )
        self.preset_btn = button(
            "Save choices as pre&set",
            self._save_preset,
            "Save mode, microphone choice and folder locally. Never save process "
            "IDs or reuse them.",
        )

        self.camera_btn = button(
            "Check C&amera Framing",
            self._camera_check,
            "Look or listen for face-in-view directions. Nothing is recorded or sent online.",
        )
        self.check_btn = button(
            "&Check", self._check, "Test the chosen sources and review what will be recorded."
        )
        self.trial_btn = button(
            "Five-sec&ond rehearsal",
            lambda: self._start(rehearsal=True),
            "Record locally for five seconds, then use Play last file to review.",
        )
        self.record_btn = button("Recor&d", self._start, "Start recording only the chosen sources.")
        self.mute_btn = button(
            "&Mute microphone",
            self._mute,
            "Mute or unmute the microphone without stopping the recording.",
        )
        self.pause_btn = button(
            "Pa&use",
            self._toggle_pause,
            "Pause or resume adding picture and sound to this recording.",
        )
        self.hide_btn = button(
            "Hide scree&n",
            self._hide,
            "Replace screen video with black during the recording. The microphone "
            "has its own control.",
        )
        self.stop_btn = button(
            "S&top and save", self._stop, "Stop capturing and write a playable recording."
        )
        self.discard_btn = button(
            "Discard &last rehearsal",
            self._discard_rehearsal,
            "Delete only the last rehearsal and its diagnostic files. This cannot "
            "delete a full recording.",
        )
        self._add_after_save_buttons(button)
        self.details = label(
            "Recording details",
            wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY),
            "Review the selected sources, live status and last result.",
        )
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

    def _setup_menu(self):
        menu_bar = wx.MenuBar()
        self._command_items = []
        for caption, actions in (
            (
                "&File",
                (
                    ("folder", "Choose save &folder", self._choose_folder, self.folder_btn),
                    ("preset", "Save choices as &preset", self._save_preset, self.preset_btn),
                    ("play", "P&lay last file", self._play, self.play_btn),
                    *self._after_save_rows(),
                    ("output_folder", "&Open save folder", self._open_output_folder, None),
                    (
                        "preferences",
                        "P&references…\tCtrl+,",
                        self._configure_capture_preferences,
                        None,
                    ),
                    ("exit", "E&xit", self.frame.Close, None),
                ),
            ),
            (
                "&View",
                (
                    ("status", "&Interactive status bar", self._focus_status_bar, None),
                    ("details", "Recording &details", lambda: self.details.SetFocus(), None),
                    *self._capture_tray.view_commands(),
                ),
            ),
            (
                "&Recording",
                (
                    (
                        "refresh",
                        "&Refresh capture sources",
                        self._refresh_sources,
                        self.refresh_btn,
                    ),
                    ("choose_sources", "&Focus capture sources", self._focus_sources, None),
                    ("check", "&Check sources", self._check, self.check_btn),
                    (
                        "camera_framing",
                        "Check C&amera Framing…",
                        self._camera_check,
                        self.camera_btn,
                    ),
                    (
                        "rehearse",
                        "Fi&ve-second rehearsal",
                        lambda: self._start(rehearsal=True),
                        self.trial_btn,
                    ),
                    (
                        "discard",
                        "&Discard last rehearsal",
                        self._discard_rehearsal,
                        self.discard_btn,
                    ),
                    ("record", "Rec&ord", self._start, self.record_btn),
                    ("global_start", "&Start recording a checked setup", self._global_start, None),
                    (
                        "global_rehearse",
                        "R&ehearse a checked setup",
                        lambda: self._global_start(rehearsal=True),
                        None,
                    ),
                    ("pause_resume", "Pa&use or resume", self._toggle_pause, self.pause_btn),
                    (
                        "recording_report",
                        "A&nnounce recording status",
                        self._recording_report,
                        None,
                    ),
                    ("hide", "&Toggle screen privacy", self._hide, self.hide_btn),
                    (
                        "hide_screen",
                        "&Hide screen picture",
                        lambda: self._hide(True),
                        self.hide_btn,
                    ),
                    (
                        "show_screen",
                        "Sho&w screen picture",
                        lambda: self._hide(False),
                        self.hide_btn,
                    ),
                    ("mute", "Toggle &microphone mute", self._mute, self.mute_btn),
                    ("mute_apps", self._mute_apps_label(), self._mute_all_apps, None),
                    ("mark", self._mark_label(), self._mark, None),
                    ("stop", "Sto&p and save", self._stop_from_anywhere, self.stop_btn),
                    ("check_last_recording", self._check_last_label(), self._review_last, None),
                    ("whats_recorded", self._whats_recorded_label(), self._whats_recorded, None),
                    (
                        "global_hotkeys",
                        "&Global Recording Shortcuts…",
                        self._configure_capture_hotkeys,
                        None,
                    ),
                    ("recording_sounds", "Record&ing Sounds…", self._configure_capture_cues, None),
                ),
            ),
            ("Mi&x", self._mix_rehearsal.menu_rows()),
            (
                "&Help",
                (
                    ("palette", "&Command Palette…\tCtrl+Shift+P", self.open_command_palette, None),
                    *(
                        (
                            stem,
                            self._document_menu_label(stem, title)
                            + (f"\t{shortcut}" if shortcut else ""),
                            lambda stem=stem: self._open_document(stem),
                            None,
                        )
                        for stem, title, shortcut in DOCUMENTS
                    ),
                    ("check_updates", "Check &for Updates…", self._check_updates, None),
                    ("repeat", "&Repeat last announcement", self.repeat_last_announcement, None),
                ),
            ),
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
                    command_id,
                    title_text.replace("&", ""),
                    invoke,
                    keybinding=shortcut or None,
                    feature_id="core.accessibility",
                )
                if command_id in CAPTURE_HOTKEY_NAMES or key == "hide":
                    self.commands.register_non_repeatable(command_id)
                if control is not None:
                    self._command_items.append((item, control))
            menu_bar.Append(menu, caption)
        self._insert_capture_broadcast_menu(menu_bar)
        self._insert_capture_ai_menu(menu_bar)
        self.frame.SetMenuBar(menu_bar)
        self._post_menu_speech_for().watch(self.frame)

    @staticmethod
    def _document_menu_label(stem, title):
        # Do not add ampersands to the actual accessible document titles.
        access = {"userguide": "U", "keyboard-reference": "K", "release-notes": "L"}.get(stem)
        if access is None:
            return title
        index = title.casefold().index(access.casefold())
        return title[:index] + "&" + title[index:]

    def _open_document(self, stem: str) -> None:
        from quill.core.app_folders import app_folders

        self.open_app_document(
            document_candidates(
                stem,
                app_roots=tuple(app_folders()),
                repo_root=Path(__file__).resolve().parents[2],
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
        if self.mode.GetSelection() == 1:
            self.system_audio.SetValue(False)
        self._enable_controls()
        self._show_selection()

    def _pair_mode(self):
        return self._pair_index is not None and self.target.GetSelection() == self._pair_index

    def _choose_target(self, _event=None):
        self._reset_group()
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
        idle = self._session is None and not self._busy and not self._broadcasting()
        for item in (
            self.mode,
            self.refresh_btn,
            self.folder_btn,
            self.preset_btn,
            self.check_btn,
            self.trial_btn,
            self.record_btn,
        ):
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
        self._enable_group(idle and mode != "audio")
        self.camera.Enable(idle and mode != "audio")
        self.camera_btn.Enable(idle and mode != "audio" and self.camera.GetSelection() > 0)
        self.mic.Enable(idle and mode != "video")
        self.mic_device.Enable(idle and mode != "video")
        self._enable_mic_controls(idle and mode != "video", mode != "video")
        self._enable_app_audio(idle and mode != "video")
        self._mix_rehearsal.enable(idle and mode != "video")
        paused = self._session is not None and self._session.paused
        self.pause_btn.SetLabel("Res&ume" if paused else "Pa&use")
        self.pause_btn.Enable(
            self._session is not None and not self._busy and self._active_rehearsal is None
        )
        self.stop_btn.Enable(self._session is not None and not self._busy)
        self.mute_btn.Enable(
            self._session is not None
            and not paused
            and not self._busy
            and self.mic.GetValue()
            and mode != "video"
        )
        if self._session is not None:
            self._hidden = self._session.picture_hidden
            self.hide_btn.SetLabel("Show scree&n" if self._hidden else "Hide scree&n")
        self.hide_btn.Enable(
            self._session is not None
            and not paused
            and not self._busy
            and mode != "audio"
            and self.target.GetSelection() > 0
        )
        self._enable_after_save(idle)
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

    def _choose_folder(self):
        dialog = wx.DirDialog(self.frame, "Choose the save folder", str(self._folder))
        try:
            if self._show_modal_dialog(dialog, "Choose the save folder") == wx.ID_OK:
                self._folder = Path(dialog.GetPath())
                self._show_selection()
        finally:
            dialog.Destroy()

    def _close(self, event):
        self._capture_close(event)


def main() -> int:
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()
    from quill.core.data_location import apply_pending_at_launch
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.logging_config import configure_logging
    from quill.stability.safe_mode import should_enable_safe_mode

    # Dedicated installed, portable and batch-test profiles must not migrate
    # the family profile. A direct source-module launch still shares it.
    if not getattr(sys, "frozen", False) and not os.environ.get("QUILL_DATA_DIR"):
        apply_pending_at_launch()
    listener = configure_logging(app_data_dir() / "logs")
    try:
        enable_dpi_awareness()
        app = wx.App()
        window = CaptureFrame(safe_mode=should_enable_safe_mode(sys.argv[1:], os.environ))
        window._log_listener = listener
        window.frame.Show()
        app.MainLoop()
    finally:
        listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
