"""Is the focused control a password box?

The typing buffer behind system-wide expansion asks this at the end of every
word (:class:`quill.core.expansion.ring_buffer.RingBuffer`'s *sensitive probe*),
so a password typed into a sign-in page whose window title does not look like
one is forgotten at the next word boundary rather than held until focus moves.

Two answers, cheapest first, and either one saying yes is enough:

- a classic Win32 edit control with the ``ES_PASSWORD`` style -- one
  ``GetWindowLong`` call, no COM;
- UI Automation's ``IsPassword`` property of the focused element, which is what
  browsers and modern frameworks report for ``<input type=password>``.

Like the rest of the buffer's contract this reads the *control*, never what was
typed. Anything that cannot answer says no, and the window-level refusal in
:mod:`quill.core.expansion.targets` still applies first.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import threading
from typing import Any

_GWL_STYLE = -16
_ES_PASSWORD = 0x0020
_UIA_IS_PASSWORD_PROPERTY_ID = 30019

_EDIT_CLASSES: frozenset[str] = frozenset({
    "edit",
    "richedit",
    "richedit20a",
    "richedit20w",
    "richedit50w",
    "richedit60w",
})

_local = threading.local()


class _GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.wintypes.DWORD),
        ("flags", ctypes.wintypes.DWORD),
        ("hwndActive", ctypes.wintypes.HWND),
        ("hwndFocus", ctypes.wintypes.HWND),
        ("hwndCapture", ctypes.wintypes.HWND),
        ("hwndMenuOwner", ctypes.wintypes.HWND),
        ("hwndMoveSize", ctypes.wintypes.HWND),
        ("hwndCaret", ctypes.wintypes.HWND),
        ("rcCaret", ctypes.wintypes.RECT),
    ]


def _user32() -> Any:
    return ctypes.windll.user32  # type: ignore[attr-defined]


def _focused_hwnd() -> int:
    user32 = _user32()
    foreground = user32.GetForegroundWindow()
    if not foreground:
        return 0
    thread_id = user32.GetWindowThreadProcessId(foreground, None)
    info = _GUITHREADINFO()
    info.cbSize = ctypes.sizeof(_GUITHREADINFO)
    if not user32.GetGUIThreadInfo(thread_id, ctypes.byref(info)):
        return 0
    return int(info.hwndFocus or 0)


def win32_edit_is_password(hwnd: int) -> bool:
    """Whether *hwnd* is a classic edit control drawn as dots."""
    if not hwnd:
        return False
    user32 = _user32()
    buf = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(hwnd, buf, 64)
    if buf.value.casefold() not in _EDIT_CLASSES:
        return False
    style = int(user32.GetWindowLongW(hwnd, _GWL_STYLE))
    return bool(style & _ES_PASSWORD)


def _automation() -> Any:
    """One UI Automation client per thread: creating it per word would be slow."""
    cached = getattr(_local, "automation", None)
    if cached is not None:
        return cached
    import comtypes.client  # noqa: PLC0415 - optional, and slow to import

    automation = comtypes.client.CreateObject(
        "{ff48dba4-60ef-4201-aa87-54103eef594e}",  # CUIAutomation
        interface=comtypes.client.GetModule("UIAutomationCore.dll").IUIAutomation,
    )
    _local.automation = automation
    return automation


def uia_focus_is_password() -> bool:
    """UI Automation's ``IsPassword`` for the focused element; False when unknown."""
    try:
        element = _automation().GetFocusedElement()
        if element is None:
            return False
        return bool(element.GetCurrentPropertyValue(_UIA_IS_PASSWORD_PROPERTY_ID))
    except Exception:  # noqa: BLE001 - no automation means no opinion
        return False


def focus_is_password() -> bool:
    """The probe the typing buffer calls at the end of every word."""
    try:
        if win32_edit_is_password(_focused_hwnd()):
            return True
    except Exception:  # noqa: BLE001
        pass
    return uia_focus_is_password()
