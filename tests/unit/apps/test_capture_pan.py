"""Exercise stereo position edits without opening an audio device."""

from unittest.mock import Mock

import wx

from quill.apps import capture_pan
from quill.core.demo_pan import PanSettings
from quill.core.demo_recording import SoundSource
from quill.core.demo_tracks import assign_tracks


def test_typed_edits_stay_with_their_source_and_track_when_switching():
    dialog = capture_pan._PanDialog.__new__(capture_pan._PanDialog)
    dialog._sources = [
        SoundSource("application", "App", "app", enabled=True, track=3),
        SoundSource("microphone", "Mic", "mic", enabled=True, track=3),
    ]
    dialog._tracks = assign_tracks(dialog._sources)
    dialog._by_track = False
    dialog._source_positions = {"mic": 42}
    dialog._track_positions = {3: -11}
    dialog.mode = Mock()
    dialog.target = Mock()
    dialog.position = Mock(GetMin=lambda: -100, GetMax=lambda: 100, GetValue=lambda: 0)
    dialog._keys = Mock()
    dialog._fill()
    dialog.position.GetTextValue.return_value = "-67"
    dialog.target.GetSelection.return_value = 1
    dialog._change_target(None)
    dialog.position.SetValue.assert_called_with(42)
    dialog.position.GetTextValue.return_value = "84"
    dialog.mode.GetSelection.return_value = 1
    dialog._change_mode(None)
    dialog.target.Set.assert_called_with(["Track 3, App and Mic"])
    dialog.position.SetValue.assert_called_with(-11)
    for value in (-100, 100, 0):
        dialog._set_position(value)
        dialog.position.SetValue.assert_called_with(value)
    assert dialog._keys.moved.call_count == 3  # each button says where it put you
    dialog.position.GetTextValue.return_value = "0"
    assert dialog.result() == PanSettings(True, {"app": -67, "mic": 84}, {3: 0})


def test_no_sources_and_cancel_leave_settings_alone(monkeypatch):
    message = Mock()
    factory = Mock()
    monkeypatch.setattr(capture_pan, "show_message_box", message)
    monkeypatch.setattr(capture_pan, "show_modal_dialog", Mock(return_value=wx.ID_CANCEL))
    monkeypatch.setattr(capture_pan, "_PanDialog", factory)
    settings = PanSettings(sources={"mic": 10})
    disabled = SoundSource("system", "System", "system")
    mic = SoundSource("microphone", "Mic", "mic", enabled=True)
    assert capture_pan.edit_pan(None, [disabled], settings) is None
    message.assert_called_once()
    factory.assert_not_called()
    assert capture_pan.edit_pan(None, [disabled, mic], settings) is None
    factory.assert_called_once_with(None, [mic], settings, announce=None)
    factory.return_value.result.assert_not_called()
    factory.return_value.Destroy.assert_called_once()
