r"""Experiment: host the editor's Rich Edit under a window class JAWS does not special-case.

**Why.** On Windows on ARM at 150 percent scaling, JAWS brailles nothing but the cursor in a
Rich Edit whose window class is ``RICHEDIT50W`` -- the class wxWidgets always creates for
``TE_RICH2``. The *same* msftedit control under any other class name brailles correctly, in
the same process: JAWS's ``FsDomSrv.ini`` sends every class whose name starts with
"RichEdit" to its own Rich Edit support, and that is the path that fails. Found 2026-12-07;
the reproduction and the report for Freedom Scientific live outside the repo.

**How.** wxWidgets has no way to choose the class, so this lets wx build its control as
usual and then swaps the window underneath it: a *superclass* of ``RICHEDIT50W`` -- the
same window procedure and extra bytes, a different name -- is created with the old
window's styles, geometry and id, every setting a caller could have given the old window is
copied across, and the wx object is moved onto the new handle with ``DissociateHandle`` /
``AssociateHandle``. The control is msftedit's either way, so TOM, every ``EM_*`` message,
MSAA and UI Automation answer exactly as before.

**Switch.** Off unless ``QUILL_EDITOR_NEUTRAL_CLASS=1``, so one build can be compared both
ways. This is a diagnostic switch for a test build, not a setting and not a fix yet.

Best-effort and never fatal: off Windows, or if any step fails before the swap, the
control is left exactly as wx built it.
"""

from __future__ import annotations

import ctypes
import logging
import os
import sys
from ctypes import wintypes
from typing import Any

_log = logging.getLogger(__name__)

#: The environment switch.
ENV = "QUILL_EDITOR_NEUTRAL_CLASS"
#: The new class. Must not start with "RichEdit": that prefix is what JAWS matches.
CLASS_NAME = "QuillRichText"
_BASE_CLASS = "RICHEDIT50W"

_WM_USER = 0x0400
_WM_GETFONT = 0x0031
_WM_SETFONT = 0x0030
_EM_GETLIMITTEXT = 0x00D5
_EM_EXLIMITTEXT = _WM_USER + 53
_EM_GETEVENTMASK = _WM_USER + 59
_EM_SETEVENTMASK = _WM_USER + 69
_EM_GETOPTIONS = _WM_USER + 78
_EM_SETOPTIONS = _WM_USER + 77
_ECOOP_SET = 1
_EM_GETTEXTMODE = _WM_USER + 90
_EM_SETTEXTMODE = _WM_USER + 89
_EM_GETLANGOPTIONS = _WM_USER + 121
_EM_SETLANGOPTIONS = _WM_USER + 120
_EM_SETTYPOGRAPHYOPTIONS = _WM_USER + 202
_EM_GETTYPOGRAPHYOPTIONS = _WM_USER + 203
_EM_SETEDITSTYLE = _WM_USER + 204
_EM_GETEDITSTYLE = _WM_USER + 205
_EM_SETEDITSTYLEEX = _WM_USER + 275
_EM_GETEDITSTYLEEX = _WM_USER + 276
_GWL_STYLE = -16
_GWL_EXSTYLE = -20
_GWLP_ID = -12
_SWP_NOACTIVATE = 0x0010


class _WndClassEx(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", ctypes.c_void_p),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


_user32: Any = None
_kernel32: Any = None
_registered = False
#: The class name buffer must outlive the registration.
_name_buffer: Any = None


def wanted() -> bool:
    """Whether the switch is on (Windows only)."""
    return sys.platform == "win32" and os.environ.get(ENV, "").strip() == "1"


def _api() -> tuple[Any, Any]:  # pragma: no cover - Windows only
    global _user32, _kernel32
    if _user32 is None:
        _user32 = ctypes.WinDLL("user32", use_last_error=True)
        _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        _user32.SendMessageW.argtypes = [
            wintypes.HWND,
            wintypes.UINT,
            wintypes.WPARAM,
            wintypes.LPARAM,
        ]
        _user32.SendMessageW.restype = ctypes.c_ssize_t
        _user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
        _user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        _user32.GetParent.argtypes = [wintypes.HWND]
        _user32.GetParent.restype = wintypes.HWND
        _user32.CreateWindowExW.argtypes = [
            wintypes.DWORD,
            wintypes.LPCWSTR,
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.HWND,
            wintypes.HMENU,
            wintypes.HINSTANCE,
            wintypes.LPVOID,
        ]
        _user32.CreateWindowExW.restype = wintypes.HWND
        _user32.DestroyWindow.argtypes = [wintypes.HWND]
        _user32.SetWindowPos.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            wintypes.UINT,
        ]
        _user32.GetClassInfoExW.argtypes = [
            wintypes.HINSTANCE,
            wintypes.LPCWSTR,
            ctypes.POINTER(_WndClassEx),
        ]
        _user32.RegisterClassExW.argtypes = [ctypes.POINTER(_WndClassEx)]
        _user32.RegisterClassExW.restype = wintypes.ATOM
        _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        _user32.MapWindowPoints.argtypes = [
            wintypes.HWND,
            wintypes.HWND,
            ctypes.POINTER(wintypes.POINT),
            wintypes.UINT,
        ]
        _kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        _kernel32.GetModuleHandleW.restype = wintypes.HMODULE
    return _user32, _kernel32


def class_name(hwnd: int) -> str:
    """The window class of *hwnd* ("" off Windows or on failure)."""
    if sys.platform != "win32" or not hwnd:
        return ""
    user32, _ = _api()
    buffer = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buffer, 256)
    return buffer.value


