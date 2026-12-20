"""Issue #127: the AI connection verify must not block the UI thread (and the
screen reader) while a slow endpoint is contacted."""

from __future__ import annotations

import threading

import quill.ui.assistant_tools as assistant_tools
from quill.ui.assistant_tools import AssistantConnectionDialog


class _Button:
    def __init__(self) -> None:
        self.enabled = True

    def Enable(self, value: bool) -> None:  # noqa: N802
        self.enabled = value


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def SetLabel(self, value: str) -> None:  # noqa: N802
        self.text = value


class _Field:
    def GetValue(self) -> str:  # noqa: N802
        return "secret-key"


class _Wx:
    ICON_INFORMATION = 1
    ICON_WARNING = 2
    OK = 4

    def __init__(self) -> None:
        self.message_calls: list[tuple[str, str, int]] = []

    def CallAfter(self, func, *args) -> None:  # noqa: N802
        func(*args)

    def MessageBox(self, message: str, caption: str, flags: int) -> None:  # noqa: N802
        self.message_calls.append((message, caption, flags))


def _dialog(wx: _Wx) -> AssistantConnectionDialog:
    dialog = AssistantConnectionDialog.__new__(AssistantConnectionDialog)
    dialog._wx = wx
    dialog.dialog = object()  # A live parent while the asynchronous check finishes.
    dialog.verify_button = _Button()
    dialog.connection_status = _Label()
    dialog.api_key = _Field()
    dialog._current_settings = lambda: object()
    return dialog


def test_verify_runs_off_the_ui_thread(monkeypatch) -> None:
    wx = _Wx()
    dialog = _dialog(wx)

    worker_threads: list[str] = []
    message_calls: list[tuple[str, str, int, object]] = []

    def fake_verify(_settings, _key):
        worker_threads.append(threading.current_thread().name)
        return True, "Connection verified. Found 3 models."

    def fake_show_message_box(msg, caption, style, parent=None, *, announce=None):
        message_calls.append((msg, caption, style, parent))
        return 0

    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", fake_verify)
    monkeypatch.setattr(assistant_tools, "show_message_box", fake_show_message_box)

    main_thread = threading.current_thread().name
    dialog._on_verify_connection(object())

    # Give the worker thread a moment to finish (CallAfter runs inline here).
    for _ in range(100):
        if message_calls:
            break
        threading.Event().wait(0.01)

    assert worker_threads and worker_threads[0] != main_thread
    assert message_calls
    assert dialog.verify_button.enabled is True
    assert "verified" in dialog.connection_status.text.lower()


def test_verify_disables_button_and_shows_progress(monkeypatch) -> None:
    wx = _Wx()
    dialog = _dialog(wx)

    started = threading.Event()
    release = threading.Event()

    def fake_verify(_settings, _key):
        started.set()
        release.wait(1.0)
        return False, "Could not reach the AI endpoint."

    def fake_show_message_box(msg, caption, style, parent=None, *, announce=None):
        wx.message_calls.append((msg, caption, style))
        return 0

    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", fake_verify)
    monkeypatch.setattr(assistant_tools, "show_message_box", fake_show_message_box)

    dialog._on_verify_connection(object())
    started.wait(1.0)

    # While the worker is still running, the button is disabled and progress shown.
    assert dialog.verify_button.enabled is False
    assert dialog.connection_status.text == "Verifying connection..."

    release.set()
    for _ in range(100):
        if wx.message_calls:
            break
        threading.Event().wait(0.01)
    assert dialog.verify_button.enabled is True


def test_e1_15_reveal_keeps_the_key_field_before_its_button_in_tab_order() -> None:
    """#4715 E1-15 (#3596): the recreated key field stays in its tab position."""
    import pytest

    wx = pytest.importorskip("wx")
    from tests.wx_session import shared_wx_app

    shared_wx_app()
    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        label = wx.StaticText(panel, label="API &key:")
        dialog = AssistantConnectionDialog.__new__(AssistantConnectionDialog)
        dialog._wx = wx
        dialog.dialog = frame
        dialog.api_key_row = wx.BoxSizer(wx.HORIZONTAL)
        dialog.api_key = wx.TextCtrl(panel, style=wx.TE_PASSWORD)
        dialog.api_key.SetValue("sk-secret")
        dialog.reveal_api_key = wx.Button(panel, label="Reveal")
        after = wx.TextCtrl(panel)
        dialog.api_key_row.Add(dialog.api_key, 1)
        dialog.api_key_row.Add(dialog.reveal_api_key, 0)
        dialog._api_key_revealed = False
        for revealed in (True, False):
            dialog._set_api_key_revealed(revealed)
            order = list(panel.GetChildren())
            assert order.index(label) < order.index(dialog.api_key)
            assert order.index(dialog.api_key) + 1 == order.index(dialog.reveal_api_key)
            assert order.index(dialog.reveal_api_key) < order.index(after)
            assert dialog.api_key.GetValue() == "sk-secret"
    finally:
        frame.Destroy()
