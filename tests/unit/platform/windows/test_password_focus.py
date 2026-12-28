"""The typing buffer's password probe reads the control, never the typing."""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows-only probe")


def test_a_win32_password_edit_is_a_password(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import password_focus

    monkeypatch.setattr(password_focus, "_focused_hwnd", lambda: 42)
    monkeypatch.setattr(password_focus, "win32_edit_is_password", lambda hwnd: hwnd == 42)
    monkeypatch.setattr(password_focus, "uia_focus_is_password", lambda: False)
    assert password_focus.focus_is_password() is True


def test_automation_is_asked_when_win32_says_no(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import password_focus

    monkeypatch.setattr(password_focus, "_focused_hwnd", lambda: 0)
    monkeypatch.setattr(password_focus, "uia_focus_is_password", lambda: True)
    assert password_focus.focus_is_password() is True


def test_nothing_that_can_answer_means_no(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import password_focus

    def broken() -> int:
        raise OSError("no window")

    monkeypatch.setattr(password_focus, "_focused_hwnd", broken)
    monkeypatch.setattr(password_focus, "uia_focus_is_password", lambda: False)
    assert password_focus.focus_is_password() is False


def test_a_window_handle_of_zero_is_never_a_password() -> None:
    from quill.platform.windows.password_focus import win32_edit_is_password

    assert win32_edit_is_password(0) is False


def test_uia_failure_is_no_opinion(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import password_focus

    def no_automation() -> object:
        raise OSError("COM unavailable")

    monkeypatch.setattr(password_focus, "_automation", no_automation)
    assert password_focus.uia_focus_is_password() is False


def test_the_probe_plugs_into_the_ring_buffer(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.expansion.ring_buffer import RingBuffer
    from quill.platform.windows import password_focus

    monkeypatch.setattr(password_focus, "_focused_hwnd", lambda: 0)
    monkeypatch.setattr(password_focus, "uia_focus_is_password", lambda: True)
    buffer = RingBuffer(sensitive_probe=password_focus.focus_is_password)
    for char in "pass word":
        buffer.push(char)
    # "pass" and its space were forgotten at the boundary; "word" is mid-word.
    assert buffer.text() == "word"
