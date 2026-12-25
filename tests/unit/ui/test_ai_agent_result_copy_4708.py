"""AI result dialog: Copy says what happened, once (#4708 row 31)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui import say_commands
from quill.ui.ai_agent_result_dialog import AIAgentResultDialog


def _dialog(text: str = "The rewritten paragraph."):
    dialog = object.__new__(AIAgentResultDialog)
    dialog._result = SimpleNamespace(final_output=text)
    dialog.said = []
    dialog._announce = dialog.said.append
    return dialog


def test_a_copy_that_worked_says_so_once(monkeypatch) -> None:
    copied: list[str] = []
    monkeypatch.setattr(say_commands, "set_clipboard_text", lambda t: copied.append(t) or True)
    dialog = _dialog()

    dialog._on_copy(None)

    assert copied == ["The rewritten paragraph."]
    assert dialog.said == ["Copied the result to the clipboard."]


def test_a_copy_that_failed_is_not_reported_as_copied(monkeypatch) -> None:
    monkeypatch.setattr(say_commands, "set_clipboard_text", lambda _t: False)
    dialog = _dialog()

    dialog._on_copy(None)

    assert len(dialog.said) == 1
    assert dialog.said[0].startswith("Could not copy.")
    assert "Copied" not in dialog.said[0]


def test_nothing_to_copy_says_nothing_and_touches_nothing(monkeypatch) -> None:
    def refuse(_text: str) -> bool:
        raise AssertionError("the clipboard must not be touched")

    monkeypatch.setattr(say_commands, "set_clipboard_text", refuse)
    dialog = _dialog("")

    dialog._on_copy(None)

    assert dialog.said == []


@pytest.mark.usefixtures("wx_session_app")
def test_the_real_dialog_copies_through_the_button(monkeypatch) -> None:
    import wx

    copied: list[str] = []
    monkeypatch.setattr(say_commands, "set_clipboard_text", lambda t: copied.append(t) or True)
    said: list[str] = []
    result = SimpleNamespace(final_output="Result text.", steps=[])
    frame = wx.Frame(None)
    try:
        dialog = AIAgentResultDialog(
            frame,
            result,
            "Rewrite Result",
            show_modal_dialog=lambda *_a, **_k: wx.ID_CLOSE,
            announce=said.append,
        )
        try:
            dialog._copy_btn.ProcessEvent(
                wx.CommandEvent(wx.EVT_BUTTON.typeId, dialog._copy_btn.GetId())
            )
        finally:
            dialog.dialog.Destroy()
    finally:
        frame.Destroy()

    assert copied == ["Result text."]
    assert said == ["Copied the result to the clipboard."]
