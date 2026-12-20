"""Keep late guide results away from cleared data and save prompt edits once."""

from types import SimpleNamespace as NS
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.ai.style import StyleProfile
from quill.ui import train_style_dialog as style
from quill.ui import vision_prompt_manager_dialog as prompts


@pytest.mark.parametrize("action", ["clear", "close", "complete"])
def test_guide_build_has_one_owner(monkeypatch, action):
    dialog = style.TrainStyleDialog.__new__(style.TrainStyleDialog)
    dialog._wx = MagicMock()
    dialog._wx.CallAfter.side_effect = lambda fn, *args: fn(*args)
    dialog._assistant = Mock()
    dialog._assistant.is_available.return_value = (True, None)
    dialog._assistant.ask.return_value = "New guide"
    dialog._profile = StyleProfile(samples=["Example"], guide="Original")
    dialog._announce = Mock()
    dialog.save_button = Mock()
    for name in (
        "dialog",
        "guide",
        "enabled",
        "build_button",
        "count_label",
        "add_button",
        "learn_doc_button",
    ):
        setattr(dialog, name, Mock())
    tasks = []
    monkeypatch.setattr(
        style, "threading", NS(Thread=lambda target, daemon: NS(start=lambda: tasks.append(target)))
    )
    monkeypatch.setattr(style, "apply_modal_ids", Mock())
    monkeypatch.setattr(style, "show_modal_dialog", lambda *_: dialog._wx.ID_CANCEL)
    monkeypatch.setattr(style, "save_style", Mock())
    dialog._start_build()
    if action == "clear":
        dialog._on_clear(None)
    elif action == "close":
        dialog.show()
    else:
        dialog._start_build()
        assert len(tasks) == 1
    dialog.guide.reset_mock()
    tasks[0]()
    if action == "complete":
        assert dialog._profile.guide == "New guide"
        dialog.guide.SetValue.assert_called_once_with("New guide")
    else:
        dialog.guide.SetValue.assert_not_called()
        assert dialog._profile.guide == ("" if action == "clear" else "Original")
        if action == "close":
            dialog._on_ai_availability_checked(False, "later")
            dialog._announce.assert_called_once_with("Analyzing your writing")


def _wx(monkeypatch):
    wx = MagicMock()
    monkeypatch.setattr(prompts, "wx", wx)
    monkeypatch.setattr(prompts, "dip_size", Mock())
    monkeypatch.setattr(prompts, "apply_modal_ids", Mock())
    return wx


@pytest.mark.parametrize("method", ["title", "escape"])
def test_prompt_window_close_commits_once(monkeypatch, method):
    wx = _wx(monkeypatch)
    wx.ListBox.return_value.GetCount.return_value = 0
    monkeypatch.setattr(prompts.VisionPromptManagerDialog, "_rebuild_list", Mock())
    monkeypatch.setattr(prompts.VisionPromptManagerDialog, "_update_button_states", Mock())
    saved = Mock()
    monkeypatch.setattr(prompts, "change_and_save", saved)
    settings = NS(
        vision_disabled_builtin_styles=[],
        vision_custom_prompts=[],
        vision_default_prompt_style="accessibility",
    )
    manager = prompts.VisionPromptManagerDialog(None, settings)
    manager._disabled.add("detailed")
    bindings = {c.args[0]: c.args[1] for c in manager.dialog.Bind.call_args_list}
    if method == "title":
        bindings[wx.EVT_CLOSE](Mock())
    else:
        bindings[wx.EVT_CHAR_HOOK](NS(GetKeyCode=lambda: wx.WXK_ESCAPE))
    manager._on_close(None)
    saved.assert_called_once()
    assert settings.vision_disabled_builtin_styles == ["detailed"]
    manager.dialog.EndModal.assert_called_once_with(wx.ID_CLOSE)


@pytest.mark.parametrize("empty", [0, 1])
def test_prompt_editor_keeps_focus_for_correction(monkeypatch, empty):
    wx = _wx(monkeypatch)
    fields = [Mock(), Mock()]
    wx.TextCtrl.side_effect = fields
    for index, field in enumerate(fields):
        field.GetValue.return_value = "" if index == empty else "Keep"
    monkeypatch.setattr(prompts, "ok_cancel_platform_order", lambda a, b: (a, b))
    message = Mock()
    monkeypatch.setattr(prompts, "show_message_box", message)

    def show(dialog, title):
        accept = dialog.Bind.call_args.args[1]
        event = Mock()
        accept(event)
        event.Skip.assert_not_called()
        message.assert_called_once()
        fields[empty].SetFocus.assert_called_once()
        fields[empty].GetValue.return_value = "Corrected"
        accept(event)
        event.Skip.assert_called_once()
        return wx.ID_OK

    monkeypatch.setattr(prompts, "show_modal_dialog", show)
    manager = prompts.VisionPromptManagerDialog.__new__(prompts.VisionPromptManagerDialog)
    manager.dialog = Mock()
    manager._custom = []
    result = manager._show_prompt_editor("Edit", "", "")
    assert result[empty + 1] == "Corrected"
    wx.Dialog.return_value.Destroy.assert_called_once()
