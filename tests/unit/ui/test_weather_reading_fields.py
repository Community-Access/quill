"""The shared windows Quill Weather opens show their text through reading_field.

Reported 2026-12-01: "the read-only edit fields are not showing a lot of text
as you arrow down". Every multi-line read-only box Quill Weather can reach in a
shared window (AI, F1 help, tutorials, About, updates, Activity, Choose What's
Turned On) is now built by :func:`quill.ui.read_only_text.reading_field`. This
file pins that two ways: no module here builds such a box by hand, and the
windows that hold one give it a reading-sized minimum that grows with them.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui import read_only_text  # noqa: E402
from tests.wx_session import set_help_provider  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]

#: The shared windows migrated for Quill Weather 3.0.0.
MIGRATED = (
    "quill/ui/about_notices.py",
    "quill/ui/activity_window.py",
    "quill/ui/app_features_dialog.py",
    "quill/ui/context_help.py",
    "quill/ui/hosted_ai_dialogs.py",
    "quill/ui/hosted_ai_own_key.py",
    "quill/ui/tutorials_window.py",
    "quill/ui/update_download.py",
    "quill/ui/update_notice.py",
    "quill/ui/updates/channel_risk_dialog.py",
    "quill/ui/updates/release_channel_dialog.py",
    "quill/ui/updates/return_to_stable_dialog.py",
    "quill/ui/updates/update_history_dialog.py",
)

#: Windows whose every field goes through hosted_ai_dialogs._read_only.
THROUGH_READ_ONLY = (
    "quill/ui/hosted_ai_chat.py",
    "quill/ui/hosted_ai_chatgpt.py",
    "quill/ui/hosted_ai_connections.py",
    "quill/ui/hosted_ai_result.py",
)


def _hand_built_reading_boxes(path: Path) -> list[int]:
    """Lines of ``wx.TextCtrl(..., style=...TE_MULTILINE...TE_READONLY...)`` calls."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[int] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "TextCtrl"):
            continue
        style = next((kw.value for kw in node.keywords if kw.arg == "style"), None)
        if style is None:
            continue
        flags = ast.unparse(style)
        if "TE_MULTILINE" in flags and "TE_READONLY" in flags:
            found.append(node.lineno)
    return found


@pytest.mark.parametrize("relative", MIGRATED + THROUGH_READ_ONLY)
def test_no_reading_box_is_built_by_hand(relative: str) -> None:
    assert _hand_built_reading_boxes(ROOT / relative) == []


@pytest.mark.parametrize("relative", MIGRATED)
def test_each_migrated_module_uses_the_builder(relative: str) -> None:
    source = (ROOT / relative).read_text(encoding="utf-8")
    assert "reading_field(" in source


@pytest.mark.parametrize("relative", THROUGH_READ_ONLY)
def test_the_ai_windows_use_the_shared_read_only_field(relative: str) -> None:
    source = (ROOT / relative).read_text(encoding="utf-8")
    assert "_read_only(" in source


@pytest.fixture
def measured(wx_session_app: Any, monkeypatch: pytest.MonkeyPatch) -> Any:
    """Minimums measured from the font alone, whatever the test display is."""
    monkeypatch.setattr(read_only_text, "_work_area_size", lambda _window: None)
    set_help_provider(wx.SimpleHelpProvider())
    return wx_session_app


def _lines_tall(ctrl: Any) -> float:
    return ctrl.GetMinSize().height / max(1, ctrl.GetCharHeight())


def _grows(ctrl: Any) -> bool:
    item = ctrl.GetContainingSizer().GetItem(ctrl)
    return item.GetProportion() >= 1 and bool(item.GetFlag() & wx.EXPAND)


def test_the_ai_answer_window_shows_ten_lines_and_grows(measured: Any) -> None:
    from quill.ui.hosted_ai_pad import AiResultFrame

    frame = AiResultFrame(
        None,
        action="rewrite",
        text="An answer.\n\nIn two paragraphs.",
        used="",
        on_replace=None,
        on_insert=None,
        on_again=None,
        announce=lambda _t: None,
    )
    try:
        answer = frame.FindWindowByName("The answer")
        assert answer.GetWindowStyleFlag() & wx.TE_RICH2  # RichEdit, as it was
        # Ten, not twenty: the window also holds its buttons and Requests,
        # which must stay on screen at 200 percent.
        assert _lines_tall(answer) >= 10
        assert _grows(answer)
    finally:
        frame.Destroy()


def test_the_ai_answer_window_opens_big_enough_for_its_answer(wx_session_app: Any) -> None:
    from quill.ui.hosted_ai_pad import AiResultFrame

    frame = AiResultFrame(
        None,
        action="rewrite",
        text="An answer.",
        used="",
        on_replace=None,
        on_insert=None,
        on_again=None,
        announce=lambda _t: None,
    )
    try:
        answer = frame.FindWindowByName("The answer")
        assert frame.GetSize().height >= answer.GetMinSize().height
        assert frame.GetSize().width >= answer.GetMinSize().width
    finally:
        frame.Destroy()


def test_a_short_ai_status_stays_short_and_narrow(measured: Any) -> None:
    from quill.ui.hosted_ai_dialogs import _read_only

    frame = wx.Frame(None)
    try:
        sizer = wx.BoxSizer(wx.VERTICAL)
        frame.SetSizer(sizer)
        status = _read_only(frame, sizer, "Status", "Ready.", "help", grow=False)
        assert _lines_tall(status) < 5
        assert not _grows(status)
        assert status.GetMinSize().width < status.GetCharWidth() * read_only_text.READING_CHARS
    finally:
        frame.Destroy()


def test_f1_help_shows_twenty_lines(measured: Any) -> None:
    from quill.core.help import HelpTopic
    from quill.ui.context_help import ContextHelpDialog

    dialog = ContextHelpDialog(None, None, HelpTopic("t", "Title", "Body"))
    try:
        body = dialog.FindWindowByName("Help text")
        assert _lines_tall(body) >= read_only_text.READING_LINES
        assert _grows(body)
    finally:
        dialog.Destroy()


def test_update_history_details_show_ten_lines_and_grow(measured: Any) -> None:
    from quill.ui.updates.update_history_dialog import UpdateHistoryDialog

    dialog = UpdateHistoryDialog(None, app_name="Quill Weather", events=[])
    try:
        assert _lines_tall(dialog._details) >= 10
        assert _grows(dialog._details)
    finally:
        dialog.Destroy()


def test_a_frame_holding_one_panel_is_never_sized_below_its_contents(
    wx_session_app: Any,
) -> None:
    from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading

    frame = wx.Frame(None)
    try:
        panel = wx.Panel(frame)
        sizer = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(sizer)
        field = reading_field(panel, "Text", name="Answer", min_lines=10)
        add_reading_field(sizer, field)
        sizer.Add(wx.Button(panel, label="Close"), 0, wx.ALL, 8)
        size_window_for_reading(frame)
        floor = frame.GetMinSize()
        assert floor.height > field.GetMinSize().height
        assert floor.width >= field.GetMinSize().width
        assert frame.GetSize().height >= floor.height
    finally:
        frame.Destroy()
