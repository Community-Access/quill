"""Read Win32 token elevation without guessing when the query is unavailable."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wintypes
from enum import StrEnum
from functools import cache
from typing import Any

_TOKEN_QUERY = 0x0008
_TOKEN_ELEVATION = 20
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class Elevation(StrEnum):
    STANDARD = "standard"
    ELEVATED = "elevated"
    UNAVAILABLE = "unavailable"


@cache
def _windows_api() -> tuple[Any, Any, Any]:
    """Own the ctypes bindings rather than retyping shared windll functions."""
    user32 = ctypes.WinDLL("user32")
    kernel32 = ctypes.WinDLL("kernel32")
    advapi32 = ctypes.WinDLL("advapi32")
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.GetCurrentProcess.argtypes = []
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    advapi32.OpenProcessToken.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.HANDLE),
    ]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.GetTokenInformation.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        wintypes.LPVOID,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    advapi32.GetTokenInformation.restype = wintypes.BOOL
    return user32, kernel32, advapi32


def _process_elevation(handle: int, kernel32: Any, advapi32: Any) -> Elevation:
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(handle, _TOKEN_QUERY, ctypes.byref(token)):
        return Elevation.UNAVAILABLE
    try:
        elevation = wintypes.DWORD()
        returned = wintypes.DWORD()
        size = ctypes.sizeof(elevation)
        ok = advapi32.GetTokenInformation(
            token, _TOKEN_ELEVATION, ctypes.byref(elevation), size, ctypes.byref(returned)
        )
        if not ok or returned.value != size:
            return Elevation.UNAVAILABLE
        return Elevation.ELEVATED if elevation.value else Elevation.STANDARD
    finally:
        kernel32.CloseHandle(token)


def window_elevation(hwnd: int) -> Elevation:
    """An inaccessible or disappearing process is not evidence of elevation."""
    if not hwnd:
        return Elevation.UNAVAILABLE
    try:
        user32, kernel32, advapi32 = _windows_api()
        pid = wintypes.DWORD()
        if not user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid)) or not pid.value:
            return Elevation.UNAVAILABLE
        handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
        if not handle:
            return Elevation.UNAVAILABLE
        try:
            return _process_elevation(handle, kernel32, advapi32)
        finally:
            kernel32.CloseHandle(handle)
    except (AttributeError, OSError, ValueError, ctypes.ArgumentError):
        return Elevation.UNAVAILABLE


def self_is_elevated() -> bool:
    """Only a confirmed elevated token counts as a privilege match."""
    try:
        _, kernel32, advapi32 = _windows_api()
        handle = kernel32.GetCurrentProcess()
        return _process_elevation(handle, kernel32, advapi32) is Elevation.ELEVATED
    except (AttributeError, OSError, ValueError, ctypes.ArgumentError):
        return False


def unreachable_because_elevated(hwnd: int) -> bool:
    """True only for a confirmed elevated target with no confirmed matching privilege."""
    return window_elevation(hwnd) is Elevation.ELEVATED and not self_is_elevated()
