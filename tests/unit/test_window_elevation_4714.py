from __future__ import annotations

import ctypes
from types import SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize(
    ("failure", "elevated", "wanted", "closed"),
    [
        (None, 0, "standard", [0x3_0000_0005, 0x1_0000_0003]),
        (None, 1, "elevated", [0x3_0000_0005, 0x1_0000_0003]),
        ("process", 1, "unavailable", []),
        ("token", 1, "unavailable", [0x1_0000_0003]),
        ("query", 1, "unavailable", [0x3_0000_0005, 0x1_0000_0003]),
        ("short_query", 1, "unavailable", [0x3_0000_0005, 0x1_0000_0003]),
    ],
)
def test_window_elevation_distinguishes_unavailable_from_real_token(
    monkeypatch, failure, elevated, wanted, closed
) -> None:
    from quill.platform.windows import elevation

    def get_pid(hwnd, result):
        assert hwnd == 12
        result._obj.value = 345
        return 456

    def open_token(process, rights, result):
        assert process == 0x1_0000_0003
        assert rights == 8
        if failure == "token":
            return 0
        result._obj.value = 0x3_0000_0005
        return 1

    def get_elevation(token, info_class, result, size, length):
        assert token.value == 0x3_0000_0005
        assert info_class == 20
        result._obj.value = elevated
        length._obj.value = 0 if failure == "short_query" else size
        return int(failure != "query")

    user32 = SimpleNamespace(GetWindowThreadProcessId=Mock(side_effect=get_pid))
    kernel32 = SimpleNamespace(
        OpenProcess=Mock(return_value=None if failure == "process" else 0x1_0000_0003),
        GetCurrentProcess=Mock(return_value=0x1_0000_0003),
        CloseHandle=Mock(),
    )
    advapi32 = SimpleNamespace(
        OpenProcessToken=Mock(side_effect=open_token),
        GetTokenInformation=Mock(side_effect=get_elevation),
    )
    libraries = {"user32": user32, "kernel32": kernel32, "advapi32": advapi32}
    monkeypatch.setattr(ctypes, "WinDLL", libraries.__getitem__, raising=False)
    # Never retain a fake DLL on Windows after the test ends.
    elevation._windows_api.cache_clear()
    try:
        assert elevation.window_elevation(12).value == wanted
        kernel32.OpenProcess.assert_called_once_with(0x1000, False, 345)
        assert [
            getattr(call.args[0], "value", call.args[0])
            for call in kernel32.CloseHandle.call_args_list
        ] == closed
        if failure is None:
            kernel32.CloseHandle.reset_mock()
            assert elevation.self_is_elevated() is bool(elevated)
            # Do not close the GetCurrentProcess pseudo-handle.
            assert kernel32.CloseHandle.call_args.args[0].value == 0x3_0000_0005
            kernel32.CloseHandle.assert_called_once()
    finally:
        elevation._windows_api.cache_clear()
