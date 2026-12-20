"""Quillin preferences and Reopen Last Session (#4712 rows 18 and 19).

- A Quillin setting hidden by its condition takes its description line with it.
- Reopen Last Session says what Forget did, says when nothing was checked, and
  rows rebuilt after a Forget keep their F1 help.
"""

from __future__ import annotations

import pytest

wx = pytest.importorskip("wx")

from quill.core.session_restore import SessionEntry  # noqa: E402
from quill.ui import session_restore_dialog  # noqa: E402
from quill.ui.quillin_prefs_dialog import _build_setting, _wire_conditions  # noqa: E402


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


# -- Row 18: Quillin preferences ------------------------------------------- #


def _panel_with(frame, settings, current):
    panel = wx.Panel(frame)
    sizer = wx.BoxSizer(wx.VERTICAL)
    panel.SetSizer(sizer)
    refs: list = []
    for setting in settings:
        _build_setting(panel, sizer, setting, current, refs, wx)
    _wire_conditions(refs, wx)
    return {ref.key: ref for ref in refs}


_SETTINGS = [
    {"key": "advanced", "label": "Advanced", "type": "boolean", "default": False},
    {
        "key": "depth",
        "label": "Depth",
        "type": "string",
        "description": "How far to look.",
        "visible_when": {"setting": "advanced", "equals": True},
    },
    {
        "key": "speed",
        "label": "Speed",
        "type": "string",
        "description": "How fast to go.",
        "enabled_when": {"setting": "advanced", "equals": True},
    },
]


def test_a_hidden_setting_hides_its_description(frame) -> None:
    refs = _panel_with(frame, _SETTINGS, {"advanced": False})
    depth = refs["depth"]
    assert depth.hint is not None
    assert depth.hint.GetLabel() == "How far to look."
    assert not depth.ctrl.IsShown()
    assert not depth.hint.IsShown()

    refs["advanced"].ctrl.SetValue(True)
    event = wx.CommandEvent(wx.wxEVT_CHECKBOX, refs["advanced"].ctrl.GetId())
    event.SetEventObject(refs["advanced"].ctrl)
    refs["advanced"].ctrl.GetEventHandler().ProcessEvent(event)
    assert depth.ctrl.IsShown()
    assert depth.hint.IsShown()


def test_a_disabled_setting_disables_its_description(frame) -> None:
    refs = _panel_with(frame, _SETTINGS, {"advanced": False})
    speed = refs["speed"]
    assert not speed.ctrl.IsEnabled()
    assert not speed.hint.IsEnabled()


# -- Row 19: Reopen Last Session ------------------------------------------- #


def _entries(tmp_path, count: int = 3) -> tuple[SessionEntry, ...]:
    out = []
    for index in range(count):
        target = tmp_path / f"doc{index}.txt"
        target.write_text("x", encoding="utf-8")
        out.append(SessionEntry(path=str(target), exists=True))
    return tuple(out)


def _boxes(dialog) -> list:
    found: list = []

    def walk(window) -> None:
        for child in window.GetChildren():
            if isinstance(child, wx.CheckBox):
                found.append(child)
            walk(child)

    walk(dialog)
    return found


def _script(monkeypatch, steps):
    """Answer each showing of the dialog with the next step's result."""
    seen: list = []

    def fake_show(dialog, _title):
        step = steps.pop(0)
        return step(dialog, seen)

    monkeypatch.setattr(session_restore_dialog, "show_modal_dialog", fake_show)
    return seen


def _uncheck_all_but(keep: int):
    def step(dialog, _seen):
        for index, box in enumerate(_boxes(dialog)):
            box.SetValue(index == keep)
        return wx.ID_DELETE

    return step


def test_rebuilt_rows_keep_their_f1_help(frame, tmp_path, monkeypatch, wx_call_after) -> None:
    from quill.ui.app_context_help import ensure_help_provider

    # SetHelpText stores nothing without a provider; every app installs one.
    ensure_help_provider(wx)
    wx_call_after()

    def inspect(dialog, seen):
        seen.extend(box.GetHelpText() for box in _boxes(dialog))
        return wx.ID_CANCEL

    seen = _script(monkeypatch, [_uncheck_all_but(0), inspect])
    session_restore_dialog.ask_session_restore(frame, _entries(tmp_path), announce=lambda _m: None)
    assert len(seen) == 2
    assert all("Checked means Open Checked opens it" in text for text in seen), seen


def test_forget_says_what_it_did(frame, tmp_path, monkeypatch, wx_call_after) -> None:
    wx_call_after()
    said: list[str] = []
    _script(monkeypatch, [_uncheck_all_but(0), lambda _d, _s: wx.ID_CANCEL])
    answer = session_restore_dialog.ask_session_restore(
        frame, _entries(tmp_path), announce=said.append
    )
    assert said == ["Forgot 1 document. 2 still remembered. The files themselves are untouched."]
    assert len(answer.remembered) == 2


def test_forget_with_nothing_checked_says_so(frame, tmp_path, monkeypatch, wx_call_after) -> None:
    wx_call_after()
    said: list[str] = []
    _script(monkeypatch, [_uncheck_all_but(-1), lambda _d, _s: wx.ID_CANCEL])
    answer = session_restore_dialog.ask_session_restore(
        frame, _entries(tmp_path), announce=said.append
    )
    assert said == ["Nothing is checked, so nothing was forgotten."]
    assert len(answer.remembered) == 3


def test_open_checked_with_nothing_checked_says_so(frame, tmp_path, monkeypatch) -> None:
    def open_none(dialog, _seen):
        for box in _boxes(dialog):
            box.SetValue(False)
        return wx.ID_OK

    _script(monkeypatch, [open_none])
    answer = session_restore_dialog.ask_session_restore(frame, _entries(tmp_path))
    assert answer.open_paths == ()
    assert "Nothing was checked, so nothing reopened." in answer.spoken
