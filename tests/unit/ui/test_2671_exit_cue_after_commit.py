"""The exit cue is a goodbye, so it plays only once the close is committed (#2671).

It used to play at the top of the close handler, before the unsaved-changes
prompt and the busy-jobs prompt. Cancel either one and QUILL stayed open after
having said it was gone -- and the UI thread had waited out the whole clip to
say it.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import quill.ui.main_frame as mf
from quill.ui.main_frame import MainFrame


class _FakeWx:
    @staticmethod
    def GetTopLevelWindows() -> list[Any]:
        return []

    @staticmethod
    def GetApp() -> Any:
        return None

    @staticmethod
    def CallAfter(*_a: object, **_k: object) -> None:
        pass


def _frame(monkeypatch: pytest.MonkeyPatch, order: list[str]) -> MainFrame:
    monkeypatch.setattr(mf, "save_settings", lambda *_a, **_k: None)
    monkeypatch.setattr(mf, "mark_clean_exit", lambda *_a, **_k: None)

    frame = MainFrame.__new__(MainFrame)
    frame.settings = SimpleNamespace(tray_enabled=False)
    frame._is_exiting = True
    frame._watch_queue_monitor = None
    frame._watch_service = SimpleNamespace(stop=lambda: None)
    frame._unregister_global_hotkeys = lambda: None  # type: ignore[method-assign]
    frame._remove_tray_icon = lambda: None  # type: ignore[method-assign]
    frame.close_ssh_connections = lambda: None  # type: ignore[method-assign]
    frame.flush_persistent_undo = lambda: None  # type: ignore[method-assign]
    frame.session_id = "test-session"
    frame._wx = _FakeWx()
    frame.frame = SimpleNamespace(Hide=lambda: order.append("hide"))
    frame.cue_app_exiting = lambda: order.append("exit cue")  # type: ignore[method-assign]

    def _save_prompt() -> bool:
        order.append("save prompt")
        return True

    frame._can_close_all_documents = _save_prompt  # type: ignore[method-assign]
    return frame


def _event(order: list[str]) -> SimpleNamespace:
    return SimpleNamespace(
        Skip=lambda: order.append("skip"),
        Veto=lambda: order.append("veto"),
    )


def test_cancelling_the_save_prompt_plays_no_exit_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    order: list[str] = []
    frame = _frame(monkeypatch, order)

    def _cancel() -> bool:
        order.append("save prompt")
        return False

    frame._can_close_all_documents = _cancel  # type: ignore[method-assign]

    frame._on_close(_event(order))

    assert order == ["save prompt", "veto"]


def test_declining_the_busy_jobs_prompt_plays_no_exit_cue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []
    frame = _frame(monkeypatch, order)
    frame._protected_background_jobs = {"job-1": "Audio export"}

    def _keep_working(_jobs: list[str]) -> bool:
        order.append("busy prompt")
        return False

    frame._confirm_close_with_busy_jobs = _keep_working  # type: ignore[method-assign]

    frame._on_close(_event(order))

    assert order == ["save prompt", "busy prompt", "veto"]


def test_a_failed_save_that_vetoes_once_plays_no_exit_cue(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []
    frame = _frame(monkeypatch, order)

    def _raise() -> bool:
        raise RuntimeError("disk full")

    frame._can_close_all_documents = _raise  # type: ignore[method-assign]
    frame._veto_close_after_failed_save = lambda: True  # type: ignore[method-assign]

    frame._on_close(_event(order))

    assert order == ["veto"]


def test_a_committed_close_plays_the_cue_after_every_prompt(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order: list[str] = []
    frame = _frame(monkeypatch, order)
    frame._protected_background_jobs = {"job-1": "Audio export"}

    def _abandon(_jobs: list[str]) -> bool:
        order.append("busy prompt")
        return True

    frame._confirm_close_with_busy_jobs = _abandon  # type: ignore[method-assign]

    frame._on_close(_event(order))

    assert order == ["save prompt", "busy prompt", "exit cue", "skip"]


def test_hiding_to_the_tray_plays_no_exit_cue(monkeypatch: pytest.MonkeyPatch) -> None:
    order: list[str] = []
    frame = _frame(monkeypatch, order)
    frame._is_exiting = False
    frame.settings = SimpleNamespace(tray_enabled=True)
    frame._tray_icon = object()
    frame._ensure_tray_icon = lambda: None  # type: ignore[method-assign]
    frame._set_status = lambda _message: None  # type: ignore[method-assign]

    frame._on_close(_event(order))

    assert order == ["hide", "veto"]
