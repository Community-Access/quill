"""Opt-in, Capture-only system-wide bindings (no keyboard or UI hooks)."""

from __future__ import annotations

from typing import Any

START_COMMAND = "capture.global_start"
REHEARSE_COMMAND = "capture.global_rehearse"
PAUSE_COMMAND = "capture.pause_resume"
HIDE_COMMAND = "capture.hide_screen"
SHOW_COMMAND = "capture.show_screen"
MUTE_COMMAND = "capture.mute"
STOP_COMMAND = "capture.stop"  # Preserve the previous Stop-only setting.
STATUS_COMMAND = "capture.recording_report"
MARK_COMMAND = "capture.mark"  # Mark this moment (drop.md G5).
MUTE_APPS_COMMAND = "capture.mute_apps"  # Mute every app (the PRD's Mute All App Audio).
CAPTURE_HOTKEY_COMMANDS = (
    (START_COMMAND, "Start recording a checked setup", False),
    (REHEARSE_COMMAND, "Five-second rehearsal of a checked setup", False),
    (PAUSE_COMMAND, "Pause or resume a recording", False),
    (HIDE_COMMAND, "Hide the screen picture", False),
    (SHOW_COMMAND, "Show the screen picture", False),
    (MUTE_COMMAND, "Mute or unmute the microphone", False),
    (STOP_COMMAND, "Stop and save", False),
    (STATUS_COMMAND, "Announce recording status", False),
    (MARK_COMMAND, "Mark this moment", False),
    # Last, so the native hotkey IDs of the rows above never move.
    (MUTE_APPS_COMMAND, "Mute or unmute every app", False),
)
CAPTURE_HOTKEY_NAMES = {command: name for command, name, _needs_window in CAPTURE_HOTKEY_COMMANDS}


def configured_capture_bindings(settings: Any) -> dict[str, str]:
    """Return only explicitly assigned Capture rows; QUILL siblings stay separate."""
    bindings = getattr(settings, "global_hotkeys", None)
    if not isinstance(bindings, dict):
        return {}
    return {
        command: value.strip()
        for command in CAPTURE_HOTKEY_NAMES
        if isinstance(value := bindings.get(command), str)
        and value.strip()
        and value.strip().casefold() != "none"
    }


def capture_hotkey_parts(chord: str) -> tuple[int, int] | None:
    """Windows modifier mask and virtual key; reject bare or ambiguous keys."""
    parts = [part.strip().upper() for part in chord.split("+")]
    modifiers = {"ALT": 0x1, "CTRL": 0x2, "SHIFT": 0x4}
    flags = 0
    for part in parts[:-1]:
        if part not in modifiers or flags & modifiers[part]:
            return None
        flags |= modifiers[part]
    if not flags & 0x3:
        return None
    key = parts[-1]
    vk: int | None
    if len(key) == 1 and key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
        vk = ord(key)
    elif key.startswith("F") and key[1:] in {str(i) for i in range(1, 25)}:
        vk = 0x70 + int(key[1:]) - 1
    else:
        vk = {
            "ENTER": 0x0D,
            "TAB": 0x09,
            "SPACE": 0x20,
            "ESC": 0x1B,
            "ESCAPE": 0x1B,
            "DELETE": 0x2E,
            "BACKSPACE": 0x08,
            "HOME": 0x24,
            "END": 0x23,
            "LEFT": 0x25,
            "RIGHT": 0x27,
        }.get(key)
        if vk is None:
            return None
    return flags, vk
