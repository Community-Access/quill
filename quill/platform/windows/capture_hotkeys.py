"""Windows registers only the configured Capture chords, never a keyboard hook."""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes

# Native MOD_NOREPEAT is essential for toggles such as pause or microphone:
# holding a key must not restart the source as soon as the first change ends.
MOD_NOREPEAT = 0x4000


def register(hwnd: int, event_id: int, flags: int, key_code: int) -> bool:
    if sys.platform != "win32" or not hwnd or not 0 <= event_id <= 0xBFFF:
        return False
    register_hotkey = ctypes.windll.user32.RegisterHotKey
    register_hotkey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    register_hotkey.restype = wintypes.BOOL
    # wx translates WM_HOTKEY addressed to its HWND into EVT_HOTKEY carrying event_id.
    return bool(register_hotkey(hwnd, event_id, flags | MOD_NOREPEAT, key_code))


def unregister(hwnd: int, event_id: int) -> None:
    if sys.platform != "win32" or not hwnd:
        return
    unregister_hotkey = ctypes.windll.user32.UnregisterHotKey
    unregister_hotkey.argtypes = [wintypes.HWND, ctypes.c_int]
    unregister_hotkey.restype = wintypes.BOOL
    unregister_hotkey(hwnd, event_id)
