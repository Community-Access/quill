"""F1 headings never show a wx default window name (finding #2731).

wx gives every unnamed control a toolkit identifier ("searchCtrl", "gauge",
"notebook", "wxSpinCtrlDouble", ...). Shown as the help window's heading, a
screen reader reads that identifier as if it were the control's name. An
unnamed control must fall back exactly as an unnamed button or text field
already does, and a control the app named keeps its name.
"""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core import control_help  # noqa: E402
from quill.ui import app_context_help  # noqa: E402


def _topic_for(control: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: control))
    _surface, ctrl = app_context_help.topics_for(control, wx)
    return ctrl


def _build(kind: str, parent: Any) -> Any:
    if kind == "SearchCtrl":
        return wx.SearchCtrl(parent)
    if kind == "Gauge":
        return wx.Gauge(parent)
    if kind == "Notebook":
        return wx.Notebook(parent)
    if kind == "SpinCtrlDouble":
        return wx.SpinCtrlDouble(parent)
    if kind == "StaticBitmap":
        return wx.StaticBitmap(parent, bitmap=wx.Bitmap(1, 1))
    if kind == "SpinButton":
        return wx.SpinButton(parent)
    if kind == "SplitterWindow":
        return wx.SplitterWindow(parent)
    raise AssertionError(kind)


_KINDS = [
    "SearchCtrl",
    "Gauge",
    "Notebook",
    "SpinCtrlDouble",
    "StaticBitmap",
    "SpinButton",
    "SplitterWindow",
]


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None, title="Heading test")
    yield window
    window.Destroy()


@pytest.mark.parametrize("kind", _KINDS)
def test_unnamed_control_gets_the_fallback_heading(kind: str, frame: Any, monkeypatch) -> None:
    panel = wx.Panel(frame)
    control = _build(kind, panel)
    default_name = control.GetName()
    # The same fallback an unnamed wx.Button already gets.
    button = wx.Button(panel)
    expected_heading = _topic_for(button, monkeypatch).title

    ctrl = _topic_for(control, monkeypatch)

    assert ctrl.title == expected_heading == "This control"
    assert default_name not in ctrl.title
    assert not ctrl.body.startswith(default_name)
    assert control_help.role_usage(type(control).__name__) in ctrl.body


@pytest.mark.parametrize("kind", _KINDS)
def test_named_control_keeps_its_meaningful_name(kind: str, frame: Any, monkeypatch) -> None:
    panel = wx.Panel(frame)
    control = _build(kind, panel)
    control.SetName("Download progress")

    ctrl = _topic_for(control, monkeypatch)

    assert ctrl.title == "Download progress"
