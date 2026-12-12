"""Quill Weather's reading boxes are the plain EDIT control, never RichEdit.

A braille user with JAWS 2027 found every Weather report blank on the display:
a cursor on an empty line. A probe run twice on a real display showed every
RichEdit box (``TE_RICH2``) blank and every plain EDIT box correct, so 3.0.1
moved every multi-line read-only box in Weather to the plain control
(``quill/ui/weather/reading_box.py``). This file pins three things: no Weather
module asks for RichEdit or passes a report to the constructor (which would
make wx fall back to RichEdit above 64 KB), and a plain box really holds a
report far longer than 64 KB when filled after it is made.
"""

from __future__ import annotations

import ast
import ctypes
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui.weather import reading_box  # noqa: E402


@pytest.mark.parametrize(("platform", "expected"), [("__WXMSW__", 18), ("__WXGTK__", 15)])
def test_active_alerts_positions_before_focus(monkeypatch, platform, expected):
    from quill.apps.weather_home import WeatherHomeMixin

    monkeypatch.setattr(wx, "Platform", platform)
    actions = []
    prefix = "Hill 🌦\nMorning\n"
    box = SimpleNamespace(
        GetValue=lambda: prefix + "Alerts",
        GetWindowStyleFlag=lambda: reading_box.style(wx),
        SetInsertionPoint=lambda at: actions.append(("caret", at)),
        ShowPosition=lambda at: actions.append(("scroll", at)),
        SetFocus=lambda: actions.append(("focus", None)),
    )
    host = SimpleNamespace(
        frame=SimpleNamespace(IsShown=lambda: True, IsIconized=lambda: False),
        _home_location=lambda: "Hill",
        _home_report=box,
        _home_alerts_at=len(prefix),
        _home_stale=lambda: False,
    )
    WeatherHomeMixin.open_weather_center(host, focus_alerts=True)
    assert actions == [("caret", expected), ("scroll", expected), ("focus", None)]


ROOT = Path(__file__).resolve().parents[4]

#: Every module that builds a window for Quill Weather.
WEATHER_MODULES = sorted([
    *(ROOT / "quill" / "apps").glob("weather*.py"),
    *(ROOT / "quill" / "ui" / "weather").glob("*.py"),
])

#: Longer than the 64 KB a plain EDIT can be created holding, and longer than
#: its 30,000-character default typing limit: the length the probe proved.
LONG_REPORT = ("Temperature: 60 degrees, light wind from the west, clear sky.\n") * 2500


def _text_ctrl_calls(path: Path) -> list[ast.Call]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    calls = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "TextCtrl"
        ):
            calls.append(node)
    return calls


def _class_name(ctrl: Any) -> str:
    buffer = ctypes.create_unicode_buffer(64)
    ctypes.windll.user32.GetClassNameW(ctrl.GetHandle(), buffer, 64)  # type: ignore[attr-defined]
    return buffer.value


def test_the_style_is_plain_multiline_read_only_and_wrapped() -> None:
    style = reading_box.style(wx)
    assert style & wx.TE_MULTILINE and style & wx.TE_READONLY and style & wx.TE_WORDWRAP
    assert not style & wx.TE_RICH2
    assert not style & wx.TE_RICH
    assert not style & wx.TE_AUTO_URL


def test_the_modules_were_found() -> None:
    names = {path.name for path in WEATHER_MODULES}
    assert {"weather_home.py", "alert_window.py", "text_report_dialog.py"} <= names


@pytest.mark.parametrize("path", WEATHER_MODULES, ids=lambda p: p.name)
def test_no_weather_module_asks_for_rich_edit(path: Path) -> None:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    # Testing a box's own style for the flags (``GetWindowStyleFlag() & ...``,
    # how reading_box.position tells a rich box) reads them; it asks for nothing.
    reads = {
        id(inner)
        for node in ast.walk(tree)
        if isinstance(node, ast.BinOp)
        and isinstance(node.op, ast.BitAnd)
        and "GetWindowStyleFlag" in ast.unparse(node.left)
        for inner in ast.walk(node.right)
    }
    asked = {
        node.attr
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and node.attr in {"TE_RICH", "TE_RICH2", "TE_AUTO_URL"}
        and id(node) not in reads
    }
    assert asked == set()


@pytest.mark.parametrize("path", WEATHER_MODULES, ids=lambda p: p.name)
def test_no_reading_box_is_filled_through_its_constructor(path: Path) -> None:
    for call in _text_ctrl_calls(path):
        style = next((kw.value for kw in call.keywords if kw.arg == "style"), None)
        flags = ast.unparse(style) if style is not None else ""
        is_reading_box = "reading_box.style" in flags or "reading_style" in flags
        is_reading_box = is_reading_box or ("TE_MULTILINE" in flags and "TE_READONLY" in flags)
        if not is_reading_box:
            continue
        assert not any(kw.arg == "value" for kw in call.keywords), (path.name, call.lineno)
        assert len(call.args) <= 1, (path.name, call.lineno)  # parent only; no positional value


@pytest.mark.skipif(sys.platform != "win32", reason="the native control is a Windows matter")
def test_a_report_over_64_kb_fills_a_plain_box(wx_session_app: Any) -> None:
    frame = wx.Frame(None)
    try:
        box = wx.TextCtrl(frame, style=reading_box.style(wx))
        box.ChangeValue(LONG_REPORT)
        assert len(LONG_REPORT) > 0xFFFF
        assert box.GetValue() == LONG_REPORT
        assert _class_name(box) == "Edit"  # not RICHEDIT50W
        prefix = "Hill 🌦\nMorning\n"
        box.ChangeValue(prefix + "Alerts")
        at = reading_box.position(box, box.GetValue(), len(prefix))
        assert box.GetRange(at, at + 6) == "Alerts"
    finally:
        frame.Destroy()


@pytest.mark.skipif(sys.platform != "win32", reason="the native control is a Windows matter")
def test_the_text_report_window_is_plain_with_a_long_report(wx_session_app: Any) -> None:
    from quill.ui.weather.text_report_dialog import TextReportDialog

    dialog = TextReportDialog(
        None, intro="Intro", text=LONG_REPORT, box_name="Report", box_help="Help"
    )
    try:
        assert _class_name(dialog._box) == "Edit"
        assert dialog._box.GetValue() == LONG_REPORT
    finally:
        dialog.dialog.Destroy()


@pytest.mark.skipif(sys.platform != "win32", reason="the native control is a Windows matter")
def test_the_feed_status_window_is_plain_with_a_long_report(wx_session_app: Any) -> None:
    from quill.ui.weather.feed_status_dialog import FeedStatusDialog

    dialog = FeedStatusDialog(None, text=LONG_REPORT)
    try:
        assert _class_name(dialog._box) == "Edit"
        assert dialog._box.GetValue() == LONG_REPORT
    finally:
        dialog.dialog.Destroy()
