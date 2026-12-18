"""Encoder log ownership across failed starts and delayed shutdown (#3421)."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.demo_recording import DemoPlan
from quill.core.demo_recording_ffmpeg import Capabilities
from quill.platform.windows import demo_media, screen_recorder


def test_recording_start_closes_the_log_if_the_encoder_cannot_launch(tmp_path, monkeypatch):
    monkeypatch.setattr(screen_recorder, "choose_backend", lambda plan, caps: (plan, "gdigrab"))
    recorder = screen_recorder.DemoRecorder(
        DemoPlan(
            target_kind="display",
            target_label="Test",
            bounds=(0, 0, 1280, 720),
            display_bounds=(0, 0, 1280, 720),
            folder=str(tmp_path),
            sources=(),
        ),
        ffmpeg="ffmpeg",
        caps=Capabilities(),
        on_event=lambda *args: None,
    )
    log = Mock()
    launch = Mock(side_effect=FileNotFoundError("encoder unavailable"))
    with monkeypatch.context() as patch:
        patch.setattr(demo_media.subprocess, "Popen", launch)
        patch.setattr(demo_media.Path, "open", Mock(return_value=log))
        with pytest.raises(OSError, match="Could not run FFmpeg"):
            recorder.start()
    launch.assert_called_once()
    log.close.assert_called_once_with()
    assert recorder.state == "idle"


@pytest.mark.parametrize("extra", [b"", b"last line"])
def test_late_reader_owns_the_log_until_the_final_line(extra, monkeypatch):
    # Hold the reader until stop's bounded join returns, without sleeping.
    workers = []

    def defer(*, target, **kwargs):
        worker = Mock()
        worker.run = target
        workers.append(worker)
        return worker

    child = SimpleNamespace(stderr=BytesIO(b"first line\r\n" + extra), poll=lambda: 1)
    monkeypatch.setattr(demo_media.subprocess, "Popen", lambda *a, **kw: child)
    monkeypatch.setattr(demo_media, "threading", SimpleNamespace(Thread=defer))
    path = Mock()
    log = path.open.return_value
    encoder = demo_media.FFmpegProcess(["ffmpeg"], log_path=path)
    encoder.launch()
    assert encoder.stop() == 1
    workers[0].join.assert_called_once()
    log.close.assert_not_called()

    workers[0].run()
    assert encoder.tail == (["first line", "last line"] if extra else ["first line"])
    assert [call.args[0] for call in log.write.call_args_list] == [
        line + "\n" for line in encoder.tail
    ]
    encoder.stop()
    log.close.assert_called_once_with()
