"""QUILL Capture: a small, local-only native recorder."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import wx

from quill.apps.capture_accessibility import CaptureAccessibility, CaptureSettledSpeech
from quill.apps.capture_after_save import CaptureAfterSave
from quill.apps.capture_ai import CaptureAiMixin
from quill.apps.capture_app_audio import CaptureAppAudio, CaptureWhatsRecorded
from quill.apps.capture_app_menu import CaptureAppMenu
from quill.apps.capture_broadcast import CaptureBroadcastMixin
from quill.apps.capture_group_windows import CaptureGroupWindows
from quill.apps.capture_guided import CaptureGuidedSetup
from quill.apps.capture_layout import CaptureLayout
from quill.apps.capture_mic_monitor import CaptureMicMonitor
from quill.apps.capture_mix_list import CaptureMixList
from quill.apps.capture_pages import CapturePages
from quill.apps.capture_save_as import CaptureSaveAs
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
from quill.ui.whats_new import open_changelog, open_whats_new

REQUIRED_COMPONENTS = ("ffmpeg",)
_TITLE = "QUILL Capture"
_VERSION = "1.0.0"
_BUILD = 1
_MODES = CAPTURE_MODES


class CaptureFrame(
    CaptureSettledSpeech,
    AppShellFrame,
    CaptureAccessibility,
    CapturePages,
    CaptureLayout,
    CaptureSources,
    CaptureGroupWindows,
    CaptureAfterSave,
    CaptureSaveAs,
    CaptureAppAudio,
    CaptureMixList,
    CaptureAppMenu,
    CaptureMicMonitor,
    CaptureGuidedSetup,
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
        self._build_capture_window(home, home_layout)
        self._init_capture_status(home, home_layout)
        home.SetSizer(home_layout)
        from quill.apps.capture_tray import CaptureTray

        self._capture_tray = CaptureTray(self)
        self._setup_menu()
        self._init_capture_accessibility()
        self._init_capture_save()
        from quill.core import capture_surface_help
        from quill.ui import app_context_help

        # F1: Capture's authored purposes lead every answer (GATE-CAPTURE-HELP);
        # the shell activated the generic resolver.
        app_context_help.activate(capture_surface_help.purpose_for_title)
        app_context_help.register_guide_route(
            lambda title: title.startswith(_TITLE),
            "Open QUILL Capture User Guide",
            lambda: self._open_document("userguide"),
        )
        self.bind_app_close(self._close)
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
        wx.CallAfter(self._offer_guided_setup)

    def _setup_menu(self):
        from quill.ui.family_backup_commands import family_backup_handlers

        back_up_family, restore_family = family_backup_handlers(
            self.frame,
            app_key="capture",
            app_name=_TITLE,
            announce=self._announce,
            show_modal=self._show_modal_dialog,
        )
        menu_bar = wx.MenuBar()
        self._command_items = []
        items = {}
        for caption, actions in (
            (
                "&File",
                (
                    *self._save_rows(),
                    ("folder", "Choose save &folder", self._choose_folder, self.folder_btn),
                    ("preset", "Save choices as &preset", self._save_preset, self.preset_btn),
                    ("play", "P&lay last file", self._play, self.play_btn),
                    *self._after_save_rows(),
                    ("output_folder", "&Open save folder", self._open_output_folder, None),
                    (
                        "family_backup",
                        self._menu_label("Back &Up Family Settings...", "capture.family_backup"),
                        back_up_family,
                        None,
                    ),
                    (
                        "family_restore",
                        self._menu_label("Res&tore Family Settings...", "capture.family_restore"),
                        restore_family,
                        None,
                    ),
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
                    ("details", "Recording &details", lambda: self._reveal(self.details), None),
                    ("options", "&Options\tAlt+O", self._go_to_options, None),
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
                    ("record", "Rec&ord", self._record_from_window, self.record_btn),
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
            (
                "Mi&x",
                (
                    *self._mix_rehearsal.menu_rows(),
                    ("hear_mic", self._hear_label(), self._toggle_hear_microphone, None),
                ),
            ),
            (
                "&Help",
                (
                    ("palette", "&Command Palette…\tCtrl+Shift+P", self.open_command_palette, None),
                    ("guided_setup", "&Guided Setup…", self._open_guided_setup, None),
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
                    # This version's own page, by the family's one rule, and
                    # every version's changes beside it (quill.ui.whats_new).
                    (
                        "whats_new",
                        "&What's New…	Ctrl+Shift+F1",
                        lambda: open_whats_new("capture", _TITLE, self._announce, host=self),
                        None,
                    ),
                    (
                        "changelog",
                        "C&hangelog…	Alt+Shift+F12",
                        lambda: open_changelog("capture", _TITLE, self._announce),
                        None,
                    ),
                    ("check_updates", "Check &for Updates…", self._check_updates, None),
                    # The family's messages for Capture (qv.md, Q-N2).
                    ("family_news", "Fa&mily News…\tCtrl+Alt+PageDown", self._family_news, None),
                    ("repeat", "&Repeat last announcement", self.repeat_last_announcement, None),
                ),
            ),
        ):
            menu = wx.Menu()
            for key, title, action, control in actions:
                item = items[key] = menu.Append(wx.ID_ANY, title)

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
        from quill.ui.menu_lifetime import replace_menu_bar

        replace_menu_bar(self.frame, menu_bar)  # and destroy the old bar
        self._add_save_alias(items)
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

    def _family_news(self) -> None:
        from quill.ui.family_news import open_family_news

        open_family_news(self, app_key="capture")

    def _check_updates(self) -> None:
        from quill.core.capture_updates import APP_KEY, REPOSITORY, load_capture_releases
        from quill.core.quillville.signs import is_lit
        from quill.core.release_catalog import installed_version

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
        if not is_lit(APP_KEY):  # its signs: a signed, published release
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
        self._mode_visibility()
        self._hearing_follows_state()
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
        self._stop_hearing()
        self._find_timer.Stop()
        self._capture_close(event)


def main() -> int:
    from quill.core.net import configure_ssl_trust

    configure_ssl_trust()
    from quill.core.data_location import apply_pending_at_launch, apply_pending_family_restore
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness
    from quill.stability.logging_config import configure_logging
    from quill.stability.safe_mode import should_enable_safe_mode
    from quill.ui.family_backup_commands import hold_running_marker

    # Dedicated installed, portable and batch-test profiles must not migrate
    # the family profile. A direct source-module launch still shares it. A
    # packaged Capture still writes a family restore that is ready.
    if getattr(sys, "frozen", False):
        apply_pending_family_restore()
    elif not os.environ.get("QUILL_DATA_DIR"):
        apply_pending_at_launch()
    listener = configure_logging(app_data_dir() / "logs")
    try:
        enable_dpi_awareness()
        app = wx.App()
        window = CaptureFrame(safe_mode=should_enable_safe_mode(sys.argv[1:], os.environ))
        window._log_listener = listener
        window._running_marker = hold_running_marker("capture")
        window.frame.Show()
        app.MainLoop()
    finally:
        listener.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
