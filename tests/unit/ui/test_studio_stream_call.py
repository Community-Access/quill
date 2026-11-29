"""Stream a call: the window and the Go Live button that opens it."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
import wx

from quill.apps.studio_stream_call import StudioStreamCallMixin
from quill.core import stream_call as sc
from quill.core.streaming import StreamSettings, StreamSource
from quill.ui.studio_go_live import GoLiveDialog
from quill.ui.studio_stream_call import StreamCallDialog

ROWS = (
    StreamSource("microphone", "Microphone", on=True),
    StreamSource("system", "System sound", on=True),
    StreamSource("app-zoom.exe", "Zoom sound"),
    StreamSource("app-tgdropdeck.exe", "TG Drop Deck sound"),
    StreamSource("app-chrome.exe", "chrome sound"),
)


@pytest.fixture
def parent(wx_session_app):
    frame = wx.Frame(None)
    yield frame
    frame.Destroy()


def _dialog(parent, **changes):
    calls = {"tests": 0, "refresh": 0}

    def refresh(plan):
        calls["refresh"] += 1
        return plan

    def play():
        calls["tests"] += 1

    plan = sc.plan_from_sources(ROWS, build=22631)
    dialog = StreamCallDialog(parent, plan, refresh=changes.get("refresh", refresh), play_test=play)
    return dialog, calls


def test_roles_start_as_guessed_and_the_report_follows_a_change(parent) -> None:
    dialog, _ = _dialog(parent)
    try:
        roles = {p.label: p.role for p in dialog.plan.programs}
        assert roles["Zoom"] == sc.ROLE_CALL
        assert roles["TG Drop Deck"] == sc.ROLE_SOUNDS
        assert roles["chrome"] == sc.ROLE_OUT
        assert "TG Drop Deck is in the stream once" in dialog.report.GetValue()
        row = next(i for i, p in enumerate(dialog.plan.programs) if p.label == "TG Drop Deck")
        dialog.list.Select(row)
        dialog.role.SetSelection(2)  # Left out
        dialog._role_changed(None)
        assert "TG Drop Deck is in the stream" not in dialog.report.GetValue()
        assert dialog.list.GetItemText(row, 1) == sc.ROLE_LABELS[sc.ROLE_OUT]
        assert dialog.chosen().by_role(sc.ROLE_OUT)
    finally:
        dialog.Destroy()


def test_showing_a_row_does_not_change_it(parent) -> None:
    dialog, _ = _dialog(parent)
    try:
        before = dialog.plan
        for row in range(len(dialog.plan.programs)):
            dialog.list.Select(row)
            dialog._show_role()
        assert dialog.plan == before
    finally:
        dialog.Destroy()


def test_the_cable_steps_and_warning_appear_only_when_asked_for(parent) -> None:
    dialog, _ = _dialog(parent)
    try:
        assert "VB-CABLE" not in dialog.steps.GetValue()
        dialog.callers.SetValue(True)
        dialog._flags_changed(None)
        assert "VB-CABLE" in dialog.steps.GetValue()
        dialog.listen.SetValue(True)
        dialog._flags_changed(None)
        assert "Listen to this device is on for a cable" in dialog.report.GetValue()
    finally:
        dialog.Destroy()


def test_refresh_and_the_test_sound_reach_their_callbacks(parent) -> None:
    dialog, calls = _dialog(parent)
    try:
        dialog._on_refresh(None)
        assert calls["refresh"] == 1
        dialog._play_test()
        assert calls["tests"] == 1
    finally:
        dialog.Destroy()


def test_go_live_button_applies_the_plan_to_its_rows(parent) -> None:
    seen = []

    def stream_call(current):
        seen.append(current)
        return sc.apply_plan(current, sc.plan_from_sources(current, build=22631))

    dialog = GoLiveDialog(
        parent,
        StreamSettings(host="radio.example.org", sources=ROWS),
        "pw",
        check=lambda s, p, done: None,
        test=lambda s, p: None,
        confirm=lambda text, title: True,
        stream_call=stream_call,
    )
    try:
        dialog._on_stream_call(None)
        on = {s.source_id: s.on for s in dialog.sources}
        assert on["app-zoom.exe"] and on["app-tgdropdeck.exe"]
        assert not on["system"] and not on["app-chrome.exe"]
        assert dialog.checked is None  # the settings changed, so a new check is needed
    finally:
        dialog.Destroy()


def test_the_mixin_saves_roles_and_announces_the_result(parent, monkeypatch, tmp_path) -> None:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    said: list[str] = []
    host = SimpleNamespace(frame=parent, _announce=said.append)
    host._call_prefs = lambda: StudioStreamCallMixin._call_prefs(host)
    host._save_call_prefs = lambda plan: StudioStreamCallMixin._save_call_prefs(host, plan)
    host._play_call_test_sound = lambda: None
    host._stream_choices = lambda rows: (list(rows), {})

    def modal(dialog, _title):
        return wx.ID_OK

    host._show_modal_dialog = modal
    result = StudioStreamCallMixin._stream_call(host, ROWS, {})
    on = {s.source_id: s.on for s in result}
    assert on["app-zoom.exe"] and not on["system"]
    assert said == ["In the stream: Zoom, TG Drop Deck."]
    saved = StudioStreamCallMixin._call_prefs(host)
    assert saved["roles"]["app-tgdropdeck.exe"] == sc.ROLE_SOUNDS
