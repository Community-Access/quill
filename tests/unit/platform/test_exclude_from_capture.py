"""exclude_from_capture reports the windows Windows refused (#3456)."""

from __future__ import annotations

import ctypes
import types

import pytest

from quill.platform.windows import screen_recorder_check as src


def _fake_windll(monkeypatch: pytest.MonkeyPatch, refuse: set[int]) -> None:
    def _set(handle: ctypes.c_void_p, _flag: int) -> int:
        return 0 if handle.value in refuse else 1

    user32 = types.SimpleNamespace(SetWindowDisplayAffinity=_set)
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(user32=user32), raising=False)


def test_refused_handles_are_returned(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_windll(monkeypatch, {2})
    assert src.exclude_from_capture([1, 2, 3], True) == [2]


def test_all_applied_returns_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_windll(monkeypatch, set())
    assert src.exclude_from_capture([1, 2], True) == []
