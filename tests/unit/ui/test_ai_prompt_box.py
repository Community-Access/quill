"""Safe prompt submission (#2549): the prompt box every AI window shares.

Keys are sent the way wx delivers them -- a ``wxEVT_CHAR_HOOK`` processed by the
box -- so what is tested is what a key press does, not a helper's return value.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.ai import prompt_send  # noqa: E402
from quill.ui import ai_prompt_box  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider()
    yield app


@pytest.fixture(autouse=True)
def fresh_store(monkeypatch):
    monkeypatch.setattr(ai_prompt_box, "_STORE", ai_prompt_box._Store())
    yield ai_prompt_box._STORE


class _World:
    def __init__(self) -> None:
        self.frame = wx.Frame(None)
        self.panel = wx.Panel(self.frame)
        self.sizer = wx.BoxSizer(wx.VERTICAL)
        self.panel.SetSizer(self.sizer)
        self.sent: list[str] = []
        self.steered: list[str] = []
        self.said: list[str] = []

    def box(self, *, steer: bool = False) -> Any:
        box = ai_prompt_box.make_prompt_box(
            self.panel,
            name="Your message",
            purpose="Type a message",
            send=lambda: self.sent.append(box.GetValue()),
            announce=self.said.append,
            steer=(lambda: self.steered.append(box.GetValue())) if steer else None,
        )
        self.sizer.Add(box)
        return box


@pytest.fixture
def world(wx_app):
    made = _World()
    yield made
    made.frame.Destroy()


def _press(box: Any, *, ctrl: bool = False, shift: bool = False, key: int = 0) -> bool:
    """Press Enter (or *key*) in *box*; ``True`` when the key went on to the control."""
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(key or wx.WXK_RETURN)
    event.SetControlDown(ctrl)
    event.SetShiftDown(shift)
    event.SetEventObject(box)
    box.GetEventHandler().ProcessEvent(event)
    return event.GetSkipped()


def _type(box: Any, text: str) -> None:
    box.SetValue(text)
    box.SetInsertionPointEnd()


def test_the_box_is_multi_line_and_named(world) -> None:
    box = world.box()
    assert box.IsMultiLine()
    assert "Enter sends it and Shift Enter makes a new line" in box.GetHelpText()


def test_enter_sends_and_shift_enter_makes_a_new_line(world) -> None:
    box = world.box()
    _type(box, "First line")
    _press(box, shift=True)
    assert world.sent == [] and box.GetValue() == "First line\n"
    box.AppendText("second line")
    _press(box)
    assert world.sent == ["First line\nsecond line"]


def test_an_empty_box_sends_nothing_and_says_nothing(world) -> None:
    box = world.box()
    for text in ("", "   ", "\n"):
        _type(box, text)
        assert _press(box) is False  # consumed: no new line, no send
        assert _press(box, ctrl=True) is False
    assert world.sent == [] and world.said == []
    assert box.GetValue() == "\n"  # nothing was added


def test_inside_an_open_code_block_enter_makes_a_new_line_and_says_why_once(world) -> None:
    box = world.box()
    _type(box, "Fix this:\n```python")
    _press(box)
    box.AppendText("x = 1")
    _press(box)
    assert world.sent == []
    assert world.said == [prompt_send.FENCE_FIRST_TIME]  # once, not on every line
    box.AppendText("```")
    _press(box)  # the block is closed: Enter sends again
    assert world.sent == ["Fix this:\n```python\nx = 1\n```"]


def test_the_fence_reason_is_said_once_per_run_not_per_window(world) -> None:
    first, second = world.box(), world.box()
    for box in (first, second):
        _type(box, "```")
        _press(box)
    assert world.said == [prompt_send.FENCE_FIRST_TIME]


def test_control_enter_sends_from_inside_a_code_block(world) -> None:
    box = world.box()
    _type(box, "```\nx = 1")
    _press(box, ctrl=True)
    assert world.sent == ["```\nx = 1"]


def test_control_enter_mode_enter_is_a_new_line_and_control_enter_sends(world) -> None:
    ai_prompt_box.set_send_mode(prompt_send.CTRL_ENTER)
    box = world.box()
    _type(box, "One")
    _press(box)
    assert world.sent == [] and box.GetValue() == "One\n"
    _press(box, ctrl=True)
    assert world.sent == ["One\n"]
    assert "Control Enter sends it" in box.GetHelpText()


def test_pasting_lines_never_sends(world) -> None:
    box = world.box()
    box.WriteText("pasted one\npasted two\n")  # what a paste does: no key at all
    assert world.sent == [] and box.GetValue() == "pasted one\npasted two\n"


def test_control_shift_enter_steers_where_the_window_can(world) -> None:
    steering, plain = world.box(steer=True), world.box()
    _type(steering, "Skip the vendor folder.")
    _press(steering, ctrl=True, shift=True)
    assert world.steered == ["Skip the vendor folder."] and world.sent == []
    _type(plain, "No steering here.")
    assert _press(plain, ctrl=True, shift=True) is True  # left to the window
    assert world.sent == []


def test_other_keys_go_on_to_the_box(world) -> None:
    box = world.box()
    assert _press(box, key=ord("A")) is True
    assert _press(box, key=wx.WXK_TAB) is True


def test_the_check_box_switches_the_setting_and_every_window_follows(world) -> None:
    settings = SimpleNamespace(ai_prompt_send_key="enter")
    saved: list[bool] = []
    host = SimpleNamespace(settings=settings, save_settings=lambda: saved.append(True))
    ai_prompt_box.remember_host(SimpleNamespace(_ai_host=lambda: host))
    box = world.box()
    one = ai_prompt_box.add_send_key_toggle(world.panel, world.sizer)
    two = ai_prompt_box.add_send_key_toggle(world.panel, world.sizer)
    assert not one.GetValue() and one.GetLabel() == prompt_send.TOGGLE_LABEL
    one.SetValue(True)
    one.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.wxEVT_CHECKBOX, one.GetId()))
    assert settings.ai_prompt_send_key == prompt_send.CTRL_ENTER and saved == [True]
    assert two.GetValue() is True  # the other window's box shows it too
    assert "Control Enter sends it" in box.GetHelpText()
    assert world.said == []  # the check box's own state is what the reader says


def test_a_change_in_settings_is_what_the_next_key_reads(world) -> None:
    settings = SimpleNamespace(ai_prompt_send_key="enter")
    ai_prompt_box.remember_host(SimpleNamespace(settings=settings))
    box = world.box()
    settings.ai_prompt_send_key = "ctrl_enter"  # changed in Settings or Preferences
    _type(box, "One")
    _press(box)
    assert world.sent == []


def test_a_host_without_the_field_keeps_the_choice_for_the_session(world) -> None:
    ai_prompt_box.remember_host(SimpleNamespace(settings=SimpleNamespace()))
    ai_prompt_box.set_send_mode(prompt_send.CTRL_ENTER)
    assert ai_prompt_box.send_mode() == prompt_send.CTRL_ENTER


def test_set_purpose_keeps_the_keys_sentence(world) -> None:
    box = world.box()
    ai_prompt_box.set_purpose(box, "Type what you want done in this project")
    assert box.GetHelpText().startswith("Type what you want done in this project. Enter sends")
    ai_prompt_box.set_send_mode(prompt_send.CTRL_ENTER)
    assert box.GetHelpText().startswith("Type what you want done in this project. Control")


def test_every_shared_ai_window_uses_the_prompt_box() -> None:
    """One implementation: no AI prompt field builds its own Enter handling."""
    import inspect

    from quill.ui import agent_window, hosted_ai_aside, hosted_ai_chat

    for module in (agent_window, hosted_ai_aside, hosted_ai_chat):
        source = inspect.getsource(module)
        assert "make_prompt_box(" in source and "add_send_key_toggle(" in source
        assert "TE_PROCESS_ENTER" not in source


def test_no_ai_prompt_help_tells_you_to_press_plain_enter_to_send() -> None:
    """Help for an AI prompt box must hold in both send-key modes (#2549)."""
    import ast
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[3] / "quill"
    wrong = re.compile(
        r"Your message and press Enter|message box and press Enter"
        r"|then press Enter\. (?:For|While)|Press Enter in Your message"
    )
    found = []
    for path in root.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if wrong.search(node.value):
                    found.append(f"{path.relative_to(root)}:{node.lineno}")
    assert found == [], found
