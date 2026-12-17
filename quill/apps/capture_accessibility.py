"""Capture's opt-in system-wide controls and short recording cues."""

from __future__ import annotations

import sys

import wx

from quill.core.capture_preferences import (
    CAPTURE_HOTKEY_COMMANDS,
    CAPTURE_HOTKEY_NAMES,
    STOP_COMMAND,
    capture_hotkey_parts,
    configured_capture_bindings,
)
from quill.core.paths import app_data_dir
from quill.core.reported_save import saved
from quill.core.sound_events import SoundEvent
from quill.core.storage import read_json
from quill.platform.windows import capture_hotkeys
from quill.ui import modal_stack
from quill.ui.companion_cues import init_app_sound, post_cue
from quill.ui.post_menu_speech import SettledSpeechMixin


class CaptureSettledSpeech(SettledSpeechMixin):
    """UX-013: a menu command's sentence waits until the menu has closed.

    Listed before AppShellFrame so this ``_announce`` is the one that runs.
    Anything said with no menu open or just closed (a global hotkey, a
    background result) is still spoken at once; only the words wait, and the
    status bar is written at once either way.
    """

    def _announce(self, message, *, force=False, sound=""):
        # The status bar now, and only once; only the words and braille wait, so
        # a status written meanwhile (a full path, say) is never overwritten.
        self._status_message = message
        self._set_status(message)
        self._post_menu_speech_for().say(
            lambda: self._speak_announcement(message, force=force, sound=sound)
        )