def _register() -> bool:  # pragma: no cover - Windows only
    """Register :data:`CLASS_NAME` as a superclass of ``RICHEDIT50W``, once per process."""
    global _registered, _name_buffer
    if _registered:
        return True
    user32, kernel32 = _api()
    info = _WndClassEx()
    info.cbSize = ctypes.sizeof(_WndClassEx)
    msftedit = kernel32.GetModuleHandleW("msftedit.dll")
    if not msftedit or not user32.GetClassInfoExW(msftedit, _BASE_CLASS, ctypes.byref(info)):
        if not user32.GetClassInfoExW(None, _BASE_CLASS, ctypes.byref(info)):
            return False
    _name_buffer = ctypes.create_unicode_buffer(CLASS_NAME)
    info.lpszClassName = ctypes.cast(_name_buffer, wintypes.LPCWSTR)
    info.hInstance = kernel32.GetModuleHandleW(None)
    info.style &= ~0x4000  # CS_GLOBALCLASS: ours is process-local
    if not user32.RegisterClassExW(ctypes.byref(info)):
        if ctypes.get_last_error() != 1410:  # ERROR_CLASS_ALREADY_EXISTS
            return False
    _registered = True
    return True


def apply_if_wanted(control: Any) -> bool:
    """The one call the editor factories make: :func:`rehost` when the switch is on."""
    return wanted() and rehost(control)


def rehost(control: Any) -> bool:
    """Move *control* (an empty wx rich ``TextCtrl``) onto a :data:`CLASS_NAME` window.

    Returns whether it moved. Call it straight after construction, before any text, wrapper
    or subclass is attached: the settings copied are the ones a freshly built control has.
    """
    if sys.platform != "win32":
        return False
    try:
        old = int(control.GetHandle())
    except Exception:  # noqa: BLE001 - no handle, nothing to move
        return False
    if not old or class_name(old) != _BASE_CLASS:
        return False
    try:
        return _rehost(control, old)
    except Exception:  # noqa: BLE001 - the experiment must never cost the editor
        _log.warning("Could not move the editor to the %s class", CLASS_NAME, exc_info=True)
        return False


def _rehost(control: Any, old: int) -> bool:  # pragma: no cover - Windows only
    user32, kernel32 = _api()
    if not _register():
        return False

    def send(hwnd: int, msg: int, wparam: int = 0, lparam: int = 0) -> int:
        return int(user32.SendMessageW(hwnd, msg, wparam, lparam))

    parent = user32.GetParent(old)
    style = user32.GetWindowLongPtrW(old, _GWL_STYLE) & 0xFFFFFFFF
    exstyle = user32.GetWindowLongPtrW(old, _GWL_EXSTYLE) & 0xFFFFFFFF
    control_id = user32.GetWindowLongPtrW(old, _GWLP_ID)
    rect = wintypes.RECT()
    user32.GetWindowRect(old, ctypes.byref(rect))
    corners = (wintypes.POINT * 2)(
        wintypes.POINT(rect.left, rect.top), wintypes.POINT(rect.right, rect.bottom)
    )
    user32.MapWindowPoints(None, parent, corners, 2)
    left, top = corners[0].x, corners[0].y
    width, height = corners[1].x - left, corners[1].y - top

    settings = {
        "font": send(old, _WM_GETFONT),
        "limit": send(old, _EM_GETLIMITTEXT),
        "events": send(old, _EM_GETEVENTMASK),
        "options": send(old, _EM_GETOPTIONS),
        "mode": send(old, _EM_GETTEXTMODE),
        "lang": send(old, _EM_GETLANGOPTIONS),
        "typography": send(old, _EM_GETTYPOGRAPHYOPTIONS),
        "edit": send(old, _EM_GETEDITSTYLE),
        "edit_ex": send(old, _EM_GETEDITSTYLEEX),
    }

    new = user32.CreateWindowExW(
        exstyle,
        CLASS_NAME,
        "",
        style,
        left,
        top,
        width,
        height,
        parent,
        ctypes.c_void_p(control_id),
        kernel32.GetModuleHandleW(None),
        None,
    )
    if not new:
        return False
    # Settings first, while the new window is still empty: text mode and the edit style are
    # only honoured on an empty control.
    send(new, _EM_SETTEXTMODE, settings["mode"])
    send(new, _EM_EXLIMITTEXT, 0, settings["limit"])
    send(new, _EM_SETOPTIONS, _ECOOP_SET, settings["options"])
    send(new, _EM_SETLANGOPTIONS, 0, settings["lang"])
    send(new, _EM_SETTYPOGRAPHYOPTIONS, settings["typography"], 0xFFFFFFFF)
    send(new, _EM_SETEDITSTYLE, settings["edit"], 0xFFFFFFFF)
    send(new, _EM_SETEDITSTYLEEX, settings["edit_ex"], 0xFFFFFFFF)
    if settings["font"]:
        send(new, _WM_SETFONT, settings["font"], 0)
    send(new, _EM_SETEVENTMASK, 0, settings["events"])
    # Same place in the tab and z order as the window it replaces.
    user32.SetWindowPos(new, old, 0, 0, 0, 0, 0x0001 | 0x0002 | _SWP_NOACTIVATE)

    control.DissociateHandle()
    user32.DestroyWindow(old)
    control.AssociateHandle(new)
    return class_name(int(control.GetHandle())) == CLASS_NAME
