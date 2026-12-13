"""Slider keys on a stereo position spin box, and the one sentence they leave behind."""

from __future__ import annotations

from unittest.mock import Mock

import pytest
import wx

from quill.apps import capture_pan
from quill.core.demo_recording import SoundSource
from quill.ui import pan_keys
from quill.ui.pan_keys import PAN_SETTLE_MS, PanPositionKeys, pan_key_target


class _Key:
    """A stand-in key press: a real one needs focus, and focus needs a screen."""

    def __init__(self, code: int, *, modifiers: bool = False) -> None:
        self.code = code
        self.modifiers = modifiers
        self.skipped = False

    def GetKeyCode(self) -> int:  # noqa: N802 - wx's name
        return self.code

    def HasAnyModifiers(self) -> bool:  # noqa: N802 - wx's name
        return self.modifiers

    def Skip(self, skip: bool = True) -> None:  # noqa: N802 - wx's name
        self.skipped = skip


class _Clock:
    """Stands in for wx.CallLater: holds each wait so a test can end it."""

    def __init__(self) -> None:
        self.waits: list[tuple[int, object, Mock]] = []

    def __call__(self, delay_ms: int, func: object) -> Mock:
        timer = Mock(fired=False)
        self.waits.append((delay_ms, func, timer))
        return timer

    def live(self) -> list[tuple[int, object, Mock]]:
        return [w for w in self.waits if not (w[2].Stop.called or w[2].fired)]

    def settle(self) -> None:
        live = self.live()
        assert len(live) == 1, "one wait at a time, however many keys"
        delay, func, timer = live[0]
        assert delay == PAN_SETTLE_MS
        timer.fired = True
        func()  # type: ignore[operator]


@pytest.mark.parametrize(
    ("key", "value", "expected"),
    [
        (wx.WXK_PAGEUP, 0, 10),
        (wx.WXK_PAGEUP, 95, 100),
        (wx.WXK_PAGEUP, 100, 100),
        (wx.WXK_NUMPAD_PAGEUP, -30, -20),
        (wx.WXK_PAGEDOWN, 0, -10),
        (wx.WXK_PAGEDOWN, -95, -100),
        (wx.WXK_PAGEDOWN, -100, -100),
        (wx.WXK_NUMPAD_PAGEDOWN, 30, 20),
        (wx.WXK_HOME, 42, -100),
        (wx.WXK_NUMPAD_HOME, 42, -100),
        (wx.WXK_END, -42, 100),
        (wx.WXK_NUMPAD_END, -42, 100),
        (wx.WXK_UP, 0, None),
        (ord("5"), 0, None),
    ],
)
def test_keys_move_the_position_and_clamp(key, value, expected):
    assert pan_key_target(key, value) == expected


@pytest.fixture
def pan_box(wx_session_app):
    frame = wx.Frame(None)
    spin = wx.SpinCtrl(frame, min=-100, max=100, initial=0)
    said: list[str] = []
    clock = _Clock()
    keys = PanPositionKeys(spin, said.append, schedule=clock)
    yield spin, keys, said, clock
    frame.Destroy()


def test_page_home_and_end_move_the_box_and_are_consumed(pan_box):
    spin, keys, _said, _clock = pan_box
    for code, expected in [
        (wx.WXK_PAGEUP, 10),
        (wx.WXK_PAGEUP, 20),
        (wx.WXK_PAGEDOWN, 10),
        (wx.WXK_HOME, -100),
        (wx.WXK_PAGEDOWN, -100),
        (wx.WXK_END, 100),
        (wx.WXK_PAGEUP, 100),
    ]:
        event = _Key(code)
        keys.on_key(event)
        assert spin.GetValue() == expected
        assert not event.skipped  # the box's own Home/End must not run as well


def test_page_up_starts_from_the_typed_number(pan_box):
    spin, keys, _said, _clock = pan_box
    spin.SetValue("35")  # typed, not yet committed
    keys.on_key(_Key(wx.WXK_PAGEUP))
    assert spin.GetValue() == 45


