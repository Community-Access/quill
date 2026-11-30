"""#3412: the Win+H press must never raise on a void API or leave the Windows key down."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.platform.windows import dictation as win_dictation


def _fake_ctypes(events: list[tuple[int, int]], *, fail_on: int | None = None):
    def keybd_event(code: int, scan: int, flags: int, extra: int) -> int:
        if fail_on is not None and flags == 0 and len(events) == fail_on:
            raise OSError("boom")
        events.append((code, flags))
        return 7  # whatever was left in EAX; a void API's "result" means nothing

    user32 = SimpleNamespace(keybd_event=keybd_event)
    return SimpleNamespace(windll=SimpleNamespace(user32=user32))


def test_a_nonzero_leftover_register_is_not_an_error(monkeypatch) -> None:
    events: list[tuple[int, int]] = []
    monkeypatch.setattr(win_dictation, "ctypes", _fake_ctypes(events))
    win_dictation.launch_windows_dictation()
    assert events == [
        (win_dictation.VK_LWIN, 0),
        (win_dictation.VK_H, 0),
        (win_dictation.VK_H, win_dictation.KEYEVENTF_KEYUP),
        (win_dictation.VK_LWIN, win_dictation.KEYEVENTF_KEYUP),
    ]


def test_the_windows_key_is_released_even_when_a_send_fails(monkeypatch) -> None:
    events: list[tuple[int, int]] = []
    monkeypatch.setattr(win_dictation, "ctypes", _fake_ctypes(events, fail_on=1))
    with pytest.raises(OSError):
        win_dictation.launch_windows_dictation()
    assert (win_dictation.VK_LWIN, win_dictation.KEYEVENTF_KEYUP) in events
