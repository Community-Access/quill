"""Native, searchable Capture settings, following QUILL Lite's category layout."""

from __future__ import annotations

import sys

import wx

from quill.core.demo_recording import SOUND_FORMATS
from quill.core.reported_save import saved
from quill.core.storage import write_json_atomic
from quill.ui.app_context_help import ensure_help_provider
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip
from quill.ui.preferences_search import install_preferences_search
from quill.ui.spoken_name import set_spoken_name


class CapturePreferencesDialog:
    """Edit in this window, or save and open a focused secondary settings tool."""

    def __init__(self, owner, *, category: str = "sounds"):
        # wx silently drops SetHelpText before a provider is installed.
        ensure_help_provider()
        self.owner = owner
        self._origin = wx.Window.FindFocus()
        self.dialog = wx.Dialog(
            owner.frame,
            title="QUILL Capture Preferences",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.dialog.SetHelpText(
            "Find a setting with Control F, or Tab to Preferences categories and "
            "use the Up and Down arrows. "
            "Settings on each page follow the categories in Tab order. Save "
            "applies changes; Cancel leaves unsaved changes alone."
        )
        self.after_close = None
        self._initial_cues = dict(owner._capture_cues)
        self._initial_tray = owner._capture_tray.minimize
        self._pages: dict[str, int] = {}
        self._checks = {}
        self.book = wx.Listbook(self.dialog, style=wx.BK_LEFT)
        self.book.SetName("Preferences categories")
        set_spoken_name(self.book, "Preferences categories")
        category_help = (
            "Arrow up or down to choose a settings category. Tab to its first setting, "
            "or press Control F to find a setting by name."
        )
        self.book.SetHelpText(category_help)
        list_view = getattr(self.book, "GetListView", lambda: None)()
        if list_view is not None:
            list_view.SetName("Preferences categories")
            set_spoken_name(list_view, "Preferences categories")
            list_view.SetHelpText(category_help)

        sounds = self._page("sounds", "Recording sounds")
        self._checkbox(
            sounds,
            "start",
            "&Play a sound when recording starts",
            self._initial_cues["start"],
            "Start tone or chime confirms capture actually began. It does not "
            "replace the spoken status.",
        )
        self._checkbox(
            sounds,
            "stop",
            "Play a sound when capture s&tops",
            self._initial_cues["stop"],
            "Stop tone or chime means capture ended. Wait for the separate save result. "
            "A microphone can pick up physical speakers.",
        )
        tray = self._page("tray", "System tray")
        self._checkbox(
            tray,
            "minimize",
            "&Minimize to the system tray",
            self._initial_tray,
            "Use the Windows notification area instead of the taskbar. Minimizing "
            "does not stop recording.",
        )
        # Not "Recording": beside "Recording sounds" first letters would collide,
        # and the format would sound like part of the sounds.
        recording = self._page("recording", "File format")
        self._initial_format = owner._capture_sound_format
        self._format_keys = list(SOUND_FORMATS)
        format_label = wx.StaticText(recording, label="Sound-only file &format:")
        recording.GetSizer().Add(format_label, 0, wx.LEFT | wx.RIGHT, 8)
        self.sound_format = wx.Choice(
            recording, choices=[name for name, _extension in SOUND_FORMATS.values()]
        )
        set_spoken_name(self.sound_format, "Sound-only file format")
        self.sound_format.SetHelpText(
            "The file an audio-only recording is saved as. M4A is small and plays "
            "almost anywhere; WAV and FLAC keep every detail; MP3 plays everywhere; "
            "Opus is smallest for speech. A recording with a picture is always MP4. "
            "The next recording uses the new choice, so Check again before a global Start."
        )
        self.sound_format.SetSelection(self._format_keys.index(self._initial_format))
        recording.GetSizer().Add(self.sound_format, 0, wx.EXPAND | wx.ALL, 8)
        from quill.core.demo_tracks import TRACK_CHOICES

        self._track_keys = [key for key, _name in TRACK_CHOICES]
        self._initial_tracks = getattr(owner, "_capture_tracks", "mix")
        tracks_label = wx.StaticText(recording, label="Sound &tracks:")
        recording.GetSizer().Add(tracks_label, 0, wx.LEFT | wx.RIGHT, 8)
        self.tracks = wx.Choice(recording, choices=[name for _key, name in TRACK_CHOICES])
        set_spoken_name(self.tracks, "Sound tracks")
        self.tracks.SetHelpText(
            "One mixed track is a single file to play or share. Separate tracks also "
            "save each track as a WAV file beside the recording, all starting together "
            "and the same length, for editing in a multitrack editor; give each source "
            "a track number in the main window. Separate tracks on a sound-only "
            "recording keep only the tracks; a video always keeps its mixed sound."
        )
        self.tracks.SetSelection(self._track_keys.index(self._initial_tracks))
        recording.GetSizer().Add(self.tracks, 0, wx.EXPAND | wx.ALL, 8)
        experimental = self._page("experimental", "Experimental")
        self._initial_windows = bool(getattr(owner, "_capture_window_recording", False))
        self._checkbox(
            experimental,
            "window_recording",
            "&Offer recording one window or an app's windows",
            self._initial_windows,
            "Experimental, off to begin with. Adds one window, all the windows of an "
            "app, and two windows side by side to the screen choices. It records only "
            "those windows and never falls back to recording the whole screen; if a "
            "window cannot be isolated, Check stops. Not yet checked on many machines "
            "or with every screen reader, so rehearse first and listen to the result.",
        )
        shortcuts = self._page("shortcuts", "Global shortcuts")
        self._tool(
            shortcuts,
            "Configure global recording &shortcuts…",
            owner._configure_capture_hotkeys,
            "Assign optional Windows-wide hotkeys for recording, privacy, "
            "microphone, pause and status.",
            enabled=sys.platform == "win32" and owner._session is None and not owner._busy,
            unavailable=(
                "Global shortcuts need Windows."
                if sys.platform != "win32"
                else "Stop and save before changing global shortcuts."
            ),
        )
        devices = self._page("devices", "Devices")
        device_tool = getattr(owner, "_configure_capture_devices", None)
        self._tool(
            devices,
            "Manage hidden &devices…",
            device_tool,
            "Show, hide or restore camera, microphone, and audio devices in Capture only. "
            "This does not disable devices in Windows.",
            enabled=callable(device_tool) and owner._session is None and not owner._busy,
            unavailable=(
                "Device management is not available in this build."
                if not callable(device_tool)
                else "Stop and save before changing which devices Capture shows."
            ),
        )

        self.book.SetSelection(self._pages.get(category, 0))
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(self.book, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.StdDialogButtonSizer()
        # The affirmative button carries no access key (GATE-14): Enter presses it,
        # and S stays with "Configure global recording shortcuts".
        save = wx.Button(self.dialog, wx.ID_OK, label="Save")
        save.SetHelpText("Save any changes and close Preferences.")
        save.Bind(wx.EVT_BUTTON, self._save)
        cancel = wx.Button(self.dialog, wx.ID_CANCEL)
        cancel.SetHelpText(
            "Close Preferences without saving changes to recording sounds, the file "
            "format or the tray."
        )
        buttons.AddButton(save)
        buttons.AddButton(cancel)
        buttons.Realize()
        outer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(
            self.dialog, affirmative_id=wx.ID_OK, affirmative_label="Save", cancel_id=wx.ID_CANCEL
        )
        self.dialog.SetSizerAndFit(outer)
        install_preferences_search(self.dialog, announce=owner._announce)
        self.dialog.SetMinSize(self.dialog.GetSize())
        # The shared search shows its result list dynamically. Reserve room
        # so the selected settings page remains usable while results are visible.
        width, height = self.dialog.GetSize()
        self.dialog.SetSize((width, height + self.dialog.FromDIP(125)))

    def _page(self, key, title):
        panel = wx.Panel(self.book, style=wx.TAB_TRAVERSAL)
        layout = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(layout)
        label = wx.StaticText(panel, label=title)
        font = label.GetFont()
        font.MakeBold()
        label.SetFont(font)
        layout.Add(label, 0, wx.ALL, 8)
        self._pages[key] = self.book.GetPageCount()
        self.book.AddPage(panel, title)
        return panel

    def _checkbox(self, panel, key, label, value, help_text):
        control = wx.CheckBox(panel, label=label)
        set_spoken_name(control, label.replace("&", ""))
        control.SetHelpText(help_text)
        control.SetValue(value)
        panel.GetSizer().Add(control, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self._checks[key] = control

    def _tool(self, panel, label, callback, description, *, enabled, unavailable):
        copy = description + (
            " Saves changes here and opens its own dialog." if enabled else " " + unavailable
        )
        intro = wx.StaticText(panel, label=copy)
        intro.Wrap(dip(panel, 365))
        panel.GetSizer().Add(intro, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        button = wx.Button(panel, label=label)
        set_spoken_name(button, label.replace("&", ""))
        button.SetHelpText(copy)
        button.Enable(enabled)
        if enabled:
            button.Bind(wx.EVT_BUTTON, lambda _event: self._choose_tool(callback))
        panel.GetSizer().Add(button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

    def _apply(self):
        owner = self.owner
        cues = {name: self._checks[name].GetValue() for name in ("start", "stop")}
        minimize = self._checks["minimize"].GetValue()

        # The existing stores still belong to their existing related settings
        # owners. Keep this window open on failure, and report partial success.
        applied = []
        if cues != self._initial_cues:
            if not saved(lambda: write_json_atomic(owner._capture_cue_file, cues)):
                owner._announce(
                    "Recording sounds could not be saved. No changes from this save were applied."
                )
                return False
            owner._capture_cues = cues
            self._initial_cues = cues
            applied.append("Recording sounds")
        if minimize != self._initial_tray:
            if not owner._capture_tray.set_minimize_preference(minimize):
                owner._announce(
                    "System tray preference could not be saved. "
                    + (
                        "Recording sounds were saved."
                        if applied
                        else "No changes from this save were applied."
                    )
                )
                return False
            self._initial_tray = minimize
            applied.append("System tray preference")
        sound_format = self._format_keys[max(0, self.sound_format.GetSelection())]
        windows = self._checks["window_recording"].GetValue()
        tracks = self._track_keys[max(0, self.tracks.GetSelection())]
        if (
            sound_format != self._initial_format
            or windows != self._initial_windows
            or tracks != self._initial_tracks
        ):
            settings = {
                **owner._capture_recording_settings(),
                "sound_format": sound_format,
                "window_recording": windows,
                "tracks": tracks,
            }
            if not saved(lambda: write_json_atomic(owner._capture_recording_file, settings)):
                owner._announce(
                    "The file format and experimental settings could not be saved. "
                    + (
                        "Your other changes were saved."
                        if applied
                        else "No changes from this save were applied."
                    )
                )
                return False
            if sound_format != self._initial_format:
                applied.append("Sound-only file format")
            if tracks != self._initial_tracks:
                applied.append("Sound tracks")
                owner._capture_tracks = tracks
                self._initial_tracks = tracks
                getattr(owner, "_tracks_changed", lambda: None)()  # track numbers appear
            if windows != self._initial_windows:
                applied.append("Window recording")
                owner._capture_window_recording = windows
                self._initial_windows = windows
                # The screen choices gain or lose the window rows now.
                if owner._session is None and not owner._busy:
                    owner._refresh_sources()
            owner._capture_sound_format = sound_format
            self._initial_format = sound_format
        if applied:
            owner._announce("Capture preferences saved.")
        return True

    def _save(self, _event):
        if self._apply():
            self.dialog.EndModal(wx.ID_OK)

    def _choose_tool(self, callback):
        if self._apply():
            self.after_close = callback
            self.dialog.EndModal(wx.ID_OK)

    def show(self):
        origin = self._origin
        try:
            result = self.owner._show_modal_dialog(self.dialog, "Capture Preferences")
        finally:
            self.dialog.Destroy()
        if result == wx.ID_OK and self.after_close is not None:
            self.after_close()
        elif origin is not None and origin.IsShownOnScreen() and origin.IsEnabled():
            origin.SetFocus()


def show_capture_preferences(owner, *, category: str = "sounds") -> None:
    CapturePreferencesDialog(owner, category=category).show()
