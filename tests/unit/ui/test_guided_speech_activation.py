"""Open the real setup path without installing speech engines or models."""

from unittest.mock import MagicMock, Mock

import pytest

from quill.core.speech import guided_setup
from quill.ui import guided_speech_dialog as picker
from quill.ui.main_frame import MainFrame


def _choices(monkeypatch):
    engine = guided_setup.OfflineSpeechEngineOption(
        "local", "Local", "Fast", "On device", False, True
    )
    models = [guided_setup.ModelChoice(id_, id_, "1 MB", "", False) for id_ in ("one", "two")]
    monkeypatch.setattr(guided_setup, "offline_speech_engine_options", lambda: [engine])
    monkeypatch.setattr(guided_setup, "recommended_engine_id", lambda: "local")
    monkeypatch.setattr(guided_setup, "models_for_engine", lambda _: models)
    monkeypatch.setattr(guided_setup, "default_model_id", lambda _: "one")


@pytest.mark.parametrize("key", ["enter", "numpad", "escape", "none", "missing", "down"])
def test_model_key_only_confirms_valid_selection(monkeypatch, key):
    _choices(monkeypatch)
    frame = MainFrame.__new__(MainFrame)
    wx = frame._wx = MagicMock(ID_OK=1, ID_CANCEL=0, WXK_RETURN=13, WXK_NUMPAD_ENTER=370)
    frame.frame = Mock()
    frame._install_offline_speech = Mock()
    engines = Mock()
    engines.GetSelection.return_value = 0
    monkeypatch.setattr(picker, "GroupedRadioBox", Mock(return_value=engines))
    for name in ("apply_modal_ids", "dip_size", "set_accessible_name"):
        monkeypatch.setattr(picker, name, Mock())
    models = wx.ListBox.return_value
    if key == "missing":
        monkeypatch.setattr(guided_setup, "models_for_engine", lambda _: [])

    def show(dialog, _label):
        models.GetSelection.return_value = -1 if key in ("none", "missing") else 1
        event = Mock()
        event.GetKeyCode.return_value = {"escape": 27, "down": 317, "numpad": 370}.get(key, 13)
        handlers = {c.args[0]: c.args[1] for c in models.Bind.call_args_list}
        handlers[wx.EVT_CHAR_HOOK](event)
        if key in ("escape", "down"):
            event.Skip.assert_called_once()
        if key in ("none", "missing"):
            assert "model" in wx.TextCtrl.return_value.SetValue.call_args.args[0].lower()
            wx.TextCtrl.return_value.SetFocus.assert_called_once()
        return dialog.EndModal.call_args.args[0] if dialog.EndModal.called else wx.ID_CANCEL

    frame._show_modal_dialog = show
    frame.open_guided_offline_speech()
    if key in ("enter", "numpad"):
        frame._install_offline_speech.assert_called_once_with("local", "two")
    else:
        frame._install_offline_speech.assert_not_called()
    wx.Dialog.return_value.Destroy.assert_called_once()


def test_native_picker_accepts_model_enter_and_leaves_escape_to_dialog(monkeypatch, wx_session_app):
    import wx

    _choices(monkeypatch)
    frame = MainFrame.__new__(MainFrame)
    frame._wx = wx
    frame.frame = wx.Frame(None)
    frame._install_offline_speech = Mock()

    def show(dialog, _label):
        box = dialog.FindWindowByName("guided_speech_model", dialog)
        assert box is not None and box.GetSelection() == 0
        assert dialog.GetEscapeId() == wx.ID_CANCEL
        assert dialog.GetDefaultItem().GetId() == wx.ID_OK
        box.SetSelection(1)
        seen = []
        event = wx.KeyEvent(wx.EVT_CHAR_HOOK.typeId)
        event.SetEventObject(box)
        event.SetKeyCode(wx.WXK_RETURN)
        with monkeypatch.context() as patch:
            patch.setattr(dialog, "EndModal", seen.append)
            box.GetEventHandler().ProcessEvent(event)
        assert seen == [wx.ID_OK]
        return seen[0]

    frame._show_modal_dialog = show
    try:
        frame.open_guided_offline_speech()
        frame._install_offline_speech.assert_called_once_with("local", "two")
    finally:
        frame.frame.Destroy()
