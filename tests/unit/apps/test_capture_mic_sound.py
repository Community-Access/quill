"""QUILL Capture's microphone row: channels and sound (drop.md G1, G2, B4)."""

from __future__ import annotations

import json
import os
import sys
from types import SimpleNamespace

import pytest
import wx

from quill.core.mic_processing import MicProcessing

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)


@pytest.fixture
def capture(wx_session_app, wx_call_after, quill_data_dir, monkeypatch, closed_machine_doors):
    from quill.apps.capture import CaptureFrame

    wx_call_after(lambda *_args, **_kwargs: None)
    monkeypatch.setattr(CaptureFrame, "_refresh_sources", lambda self: None)
    window = CaptureFrame(safe_mode=True)
    window.said = []
    monkeypatch.setattr(window, "_announce", lambda text, **_k: window.said.append(text))
    yield window
    window._session = None
    window.frame.Close()


class _Mic:
    """A running microphone capture: records what it was handed."""

    def __init__(self):
        self.source = SimpleNamespace(kind="microphone")
        self.handed = []

    def set_processing(self, processing):
        self.handed.append(processing)


def test_microphone_channels_choose_what_records_and_broadcast_uses_them(capture):
    assert capture.mic_channels.GetStrings() == [
        "Both inputs mixed",
        "Input 1 only",
        "Input 2 only",
    ]
    assert capture._request().microphone_channels == "mix"
    capture.mic_channels.SetSelection(2)
    assert capture._request().microphone_channels == "2"
    options = capture._capture_mic_options()
    assert options["channel_mode"] == "2"
    assert options["processing"] == capture._mic_processing == MicProcessing()


def test_the_channel_choice_is_saved_with_the_preset(capture):
    capture.mic_channels.SetSelection(1)
    capture._save_preset()
    saved = json.loads(capture._preset.read_text(encoding="utf-8"))
    assert saved["microphone_channels"] == "1"
    capture.mic_channels.SetSelection(0)
    capture._load_preset()
    assert capture._mic_channel_mode() == "1"


def test_the_one_ear_advice_names_a_choice_capture_really_has(capture):
    """B4: the check used to send people to a control Capture did not have."""
    from quill.core.demo_recording import SoundSource
    from quill.platform.windows.demo_audio import _one_ear_sentence

    mic = SimpleNamespace(input_balance=lambda: "1")
    sentence = _one_ear_sentence(SoundSource("microphone", "Microphone", "microphone"), mic, None)
    assert "Input 1 only under Microphone channels" in sentence
    assert "Input 1 only" in capture.mic_channels.GetStrings()


def test_microphone_sound_ok_saves_and_the_next_recording_carries_it(capture, monkeypatch):
    louder = MicProcessing(gain_db=6.0, compressor=True)

    def answer(dialog, _title):
        dialog.set_value(louder)
        return wx.ID_OK

    monkeypatch.setattr(capture, "_show_modal_dialog", answer)
    capture._configure_mic_sound()
    assert capture._mic_processing == louder
    saved = json.loads(capture._mic_sound_path.read_text(encoding="utf-8"))
    assert MicProcessing.from_dict(saved) == louder
    assert capture._request().microphone_processing == louder


def test_microphone_sound_is_heard_live_and_cancel_puts_it_back(capture, monkeypatch):
    running = _Mic()
    capture._session = SimpleNamespace(_recorder=SimpleNamespace(sources=[running]))
    quieter = MicProcessing(gain_db=-6.0)

    def answer(dialog, _title):
        dialog.set_value(quieter)  # heard at once, while recording
        assert running.handed == [quieter]
        return wx.ID_CANCEL

    monkeypatch.setattr(capture, "_show_modal_dialog", answer)
    capture._configure_mic_sound()
    assert running.handed == [quieter, MicProcessing()]  # Cancel handed back the original
    assert capture._mic_processing == MicProcessing()
    assert not capture._mic_sound_path.exists()


def test_microphone_sound_reaches_a_live_broadcast_too(capture):
    on_air = _Mic()
    capture._live = SimpleNamespace(_captures=[on_air, SimpleNamespace(source=None)])
    try:
        capture._apply_mic_sound_live(MicProcessing(limiter=False))
    finally:
        capture._live = None
    assert on_air.handed == [MicProcessing(limiter=False)]


def test_sound_can_be_changed_while_recording_but_channels_cannot(capture):
    capture._enable_controls()
    assert capture.mic_channels.IsEnabled() and capture.mic_sound_btn.IsEnabled()
    capture._session = SimpleNamespace(paused=False, picture_hidden=False)
    capture._enable_controls()
    assert not capture.mic_channels.IsEnabled()
    assert capture.mic_sound_btn.IsEnabled()
    capture._session = None
    capture.mode.SetSelection(1)  # video only: no microphone at all
    capture._enable_controls()
    assert not capture.mic_channels.IsEnabled() and not capture.mic_sound_btn.IsEnabled()


def test_every_number_stays_reachable_says_its_part_and_reset_is_said(capture):
    from quill.ui.mic_sound_dialog import MicSoundDialog

    changes, said = [], []
    dialog = MicSoundDialog(
        capture.frame, MicProcessing(), on_change=changes.append, announce=said.append
    )
    try:
        gate_threshold = dialog._controls["gate_threshold_db"]
        # Enabled even while the gate is off, so Tab finds it; its help says why.
        assert gate_threshold.IsEnabled()
        assert gate_threshold.GetHelpText().endswith("Used while the gate is on.")
        assert (
            dialog
            ._controls["gate"]
            .GetHelpText()
            .endswith("Its 3 settings follow, used while it is on.")
        )
        assert dialog._controls["ratio"].GetName() == "Compressor ratio, amount to 1"
        dialog._controls["gate"].SetValue(True)
        dialog._changed("gate")
        assert changes[-1].gate
        dialog._controls["gain_db"].SetValue(9.0)
        dialog._changed("gain_db")
        assert changes[-1].gain_db == 9.0
        dialog._reset()
        assert dialog.value == MicProcessing() and changes[-1] == MicProcessing()
        assert said == ["Every setting is back to its default."]
        for key, control in dialog._controls.items():
            assert control.GetHelpText(), key
    finally:
        dialog.Destroy()
