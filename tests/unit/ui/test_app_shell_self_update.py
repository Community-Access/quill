"""One-click apply seam for the standalone apps (Radio + Cast) in AppShellFrame.

`_apply_update_and_restart` calls the shared `quill.core.self_update` engine and
closes the window on success; on a SelfUpdateError it announces and stays open.
"""

from __future__ import annotations

from types import SimpleNamespace

import quill.core.self_update as self_update
from quill.ui.app_shell import AppShellFrame


def _frame(*, portable: bool):
    calls: list[str] = []
    frame = AppShellFrame.__new__(AppShellFrame)
    frame._announce = lambda msg, **k: calls.append(f"announce:{msg}")  # type: ignore[method-assign]
    frame._exit_requested = False
    frame._closing_in_progress = False
    frame._tray_icon = None
    frame._send_to_tray = lambda: calls.append("tray")  # type: ignore[method-assign]

    def close():
        calls.append("close")
        event = SimpleNamespace(
            CanVeto=lambda: True,
            Skip=lambda: calls.append("closed"),
            Veto=lambda: calls.append("veto"),
        )
        frame.handle_app_close(
            event,
            close_action="minimize",
            protected=False,
            confirm=lambda: None,
            shutdown=lambda: calls.append("shutdown"),
        )

    frame.frame = SimpleNamespace(Close=close)
    frame._running_portable_build = lambda: portable  # type: ignore[method-assign]
    frame._show_message_box = lambda *a, **k: calls.append("msgbox")  # type: ignore[method-assign]
    return frame, calls


def test_apply_now_portable_calls_begin_self_update_then_closes(monkeypatch, tmp_path):
    frame, calls = _frame(portable=True)
    got: dict = {}
    monkeypatch.setattr(self_update, "begin_self_update", lambda **kw: got.update(kw))
    target = tmp_path / "QuillRadio-Portable-2.0.3.zip"
    release = SimpleNamespace(version="2.0.3")

    frame._apply_update_and_restart(release, target)

    assert got["portable"] is True
    assert got["download_path"] == target
    assert "close" in calls
    assert "shutdown" in calls and "closed" in calls
    assert "tray" not in calls and "veto" not in calls


def test_apply_now_installed_passes_portable_false(monkeypatch, tmp_path):
    frame, calls = _frame(portable=False)
    got: dict = {}
    monkeypatch.setattr(self_update, "begin_self_update", lambda **kw: got.update(kw))

    frame._apply_update_and_restart(SimpleNamespace(version="2.0.3"), tmp_path / "Setup.exe")

    assert got["portable"] is False
    assert "close" in calls
    assert "shutdown" in calls and "closed" in calls
    assert "tray" not in calls and "veto" not in calls


def test_apply_now_failure_keeps_app_open(monkeypatch, tmp_path):
    frame, calls = _frame(portable=True)

    def boom(**kw):
        raise self_update.SelfUpdateError("nope")

    monkeypatch.setattr(self_update, "begin_self_update", boom)

    frame._apply_update_and_restart(SimpleNamespace(version="2.0.3"), tmp_path / "x.zip")

    assert "close" not in calls
    assert "msgbox" in calls
    assert frame._exit_requested is False


def test_downloaded_update_uses_the_exit_path_even_with_close_to_tray(monkeypatch):
    from quill.ui import update_download

    frame, calls = _frame(portable=True)
    frame._task_manager = SimpleNamespace(submit=lambda *a, **kw: None)
    frame._show_modal_dialog = lambda *a, **kw: None  # type: ignore[method-assign]

    def downloaded(*args, **kwargs):
        kwargs["close_app"]()

    monkeypatch.setattr(update_download, "download_and_offer_install", downloaded)
    frame._download_app_update(SimpleNamespace(version="3.0.0"))

    assert "shutdown" in calls and "closed" in calls
    assert "tray" not in calls and "veto" not in calls
