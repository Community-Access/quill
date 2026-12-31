"""AI Read Aloud and Export as Audio always end with one accurate status line.

Tracker 4706 row 2: a refused connection escaped the Gemini client as a bare
``URLError``; the workers behind Tools > AI Voice > Read Document and Export
Document as Audio caught only ``TTSError``, so the thread died and "AI reading
..." / "Exporting ..." stayed on the status bar. And Stop, which raises
``TTSCancelledError`` (a ``TTSError``), overwrote "AI reading stopped." with
"AI reading failed: Playback stopped by user." Driven through the real
``MainFrame`` handlers with a fake transport; no network, no audio.
"""

from __future__ import annotations

import threading
import types
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.error import URLError

import pytest

from quill.core.ai import gemini_tts
from quill.core.ai.tts import TTSCancelledError
from quill.ui.main_frame import MainFrame


class _Frame:
    """The slice of MainFrame the AI Voice handlers touch."""

    _ai_tts_notice = ""

    def __init__(self, text: str = "Hello there.") -> None:
        self.statuses: list[str] = []
        self.editor = types.SimpleNamespace(GetValue=lambda: text)
        self.frame = None

    def _resolve_ai_tts_config(self) -> tuple[str, str, str, float, str, str]:
        return "gemini", gemini_tts.DEFAULT_MODEL, "Kore", 1.0, "key", ""

    def _set_status(self, message: str) -> None:
        self.statuses.append(message)

    ai_tts_stop = MainFrame.ai_tts_stop
    _ai_tts_speak = MainFrame._ai_tts_speak
    ai_tts_read_document = MainFrame.ai_tts_read_document
    ai_tts_export_mp3 = MainFrame.ai_tts_export_mp3


@pytest.fixture
def run_workers_inline(monkeypatch: pytest.MonkeyPatch, wx_call_after: Any) -> None:
    """Run the handler's worker thread to completion before returning."""
    wx_call_after()  # CallAfter runs inline
    real_thread = threading.Thread

    class _Joined(real_thread):  # type: ignore[misc, valid-type]
        def start(self) -> None:
            super().start()
            self.join(timeout=10)

    monkeypatch.setattr(threading, "Thread", _Joined)


def _transport_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*_a: object, **_k: object) -> Any:
        raise URLError("connection refused")

    monkeypatch.setattr(gemini_tts, "urlopen", refuse)


def test_read_aloud_network_failure_ends_with_a_failure_line(
    monkeypatch: pytest.MonkeyPatch, run_workers_inline: None
) -> None:
    _transport_fails(monkeypatch)
    frame = _Frame()
    frame.ai_tts_read_document()
    assert frame.statuses[0].startswith("AI reading document")
    assert len(frame.statuses) == 2
    assert frame.statuses[1].startswith("AI reading failed: ")
    assert "could not reach the service (connection refused)" in frame.statuses[1]


def test_read_aloud_unexpected_error_is_still_terminal(
    monkeypatch: pytest.MonkeyPatch, run_workers_inline: None
) -> None:
    from quill.core.ai import cloud_tts

    def boom(*_a: object, **_k: object) -> None:
        raise RuntimeError("device lost")

    monkeypatch.setattr(cloud_tts, "speak_text", boom)
    frame = _Frame()
    frame.ai_tts_read_document()
    assert frame.statuses[1:] == ["AI reading failed: device lost"]


def test_read_aloud_success_reports_once(
    monkeypatch: pytest.MonkeyPatch, run_workers_inline: None
) -> None:
    from quill.core.ai import cloud_tts

    monkeypatch.setattr(cloud_tts, "speak_text", lambda *_a, **_k: None)
    frame = _Frame()
    frame.ai_tts_read_document()
    assert frame.statuses[1:] == ["AI reading complete."]


