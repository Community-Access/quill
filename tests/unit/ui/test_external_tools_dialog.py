"""#3044: Help > External Tools opens without waiting on the version probes.

The window used to run every tool's ``--version`` probe on the UI thread before
it was even built, so one slow or hung executable froze the keyboard for up to
the probe timeout. It now opens from the static definitions and fills in each
tool's status when the background probe returns; a late result after the window
has closed is dropped.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.external_tools as external_tools
from quill.core.external_tools import TOOL_DEFINITIONS, ExternalToolStatus
from quill.ui.main_frame import MainFrame

wx = pytest.importorskip("wx")


class _TaskManager:
    def __init__(self) -> None:
        self.submitted: list[dict[str, Any]] = []

    def submit(self, name: str, func: Any, **kwargs: Any) -> None:
        self.submitted.append({"name": name, "func": func, **kwargs})


def _status(definition: Any) -> ExternalToolStatus:
    return ExternalToolStatus(
        definition=definition,
        installed=True,
        path=f"C:/tools/{definition.tool_id}.exe",
        source="system",
        version=f"{definition.name} 9.9",
    )


def _host(frame: Any, on_modal: Any) -> SimpleNamespace:
    host = SimpleNamespace(
        _wx=wx,
        frame=frame,
        _task_manager=_TaskManager(),
        statuses=[],
        copied=[],
    )
    host._set_status = host.statuses.append
    host._copy_to_clipboard = lambda text: host.copied.append(text) or True
    host.open_pandoc_wizard = lambda: None

    def show_modal(dialog: Any, _title: str) -> int:
        return on_modal(dialog)  # the window destroys its own dialog afterwards

    host._show_modal_dialog = show_modal
    return host


def _details(dialog: Any) -> str:
    for child in dialog.GetChildren():
        if isinstance(child, wx.TextCtrl):
            return child.GetValue()
    raise AssertionError("no details control")


def test_the_window_opens_before_any_tool_is_probed(wx_session_app, monkeypatch) -> None:
    probed: list[str] = []

    def slow_detect(definition: Any) -> ExternalToolStatus:
        probed.append(definition.tool_id)
        return _status(definition)

    monkeypatch.setattr(external_tools, "detect_tool", slow_detect)
    frame = wx.Frame(None)
    seen: dict[str, Any] = {}
    try:

        def on_modal(dialog: Any) -> int:
            seen["probed_at_open"] = list(probed)
            seen["details_at_open"] = _details(dialog)
            task = host._task_manager.submitted[0]
            # The worker runs the probe; its result arrives on the UI thread.
            task["on_success"]("op", task["func"]())
            seen["details_after"] = _details(dialog)
            return wx.ID_OK

        host = _host(frame, on_modal)
        MainFrame.show_external_tools_dialog(host)
    finally:
        frame.Destroy()

    assert seen["probed_at_open"] == [], "a tool was probed on the UI thread before opening"
    first = TOOL_DEFINITIONS[0]
    assert f"checking whether {first.name} is installed" in seen["details_at_open"]
    assert f"Version: {first.name} 9.9" in seen["details_after"]
    assert sorted(probed) == sorted(d.tool_id for d in TOOL_DEFINITIONS)


def test_a_probe_that_finishes_after_closing_is_dropped(wx_session_app) -> None:
    frame = wx.Frame(None)
    try:
        host = _host(frame, lambda _dialog: wx.ID_OK)
        MainFrame.show_external_tools_dialog(host)
        task = host._task_manager.submitted[0]
        # The window and its controls are gone: a late result must not touch them.
        task["on_success"]("op", [_status(d) for d in TOOL_DEFINITIONS])
        task["on_failure"]("op", TimeoutError("hung"))
    finally:
        frame.Destroy()


def test_copy_install_command_does_not_probe_again(wx_session_app, monkeypatch) -> None:
    def no_probe(_definition: Any) -> ExternalToolStatus:
        raise AssertionError("copying the install command probed the tool")

    monkeypatch.setattr(external_tools, "detect_tool", no_probe)
    frame = wx.Frame(None)
    try:

        def on_modal(dialog: Any) -> int:
            for child in dialog.GetChildren():
                if isinstance(child, wx.Button) and child.GetLabel() == "Copy Install Command":
                    child.ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, child.GetId()))
            return wx.ID_OK

        host = _host(frame, on_modal)
        MainFrame.show_external_tools_dialog(host)
    finally:
        frame.Destroy()
    assert host.copied == [TOOL_DEFINITIONS[0].install_command]


def _open_wizard(dialog: Any) -> None:
    for child in dialog.GetChildren():
        if isinstance(child, wx.Button) and child.GetLabel() == "Open Wizard":
            child.ProcessEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, child.GetId()))


def test_open_wizard_starts_after_the_window_closes_and_restores_focus(
    wx_session_app,
) -> None:
    frame = wx.Frame(None)
    try:
        events: list[str] = []

        def on_modal(dialog: Any) -> int:
            _open_wizard(dialog)
            events.append("modal-returned")
            return wx.ID_OK

        host = _host(frame, on_modal)
        host.editor = SimpleNamespace(SetFocus=lambda: events.append("focus-editor"))
        host.open_pandoc_wizard = lambda: events.append("wizard")
        MainFrame.show_external_tools_dialog(host)
    finally:
        frame.Destroy()
    assert events == ["modal-returned", "wizard", "focus-editor"]


def test_a_cancelled_wizard_still_restores_focus(wx_session_app) -> None:
    frame = wx.Frame(None)
    try:
        events: list[str] = []
        host = _host(frame, lambda dialog: _open_wizard(dialog) or wx.ID_OK)

        def wizard() -> None:
            events.append("wizard")
            raise RuntimeError("cancelled")

        host.editor = SimpleNamespace(SetFocus=lambda: events.append("focus-editor"))
        host.open_pandoc_wizard = wizard
        with pytest.raises(RuntimeError):
            MainFrame.show_external_tools_dialog(host)
    finally:
        frame.Destroy()
    assert events == ["wizard", "focus-editor"]
