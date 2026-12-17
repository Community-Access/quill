"""An original or corrected pronunciation is a disposable, owned preview."""

import tempfile
from concurrent.futures import CancelledError
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui.pronunciation_dictionary_dialog import PronunciationEntryDialog, _make_auditioner


def _host():
    def run(_label, work, on_done):
        on_done(work(None))

    settings = SimpleNamespace(
        read_aloud_engine="sapi5",
        read_aloud_voice="",
        read_aloud_kokoro_voice="",
        read_aloud_phonon_voice="",
        read_aloud_dectalk_voice="",
        read_aloud_espeak_voice="",
        read_aloud_rate=150,
        read_aloud_kokoro_speed=1.0,
    )
    return SimpleNamespace(settings=settings, _run_background_task=run, _set_status=Mock())


@pytest.mark.parametrize("text", ["SQL", "sequel"])
@pytest.mark.parametrize("outcome", ["ok", "synth", "play", "cancel", "busy"])
def test_audition_keeps_only_its_own_wav_until_playback_finishes(
    text, outcome, tmp_path, monkeypatch
):
    frame = _host()
    other = tmp_path / "original.wav"
    other.write_bytes(b"original")
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    owned = []

    def synth(what, wav):
        assert what == text
        owned.append(wav)
        wav.write_bytes(b"preview")
        if outcome == "synth":
            raise RuntimeError("synth")

    def play(wav):
        assert wav == owned[0]
        with wav.open("rb") as stream:
            assert stream.read() == b"preview"
            if outcome == "cancel":
                raise CancelledError("cancel")
            if outcome == "play":
                raise RuntimeError("play")

    if outcome == "busy":
        unlink = Path.unlink
        attempts = []

        def release_after_one(wav, **kw):
            if owned and wav == owned[0] and not attempts:
                attempts.append(wav)
                raise PermissionError("closing the preview")
            return unlink(wav, **kw)

        monkeypatch.setattr(Path, "unlink", release_after_one)

    monkeypatch.setattr("quill.core.speech.document_speech.make_synthesizer", lambda spec: synth)
    frame._play_preview_asset = play
    dialog = PronunciationEntryDialog.__new__(PronunciationEntryDialog)
    dialog._on_audition = _make_auditioner(frame)
    if outcome in {"ok", "busy"}:
        dialog._audition(text)
        frame._set_status.assert_called_once_with("Audition finished")
    else:
        with pytest.raises((RuntimeError, CancelledError), match=outcome):
            dialog._audition(text)
        frame._set_status.assert_not_called()
    assert len(owned) == 1 and not owned[0].exists()
    assert other.read_bytes() == b"original"


def test_wx_buttons_pass_the_original_and_corrected_text(wx_session_app):
    import wx

    from quill.core.speech.pronunciation import PronunciationEntry

    parent = wx.Frame(None)
    seen = []
    dialog = PronunciationEntryDialog(
        parent, PronunciationEntry(term="SQL", replacement="sequel"), on_audition=seen.append
    )
    try:
        for label in ("Play original", "Play corrected"):
            button = next(
                w
                for w in dialog.dialog.GetChildren()
                if isinstance(w, wx.Button) and w.GetLabelText() == label
            )
            event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
            event.SetEventObject(button)
            button.GetEventHandler().ProcessEvent(event)
        assert seen == ["SQL", "sequel"]
    finally:
        dialog.dialog.Destroy()
        parent.Destroy()
