"""Export to Speech Audio: live-only engines refuse, failures clean up (#3835 rows 6, 18).

ElevenLabs and the macOS voice are valid Read Aloud engines, but the export
worker had no branch for them: it synthesized nothing and reported "Speech
generation complete". And a synthesis that failed while making an MP3 or M4A
left its ``quill-speech-*`` temp folder and partial WAV behind, because the
clean-up only ran around the encode step.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

import quill.ui.main_frame_read_aloud as read_aloud_module
from quill.ui.main_frame_read_aloud import _FILE_ENGINES, ReadAloudMixin


class _Dialog:
    def __init__(self, path: Path) -> None:
        self._path = path

    def __enter__(self) -> _Dialog:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False

    def GetPath(self) -> str:  # noqa: N802 - wx naming
        return str(self._path)

    def GetFilterIndex(self) -> int:  # noqa: N802 - wx naming
        return 0


def _host(engine: str, output: Path) -> SimpleNamespace:
    dialogs: list[object] = []

    def file_dialog(*_a: object, **_k: object) -> _Dialog:
        dialogs.append(_a)
        return _Dialog(output)

    wx = SimpleNamespace(
        FileDialog=file_dialog,
        FD_SAVE=1,
        FD_OVERWRITE_PROMPT=2,
        ID_OK=5100,
        ICON_INFORMATION=4,
        ICON_ERROR=8,
        OK=16,
    )
    host = SimpleNamespace(
        _wx=wx,
        frame=object(),
        editor=SimpleNamespace(GetStringSelection=lambda: "", GetValue=lambda: "Hello there."),
        settings=SimpleNamespace(
            read_aloud_engine=engine,
            read_aloud_voice="",
            read_aloud_rate=0,
            read_aloud_volume=100,
            read_aloud_dectalk_voice="",
            read_aloud_dectalk_rate=0,
            read_aloud_kokoro_voice="",
            read_aloud_kokoro_speed=1.0,
            read_aloud_phonon_voice="",
            read_aloud_phonon_speed=1.0,
            read_aloud_espeak_voice="",
            read_aloud_espeak_rate=0,
        ),
        dialogs=dialogs,
        boxes=[],
        statuses=[],
        tasks=[],
    )
    host._show_message_box = lambda message, *_a: host.boxes.append(message)
    host._set_status = host.statuses.append
    host._show_modal_dialog = lambda _d, _t: wx.ID_OK
    host._run_background_task = lambda label, work, *_a, **_k: host.tasks.append(work)
    return host


@pytest.mark.parametrize("engine", ["elevenlabs", "macos"])
def test_a_live_only_engine_refuses_before_asking_for_a_file(engine: str, tmp_path: Path) -> None:
    host = _host(engine, tmp_path / "out.wav")
    ReadAloudMixin.generate_speech_audio(host)  # type: ignore[arg-type]

    assert host.dialogs == [], "no file name should be asked for"
    assert host.tasks == []
    assert host.boxes and "cannot save speech to a file" in host.boxes[0]


def test_every_engine_settings_accepts_is_either_exportable_or_known_live_only() -> None:
    from quill.core import settings as settings_module

    source = Path(settings_module.__file__).read_text(encoding="utf-8")
    live_only = {"elevenlabs", "macos"}
    for engine in ("sapi5", "dectalk", "piper", "kokoro", "phonon", "espeak", *live_only):
        assert f'"{engine}"' in source
    assert not (live_only & _FILE_ENGINES)


def test_a_failed_synthesis_removes_its_temp_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import tempfile

    import quill.core.speech.ffmpeg as ffmpeg

    scratch = tmp_path / "quill-speech-x"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "mkdtemp", lambda **_k: str(scratch))
    monkeypatch.setattr(ffmpeg, "ffmpeg_available", lambda: True)
    monkeypatch.setattr(read_aloud_module, "save_settings", lambda _s: None)
    monkeypatch.setattr("quill.ui.editor_audio_preview.offer_export_preview", lambda *_a: True)

    def broken(_text: str, target: Path, **_k: object) -> None:
        Path(target).write_bytes(b"RIFF partial")
        raise RuntimeError("the voice stopped")

    monkeypatch.setattr(read_aloud_module, "synthesize_to_file_with_sapi5", broken)
    host = _host("sapi5", tmp_path / "out.mp3")
    ReadAloudMixin.generate_speech_audio(host)  # type: ignore[arg-type]
    assert len(host.tasks) == 1

    with pytest.raises(RuntimeError, match="the voice stopped"):
        host.tasks[0](lambda *_a: None)
    assert not scratch.exists()


def test_full_preview_uses_exact_render_and_cancel_does_not_export(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading

    import quill.core.speech.ffmpeg as ffmpeg
    from quill.ui import editor_audio_preview as preview

    monkeypatch.setattr(ffmpeg, "ffmpeg_available", lambda: False)
    monkeypatch.setattr(read_aloud_module, "save_settings", lambda _s: None)
    host = _host("sapi5", tmp_path / "out.wav")
    host.editor.GetValue = lambda: "Long document. " * 100
    host._wx.ID_YES, host._wx.ID_NO, host._wx.ID_CANCEL = 1, 2, 3
    host._stop_active_voice_preview = lambda: None
    choices = iter([host._wx.ID_NO, host._wx.ID_CANCEL])
    monkeypatch.setattr(preview, "choose_export_action", lambda _h: next(choices))
    monkeypatch.setattr(
        preview, "run_audio_job", lambda _p, _t, work: work(threading.Event(), lambda *_a: None)
    )
    captured = []

    def render(text: str, output: Path, **settings: object) -> None:
        captured.append((text, output, settings))
        output.write_bytes(b"preview")

    monkeypatch.setattr(read_aloud_module, "synthesize_to_file_with_sapi5", render)
    monkeypatch.setattr("quill.ui.voice_preview_playback.play_file_preview", lambda *_a: None)
    ReadAloudMixin.generate_speech_audio(host)
    assert len(captured) == 1
    text, output, options = captured[0]
    assert len(text) <= 400 and text.startswith("Long document.")
    assert options["volume"] == 1.0
    assert not output.exists()
    assert not (tmp_path / "out.wav").exists()
    assert not host.tasks
