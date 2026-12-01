"""The download queue is a peer window when the host has a WindowManager (#3806)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.radio import download_menu, download_queue_dialog, download_runner


class _Windows:
    def activate_title(self, _title: str) -> bool:
        return False


def _run(monkeypatch: pytest.MonkeyPatch, windows: Any) -> tuple[dict[str, Any], Any]:
    seen: dict[str, Any] = {}

    class _Dialog:
        def __init__(self, _parent: Any, **kwargs: Any) -> None:
            seen.update(kwargs)

        def show(self) -> int:
            seen["shown"] = True
            return 0

    monkeypatch.setattr(download_queue_dialog, "DownloadQueueDialog", _Dialog)
    monkeypatch.setattr(download_runner, "queue_of", lambda _h: object())
    host = SimpleNamespace(frame=None, _announce=lambda _t: None, _windows=windows)
    download_menu.open_queue(host)
    return seen, host


def test_a_window_manager_makes_the_queue_modeless_and_keeps_the_monitor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    windows = _Windows()
    seen, host = _run(monkeypatch, windows)
    assert seen["windows"] is windows
    assert seen["shown"]
    assert host._download_monitor is not None  # still open: the runner may refresh it
    seen["on_closed"]()
    assert host._download_monitor is None


def test_without_a_window_manager_it_stays_modal_and_clears_the_monitor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen, host = _run(monkeypatch, None)
    assert seen["windows"] is None
    assert host._download_monitor is None