class CaptureAccessibility:
    def _init_capture_accessibility(self):
        self._app_sounds_id, self._app_sounds_name = "capture", "QUILL Capture"
        self._capture_cue_file = app_data_dir() / "capture-cues.json"
        self._capture_cues = self._read_capture_cues()
        self._capture_recording_file = app_data_dir() / "capture-recording.json"
        self._capture_sound_format = self._read_capture_sound_format()
        self._capture_window_recording = self._read_capture_window_recording()
        self._capture_tracks = self._read_capture_tracks()
        # Native RegisterHotKey IDs must be positive and <= 0xBFFF; wx auto
        # IDs may be negative. These IDs are private to Capture’s HWND.
        self._capture_hotkey_ids = {
            key: 0x4300 + index for index, key in enumerate(CAPTURE_HOTKEY_NAMES)
        }
        self._capture_hotkey_map = {}
        self._capture_hotkeys_editing = False
        self.frame.Bind(wx.EVT_HOTKEY, self._on_global_hotkey)
        if not self._safe_mode:
            wx.CallAfter(init_app_sound, self.settings, app_id="capture", app_name="QUILL Capture")

    def _read_capture_cues(self):
        data = read_json(self._capture_cue_file, {})
        if not isinstance(data, dict):
            data = {}
        return {"start": data.get("start", True) is True, "stop": data.get("stop", True) is True}

    def _read_capture_sound_format(self):
        """The sound-only file format (drop.md G9); M4A unless chosen otherwise."""
        from quill.core.demo_recording import SOUND_FORMATS

        data = read_json(self._capture_recording_file, {})
        value = data.get("sound_format") if isinstance(data, dict) else None
        return value if value in SOUND_FORMATS else "m4a"

    def _read_capture_window_recording(self):
        """Window recording, an experiment you turn on in Preferences (off to begin with)."""
        data = read_json(self._capture_recording_file, {})
        return bool(data.get("window_recording")) if isinstance(data, dict) else False

    def _read_capture_tracks(self):
        """One mixed track, separate tracks or both (quill.core.demo_tracks); mix to begin."""
        data = read_json(self._capture_recording_file, {})
        value = data.get("tracks") if isinstance(data, dict) else None
        return value if value in ("mix", "separate", "both") else "mix"

    def _capture_recording_settings(self):
        """Everything kept in capture-recording.json, so one save never drops another."""
        return {
            "sound_format": self._capture_sound_format,
            "window_recording": self._capture_window_recording,
            "tracks": self._capture_tracks,
            # Save As's last folder, format and tracks answer (capture_save_as).
            **getattr(self, "_save_choice", {}),
        }

    def _capture_cue(self, kind):
        if self._safe_mode or not self._capture_cues.get(kind):
            return
        event = {
            "start": SoundEvent.RADIO_RECORDING_STARTED,
            "stop": SoundEvent.RADIO_RECORDING_STOPPED,
        }.get(kind)
        if event:
            post_cue(event)

    def _configure_capture_preferences(self, *, category="sounds"):
        from quill.ui.capture_preferences_dialog import show_capture_preferences

        show_capture_preferences(self, category=category)

    def _configure_capture_cues(self):
        self._configure_capture_preferences(category="sounds")

    def _reload_global_hotkeys(self):
        """Refresh explicitly assigned keys without activating the window."""
        if not hasattr(self, "_capture_hotkey_ids") or self._capture_hotkeys_editing:
            return
        self._unregister_global_hotkeys()
        if self._safe_mode or sys.platform != "win32":
            return
        desired = configured_capture_bindings(self.settings)
        if self._session is None and not self._record_starting:
            desired.pop(STOP_COMMAND, None)
        failures = self._register_capture_bindings(desired)
        if failures:
            self._say_registration_failures(
                failures, "Use the Recording menu or tray for any unavailable command."
            )

    def _activate_capture_stop(self):
        chord = configured_capture_bindings(self.settings).get(STOP_COMMAND)
        if not chord or self._safe_mode or sys.platform != "win32":
            return
        failures = self._register_capture_bindings({STOP_COMMAND: chord})
        if failures:
            self._say_registration_failures(
                failures, "Use the Stop and Save button or the tray menu."
            )

    def _release_capture_stop(self):
        event_id = self._capture_hotkey_ids[STOP_COMMAND]
        if self._capture_hotkey_map.pop(event_id, None) is not None:
            capture_hotkeys.unregister(self.frame.GetHandle(), event_id)

    def _register_capture_bindings(self, bindings):
        failures = {}
        for command, chord in bindings.items():
            parts = capture_hotkey_parts(chord)
            if parts is None:
                failures[command] = chord
                continue
            event_id = self._capture_hotkey_ids[command]
            try:
                registered = capture_hotkeys.register(self.frame.GetHandle(), event_id, *parts)
            except (AttributeError, OSError, RuntimeError):
                registered = False
            if registered:
                self._capture_hotkey_map[event_id] = command
            else:
                failures[command] = chord
        return failures

    def _unregister_global_hotkeys(self):
        for event_id in tuple(self._capture_hotkey_map):
            capture_hotkeys.unregister(self.frame.GetHandle(), event_id)
        self._capture_hotkey_map.clear()

    def _say_registration_failures(self, failures, outcome):
        names = "; ".join(
            f"{CAPTURE_HOTKEY_NAMES[key]}: {chord}" for key, chord in failures.items()
        )
        self._announce(f"Windows could not register these global shortcuts: {names}. {outcome}")

    def _on_global_hotkey(self, event):
        command = self._capture_hotkey_map.get(event.GetId())
        if command is None:
            event.Skip()
            return
        if self._capture_hotkeys_editing or self._safe_mode:
            return
        try:
            # The custom dispatch for Start/Rehearsal is the opt-in, checked
            # command; the menu and palette use exactly the same commands.
            self.commands.run(command)
        except Exception:
            self._announce(
                f"{CAPTURE_HOTKEY_NAMES[command]} could not run. Check Capture's recording status."
            )

    def _global_start(self, *, rehearsal=False):
        if modal_stack.stack_of(self).top() is not None:
            self._announce("Close Capture's open dialog before starting a recording.")
            return
        if self._busy or self._session is not None:
            self._announce("Capture cannot start another recording right now.")
            return
        if self._checked_request is None or self._checked_request != self._request():
            self._announce(
                "Nothing started. Open QUILL Capture and Check the current sources first."
            )
            return
        self._start(rehearsal=rehearsal)

    def _recording_report(self):
        state = self._recording_status()
        if self._session is None:
            if self._record_starting:
                self._announce("Capture is checking sources and starting. Wait for confirmation.")
            else:
                self._announce(f"Capture: {state}. No active take.")
        elif state == "Paused":
            self._announce(
                "Recording paused. No picture or audio is being added. Resume or Stop and Save."
            )
        elif state != "Active":
            self._announce(
                f"Capture: {state}. Wait for confirmation before showing private content."
            )
        else:
            audio = self._session.audio_status()
            self._announce(
                f"Recording. {self._source_status()}. {self._privacy_status()}. {audio}".strip()
            )

    def _configure_capture_hotkeys(self):
        from quill.core.family_chords import show_hide_key_problem, snapshot_chords
        from quill.core.live_settings import change_and_save, live_copies
        from quill.core.settings import load_settings
        from quill.ui.global_hotkeys_dialog import GlobalHotkeysDialog

        if self._session is not None or self._busy:
            self._announce("Finish the recording before changing its global shortcuts.")
            return
        if sys.platform != "win32":
            self._announce("Global shortcuts need Windows. The menus and palette still work.")
            return
        # Release saved keys while the assignment dialog is open so Windows
        # delivers those keystrokes to its key picker, not to Capture commands.
        self._capture_hotkeys_editing = True
        self._unregister_global_hotkeys()
        kept_registration = False
        try:
            dialog = GlobalHotkeysDialog(
                self.frame,
                commands=CAPTURE_HOTKEY_COMMANDS,
                current=configured_capture_bindings(self.settings),
                show_modal_fn=self._show_modal_dialog,
                announce_cb=self._announce,
            )
            chosen = dialog.show()
            if chosen is None:
                return
            # Another family app may have assigned a key while the picker
            # was open. Merge just the bindings; never reload or replace all
            # of Capture's live settings.
            disk = load_settings()
            unrelated = {
                key: value
                for key, value in {
                    **(getattr(self.settings, "global_hotkeys", None) or {}),
                    **(getattr(disk, "global_hotkeys", None) or {}),
                }.items()
                if key not in CAPTURE_HOTKEY_NAMES
            }
            menus = snapshot_chords()
            checked = {}
            for key, chord in chosen.items():
                if key not in CAPTURE_HOTKEY_NAMES:
                    continue
                problem = show_hide_key_problem(
                    chord,
                    app_id="capture",
                    menus=menus,
                    own=checked,
                    taken=unrelated,
                )
                if not problem and capture_hotkey_parts(chord) is None:
                    problem = "Use Ctrl or Alt with a letter, number or function key."
                if problem:
                    self._announce(
                        f"{CAPTURE_HOTKEY_NAMES[key]}: {problem} Saved shortcuts were not changed."
                    )
                    return
                checked[CAPTURE_HOTKEY_NAMES[key]] = chord
            chosen = {key: chord for key, chord in chosen.items() if key in CAPTURE_HOTKEY_NAMES}
            if not self._safe_mode:
                failures = self._register_capture_bindings(chosen)
                if failures:
                    self._say_registration_failures(failures, "Saved shortcuts were not changed.")
                    return

            def apply(settings):
                settings.global_hotkeys = {**unrelated, **chosen}

            copies = [(copy, copy.global_hotkeys) for copy in live_copies()]
            if not saved(lambda: change_and_save(apply)):
                # The helper otherwise keeps failed changes in memory. Do
                # not let a rejected assignment become active after reload.
                for copy, previous in copies:
                    copy.global_hotkeys = previous
                return
            apply(self.settings)
            self._release_capture_stop()
            kept_registration = True
            if self._safe_mode:
                self._announce(
                    "Global shortcuts saved. They are disabled while Capture is in Safe Mode."
                )
            else:
                self._announce(
                    f"{len(chosen)} global shortcuts assigned. Start and Rehearsal "
                    "require checked sources."
                )
        finally:
            self._capture_hotkeys_editing = False
            if not kept_registration:
                self._reload_global_hotkeys()
