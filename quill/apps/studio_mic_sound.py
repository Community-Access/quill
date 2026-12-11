"""Studio's Microphone sound: the window QUILL Capture has, for Studio's microphone.

drop.md G1 built the gain, rumble filter, gate, compressor and limiter in the
shared engine, and Capture first; family rule 10 says the value flows both
ways, so Studio gets the same window (:class:`quill.ui.mic_sound_dialog.MicSoundDialog`)
from Record a demonstration. The settings are kept with the microphone in
``studio-demo-recording.json``, saved on OK, and used by the next recording
and by Broadcast live; a recording or broadcast already running hears each
change at once.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.core.demo_recording import MIC_CHANNEL_LABELS
from quill.core.mic_processing import MicProcessing
from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic

_PREFS_FILE = "studio-demo-recording.json"


def _microphone_row(preferences: dict[str, Any]) -> dict[str, Any]:
    for row in preferences.get("sources", []) or []:
        if isinstance(row, dict) and row.get("source_id") == "microphone":
            return row
    return {}


class StudioMicSoundMixin:
    """Edit, keep and apply the microphone's sound; the host is Studio's frame."""

    def _studio_mic_sound(self) -> MicProcessing:
        """The saved sound, as Broadcast live and the next recording use it."""
        preferences = read_json(app_data_dir() / _PREFS_FILE, {})
        row = _microphone_row(preferences if isinstance(preferences, dict) else {})
        return MicProcessing.from_dict(row.get("processing", {}))

    def _running_studio_microphones(self) -> list[Any]:
        found = []
        recorder = getattr(self, "_demo", None)
        live = getattr(self, "_live", None)
        for group in (getattr(recorder, "sources", None), getattr(live, "_captures", None)):
            for capture in group or ():
                source = getattr(capture, "source", None)
                if getattr(source, "kind", "") == "microphone" and hasattr(
                    capture, "set_processing"
                ):
                    found.append(capture)
        return found

    def _apply_studio_mic_sound(self, processing: MicProcessing) -> None:
        for capture in self._running_studio_microphones():
            capture.set_processing(processing)

    def _edit_studio_mic_sound(
        self, parent: wx.Window, current: MicProcessing
    ) -> MicProcessing | None:
        """Open the window over ``parent``; the chosen sound, saved, or ``None``."""
        from quill.ui.mic_sound_dialog import MicSoundDialog

        dialog = MicSoundDialog(
            parent,
            current,
            on_change=self._apply_studio_mic_sound,
            announce=self._announce,  # type: ignore[attr-defined]
        )
        try:
            if self._show_modal_dialog(dialog, "Microphone sound") != wx.ID_OK:  # type: ignore[attr-defined]
                dialog.revert()
                return None
            chosen = dialog.value
        finally:
            dialog.Destroy()
        if chosen == current:
            return None
        path = app_data_dir() / _PREFS_FILE
        preferences = read_json(path, {})
        preferences = preferences if isinstance(preferences, dict) else {}
        sources = [r for r in preferences.get("sources", []) or [] if isinstance(r, dict)]
        row = _microphone_row({"sources": sources})
        if not row:
            row = {"kind": "microphone", "source_id": "microphone", "label": "Microphone"}
            sources.append(row)
        row["processing"] = chosen.to_dict()
        try:
            write_json_atomic(path, {**preferences, "sources": sources})
        except OSError:
            self._apply_studio_mic_sound(current)
            self._announce("Could not save the microphone sound. Nothing changed.")  # type: ignore[attr-defined]
            return None
        self._announce("Microphone sound saved.")  # type: ignore[attr-defined]
        return chosen

    def _broadcast_mic_options(self) -> dict[str, Any]:
        """The stream's microphone gets the sound and channels chosen for recording."""
        preferences = read_json(app_data_dir() / _PREFS_FILE, {})
        row = _microphone_row(preferences if isinstance(preferences, dict) else {})
        options: dict[str, Any] = {"processing": self._studio_mic_sound()}
        if row.get("channel_mode") in MIC_CHANNEL_LABELS.values():
            options["channel_mode"] = row["channel_mode"]
        return options
