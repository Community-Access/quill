"""Native learning modal samples with fake local playback only."""

import pytest
import wx

from quill.core.ai.agent_learning_chooser import LearningCapabilities, chooser_for
from quill.core.ai.agent_looks import LOOK_IDS
from quill.core.transcription_settings import EditorDictationSettings
from quill.ui.agent_learning_dialog import AgentLearningDialog


class Preview:
    def __init__(self):
        self.plays = []
        self.stops = 0

    def play(self, text, report):
        self.plays.append((text, report))
        report("playing")

    def stop(self):
        self.stops += 1


def test_actual_selected_sample_preview_and_stale_stop(wx_session_app, monkeypatch):
    monkeypatch.setattr(wx, "CallAfter", lambda callback, *args: callback(*args))
    parent = wx.Frame(None)
    settings = EditorDictationSettings(agent_first_run_seen=False)
    current = [True]
    notes = []
    preview = Preview()
    chooser = chooser_for(
        settings, "classic", LearningCapabilities(frozenset(LOOK_IDS), current_signals=True)
    )
    dialog = AgentLearningDialog(
        parent,
        chooser,
        first_run=False,
        announce=notes.append,
        preview=preview,
        current_context=lambda: current[0],
    )
    try:
        assert preview.plays == []
        for index, card in enumerate(chooser.cards):
            dialog.cards.SetSelection(index)
            dialog._changed(None)
            assert dialog.play.IsEnabled()
            dialog._play(None)
            expected = chooser.review(card.preset.id)
            from quill.core.ai.agent_learning_chooser import illustrative_sample

            assert preview.plays[-1][0] == illustrative_sample(expected)
            if expected.proposal is None:
                assert not dialog.apply.IsEnabled()
        before = preview.stops
        last = preview.plays[-1][1]
        current[0] = False
        dialog._check_preview_context(None)
        assert preview.stops > before
        last("unavailable")
        assert notes == []
        dialog._play(None)
        assert len(preview.plays) == 6
        assert not settings.agent_first_run_seen
        assert not settings.agent_voice_input_enabled
        assert not settings.agent_voice_output_enabled
    finally:
        dialog.finish()
        dialog.Destroy()
        parent.Destroy()


def test_no_local_voice_uses_explicit_existing_announcement(wx_session_app):
    parent = wx.Frame(None)
    settings = EditorDictationSettings(agent_first_run_seen=False)
    notes = []
    chooser = chooser_for(settings, "classic", LearningCapabilities(frozenset(LOOK_IDS)))
    dialog = AgentLearningDialog(
        parent, chooser, first_run=False, announce=notes.append, preview=None
    )
    try:
        assert notes == []
        dialog._play(None)
        assert len(notes) == 1
        assert "Sample available as text" in dialog.preview_status.GetLabel()
        assert not settings.agent_first_run_seen
    finally:
        dialog.finish()
        dialog.Destroy()
        parent.Destroy()


@pytest.mark.parametrize("modal_result", [wx.ID_OK, wx.ID_CANCEL])
def test_stale_modal_result_cannot_apply_or_skip(wx_session_app, monkeypatch, modal_result):
    from quill.ui import agent_learning_dialog as native

    parent = wx.Frame(None)
    settings = EditorDictationSettings(agent_first_run_seen=False)
    context = [True]

    def modal(_dialog, _name):
        context[0] = False
        return modal_result

    monkeypatch.setattr(native, "show_modal_dialog", modal)
    try:
        result = native.choose_learning_preset(
            parent,
            settings,
            "classic",
            LearningCapabilities(frozenset(LOOK_IDS)),
            first_run=True,
            screen_reader_active=True,
            announce=lambda _: None,
            preview=Preview(),
            current_context=lambda: context[0],
        )
        assert result is None
        assert not settings.agent_first_run_seen
        assert not settings.agent_voice_input_enabled
        assert not settings.agent_voice_output_enabled
        assert not settings.agent_last_preset
    finally:
        parent.Destroy()