def test_a_burst_of_keys_says_one_sentence_in_pan_label_words(pan_box):
    spin, keys, said, clock = pan_box
    for _ in range(4):
        keys.on_key(_Key(wx.WXK_PAGEDOWN))
    assert said == []  # nothing while the keys are still moving
    clock.settle()
    assert said == ["40% left"]
    keys.on_key(_Key(wx.WXK_END))
    keys.on_key(_Key(wx.WXK_HOME))
    keys.on_key(_Key(wx.WXK_PAGEUP))
    clock.settle()
    assert said == ["40% left", "90% left"]


def test_arrows_step_natively_and_are_said_where_they_land(pan_box):
    spin, keys, said, clock = pan_box
    event = _Key(wx.WXK_UP)
    keys.on_key(event)
    assert event.skipped  # the spin box steps by one itself
    spin.SetValue(1)  # what the native step does once the hook lets the key through
    keys.on_key(_Key(wx.WXK_DOWN))
    spin.SetValue(0)
    clock.settle()
    assert said == ["Center"]


def test_typing_focus_and_chords_say_nothing(pan_box):
    spin, keys, said, clock = pan_box
    for code in (ord("-"), ord("3"), ord("0"), wx.WXK_BACK, wx.WXK_LEFT, wx.WXK_TAB):
        event = _Key(code)
        keys.on_key(event)
        assert event.skipped
    chord = _Key(wx.WXK_PAGEUP, modifiers=True)
    keys.on_key(chord)  # Ctrl+Page Up and the like belong to the window
    assert chord.skipped
    assert spin.GetValue() == 0
    spin.SetFocus()
    assert clock.waits == []
    assert said == []


def test_no_announcer_means_no_wait(wx_session_app):
    frame = wx.Frame(None)
    try:
        spin = wx.SpinCtrl(frame, min=-100, max=100, initial=0)
        clock = _Clock()
        keys = PanPositionKeys(spin, None, schedule=clock)
        keys.on_key(_Key(wx.WXK_END))
        assert spin.GetValue() == 100
        assert clock.waits == []
    finally:
        frame.Destroy()


def test_closed_before_the_keys_rest_says_nothing():
    said: list[str] = []
    clock = _Clock()
    spin = Mock()
    spin.GetValue.side_effect = RuntimeError("wrapped C/C++ object has been deleted")
    keys = PanPositionKeys(spin, said.append, schedule=clock)
    keys.moved()
    clock.settle()
    assert said == []


def test_capture_dialog_buttons_and_keys_say_the_position(wx_session_app, monkeypatch):
    clock = _Clock()
    monkeypatch.setattr(PanPositionKeys, "_call_later", staticmethod(clock))
    said: list[str] = []
    mic = SoundSource("microphone", "Mic", "mic", enabled=True)
    dialog = capture_pan._PanDialog(None, [mic], capture_pan.PanSettings(), announce=said.append)
    try:
        buttons = {
            b.GetLabel().replace("&", ""): b
            for b in dialog.GetChildren()
            if isinstance(b, wx.Button)
        }
        click = wx.CommandEvent(wx.wxEVT_BUTTON, buttons["Right"].GetId())
        click.SetEventObject(buttons["Right"])
        buttons["Right"].GetEventHandler().ProcessEvent(click)
        assert dialog.position.GetValue() == 100
        clock.settle()
        assert said == ["100% right"]
        dialog._keys.on_key(_Key(wx.WXK_PAGEDOWN))
        dialog._keys.on_key(_Key(wx.WXK_PAGEDOWN))
        clock.settle()
        assert said == ["100% right", "80% right"]
        assert dialog.result().sources == {"mic": 80}
        assert "Page Up" in dialog.position.GetHelpText()
    finally:
        dialog.Destroy()


def test_the_default_wait_is_a_guarded_call_later(monkeypatch):
    calls = []
    monkeypatch.setattr(
        pan_keys, "call_later_safely", lambda ms, func, name: calls.append((ms, name)) or Mock()
    )
    keys = PanPositionKeys(Mock(), lambda _t: None)
    keys.moved()
    assert calls == [(PAN_SETTLE_MS, "Stereo position")]