def test_stop_is_not_reported_as_a_failure(
    monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.core.ai import cloud_tts

    wx_call_after()
    playing = threading.Event()
    workers: list[threading.Thread] = []
    real_thread = threading.Thread

    def keep(*a: Any, **k: Any) -> threading.Thread:
        worker = real_thread(*a, **k)
        workers.append(worker)
        return worker

    def speak(*_a: object, stop_event: threading.Event, **_k: object) -> None:
        playing.set()
        stop_event.wait(10)
        raise TTSCancelledError("Playback stopped by user.")

    monkeypatch.setattr(cloud_tts, "speak_text", speak)
    monkeypatch.setattr(threading, "Thread", keep)
    frame = _Frame()
    frame.ai_tts_read_document()
    assert playing.wait(10)
    frame.ai_tts_stop()
    workers[0].join(10)
    assert frame.statuses[1:] == ["AI reading stopped."]


class _SaveDialog:
    def __init__(self, path: Path) -> None:
        self.path = path

    def __call__(self, *_a: object, **_k: object) -> _SaveDialog:
        return self

    def __enter__(self) -> _SaveDialog:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def ShowModal(self) -> int:  # noqa: N802 - wx's name
        import wx

        return int(wx.ID_OK)

    def GetPath(self) -> str:  # noqa: N802 - wx's name
        return str(self.path)


@pytest.mark.parametrize(
    ("break_it", "expected"),
    [
        (_transport_fails, "could not reach the service"),
        (
            lambda mp: mp.setattr(
                gemini_tts,
                "atomic_output",
                lambda _p: (_ for _ in ()).throw(PermissionError("disk is read-only")),
            ),
            "disk is read-only",
        ),
    ],
)
def test_export_failure_ends_with_one_failure_line(
    monkeypatch: pytest.MonkeyPatch,
    run_workers_inline: None,
    tmp_path: Path,
    break_it: Callable[[pytest.MonkeyPatch], None],
    expected: str,
) -> None:
    import wx

    if break_it is not _transport_fails:
        monkeypatch.setattr(gemini_tts, "request_speech_pcm", lambda *_a: b"\x01\x00" * 50)
    break_it(monkeypatch)
    from quill.ui import editor_cloud_audio_export as exporter

    monkeypatch.setattr(exporter, "choose_export_action", lambda _host: wx.ID_YES)
    monkeypatch.setattr(exporter, "_approve", lambda *_a, **_k: True)
    monkeypatch.setattr(exporter, "show_modal_dialog", lambda dlg, _title: dlg.ShowModal())
    monkeypatch.setattr(wx, "FileDialog", _SaveDialog(tmp_path / "out.wav"))
    frame = _Frame()
    frame.ai_tts_export_mp3()
    assert frame.statuses[0].startswith("Exporting ")
    assert len(frame.statuses) == 2
    assert frame.statuses[1].startswith("Audio export failed: ")
    assert expected in frame.statuses[1]
    assert not (tmp_path / "out.wav").exists()


def test_cloud_document_preview_is_bounded_and_does_not_save(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import wx

    from quill.core.ai import cloud_tts
    from quill.ui import editor_cloud_audio_export as exporter

    frame = _Frame("Hello world. " * 100)
    frame.editor.GetStringSelection = lambda: "Selected passage. " * 100
    actions = iter([wx.ID_NO, wx.ID_CANCEL])
    monkeypatch.setattr(exporter, "choose_export_action", lambda _host: next(actions))
    approvals: list[tuple[str, bool]] = []
    monkeypatch.setattr(
        exporter,
        "_approve",
        lambda _h, _p, _m, text, *, preview: approvals.append((text, preview)) or True,
    )
    monkeypatch.setattr(exporter, "stop_other_speech", lambda _host: None)
    monkeypatch.setattr(
        exporter, "run_audio_job", lambda _parent, _title, work: work(threading.Event(), None)
    )
    samples: list[Path] = []

    def export(_provider: str, text: str, path: Path, *_a: Any, **_k: Any) -> Path:
        assert text == approvals[0][0]
        path.write_bytes(b"synthetic preview")
        samples.append(path)
        return path

    monkeypatch.setattr(cloud_tts, "export_audio", export)
    monkeypatch.setattr(
        exporter, "play_file_preview", lambda path, current: assert_preview(path, current)
    )
    frame.ai_tts_export_mp3()
    assert len(approvals) == len(samples) == 1
    assert approvals[0][1] and len(approvals[0][0]) <= 400
    assert approvals[0][0].startswith("Selected passage.")
    assert not samples[0].exists()


def assert_preview(path: Path, current: Callable[[], bool]) -> None:
    assert path.read_bytes() == b"synthetic preview"
    assert current()


def test_cloud_preview_denied_sends_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    import wx

    from quill.core.ai import cloud_tts
    from quill.ui import editor_cloud_audio_export as exporter

    frame = _Frame()
    actions = iter([wx.ID_NO, wx.ID_CANCEL])
    monkeypatch.setattr(exporter, "choose_export_action", lambda _host: next(actions))
    monkeypatch.setattr(exporter, "show_message_box", lambda *_a, **_k: wx.NO)
    monkeypatch.setattr(cloud_tts, "export_audio", lambda *_a, **_k: pytest.fail("sent text"))
    monkeypatch.setattr(exporter, "run_audio_job", lambda *_a, **_k: pytest.fail("ran preview"))
    frame.ai_tts_export_mp3()


def test_cloud_export_is_unavailable_in_safe_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.ui import editor_cloud_audio_export as exporter

    frame = _Frame()
    monkeypatch.setattr(exporter, "safe_mode", lambda _h: True)
    monkeypatch.setattr(frame, "_resolve_ai_tts_config", lambda: pytest.fail("resolved key"))
    frame.ai_tts_export_mp3()
    assert "Safe Mode" in frame.statuses[0]
