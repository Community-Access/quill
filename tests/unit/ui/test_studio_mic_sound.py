"""Microphone sound in QUILL Studio, as in Capture (drop.md G1, family rule 10).

The window comes from Record a demonstration; the sound is saved with the
microphone, used by the next recording and by Broadcast live, and heard at
once by a microphone already running.
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)

wx = pytest.importorskip("wx")

from quill.core.mic_processing import MicProcessing  # noqa: E402
from tests.unit.ui.test_studio_demo_ui import _dialog, _row, parent  # noqa: E402, F401

LOUDER = MicProcessing().with_value("gain_db", 6.0)


def _labels(dialog):
    return [c.GetLabel() for c in dialog.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)]


def test_the_recording_window_offers_microphone_sound_and_the_plan_carries_it(
    parent,  # noqa: F811
    tmp_path,
):
    opened = []

    def mic_sound(window, current):
        opened.append(current)
        return LOUDER

    dialog, _calls = _dialog(parent, tmp_path, mic_sound=mic_sound)
    try:
        assert "Microphone sound…" in _labels(dialog)
        dialog._edit_mic_sound()
        assert opened == [MicProcessing()]  # nothing saved yet: the defaults
        mic = _row(dialog, "microphone")
        dialog.source_list.Select(mic)
        dialog._toggle_source()
        assert dialog.build_plan().source("microphone").processing == LOUDER
    finally:
        dialog.Destroy()


def test_a_saved_sound_is_read_back_and_kept_by_the_next_recording(parent, tmp_path):  # noqa: F811
    from quill.core.demo_recording_session import preferences_from_plan
    from quill.ui.studio_demo_dialog import RecordDemoDialog
    from tests.unit.ui.test_studio_demo_ui import ACTIVE, DESKTOP, DISPLAY, EDGE, _callbacks

    saved = {"sources": [{"source_id": "microphone", "processing": LOUDER.to_dict()}]}
    callbacks, _ = _callbacks(mic_sound=lambda w, c: None)
    dialog = RecordDemoDialog(
        parent, [DESKTOP, DISPLAY, EDGE, ACTIVE], callbacks, saved, str(tmp_path)
    )
    try:
        assert dialog._mic_processing == LOUDER
        plan = dialog.build_plan()
        row = next(
            r for r in preferences_from_plan(plan)["sources"] if r["source_id"] == "microphone"
        )
        assert MicProcessing.from_dict(row["processing"]) == LOUDER
    finally:
        dialog.Destroy()


def test_studio_saves_the_sound_and_broadcast_uses_it(monkeypatch, tmp_path):
    from quill.apps import studio_mic_sound
    from quill.apps.studio_mic_sound import StudioMicSoundMixin
    from quill.ui import mic_sound_dialog

    monkeypatch.setattr(studio_mic_sound, "app_data_dir", lambda: tmp_path)

    class _Dialog:
        def __init__(self, _parent, current, *, on_change, announce):
            self.value, self.on_change = LOUDER, on_change

        def revert(self):
            pass

        def Destroy(self):
            pass

    monkeypatch.setattr(mic_sound_dialog, "MicSoundDialog", _Dialog)
    running = SimpleNamespace(
        source=SimpleNamespace(kind="microphone"), set_processing=lambda p: heard.append(p)
    )
    heard, said = [], []
    host = StudioMicSoundMixin()
    host._announce = said.append
    host._show_modal_dialog = lambda dialog, title: (dialog.on_change(LOUDER), wx.ID_OK)[1]
    host._live = SimpleNamespace(_captures=[running])
    assert host._edit_studio_mic_sound(None, MicProcessing()) == LOUDER
    assert heard == [LOUDER]  # a broadcast already running hears it at once
    assert said == ["Microphone sound saved."]
    assert host._studio_mic_sound() == LOUDER
    assert host._broadcast_mic_options()["processing"] == LOUDER


def test_studio_broadcast_takes_the_sound_over_the_shared_default():
    from quill.apps.studio_streaming import StudioStreamingMixin
    from quill.ui.broadcast_sources import BroadcastSourcesMixin

    assert (
        StudioStreamingMixin._broadcast_mic_options
        is not BroadcastSourcesMixin._broadcast_mic_options
    )
