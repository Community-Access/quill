from __future__ import annotations

try:  # pragma: no cover - Windows-only runtime hook
    import ctypes
    from ctypes import wintypes
except ImportError:  # pragma: no cover - non-Windows fallback
    ctypes = None  # type: ignore[assignment]
    wintypes = None  # type: ignore[assignment]

VK_LWIN = 0x5B
VK_H = 0x48
KEYEVENTF_KEYUP = 0x0002


def launch_windows_dictation() -> None:
    if ctypes is None or wintypes is None or not hasattr(ctypes, "windll"):
        raise OSError("Windows dictation is only available on Windows")

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    # keybd_event is a void API: there is no return value to test (#3412). Reading
    # whatever was left in EAX as an error raised after the Windows key went down
    # and left it held. The key-ups always go out, even if a send raises.
    keybd_event = user32.keybd_event
    keybd_event.restype = None
    held: list[int] = []
    try:
        for key_code in (VK_LWIN, VK_H):
            keybd_event(key_code, 0, 0, 0)
            held.append(key_code)
    finally:
        for key_code in reversed(held):
            keybd_event(key_code, 0, KEYEVENTF_KEYUP, 0)
