"""The expansion hook must pass SetWindowsHookExW a full-width module handle.

ctypes returns an untyped foreign call's result as a 32-bit int. The module
handle of a 64-bit process is an address above 4 GB, so the untyped call handed
Windows a truncated value and it answered error 126 (module not found). The hook
never installed in the frozen apps, and Inkwell greeted every launch with an
"Expansion unavailable" box that also blocked Exit.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook API")


def test_module_handle_is_not_truncated() -> None:
    from quill.platform.windows import expansion_hook

    independent = ctypes.WinDLL("kernel32")
    independent.GetModuleHandleW.restype = ctypes.c_void_p
    independent.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
    expected = independent.GetModuleHandleW(None)

    assert expansion_hook._kernel32.GetModuleHandleW(None) == expected


def test_hook_call_has_pointer_sized_prototypes() -> None:
    from quill.platform.windows import expansion_hook

    func = expansion_hook._user32.SetWindowsHookExW
    assert func.restype is ctypes.wintypes.HHOOK
    assert func.argtypes is not None
    assert func.argtypes[2] is ctypes.wintypes.HINSTANCE


def test_call_next_hook_takes_a_pointer_sized_lparam() -> None:
    from quill.platform.windows import expansion_hook

    func = expansion_hook._user32.CallNextHookEx
    assert func.argtypes is not None
    assert func.argtypes[3] is ctypes.wintypes.LPARAM
    assert func.restype is ctypes.c_ssize_t
