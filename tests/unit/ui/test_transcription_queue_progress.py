"""The transcription runner writes its live progress, throttled, where every app reads it."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation.file_queue import (
    PROGRESS_KEY,
    TRANSCRIBING,
    TranscriptionJob,
    TranscriptionQueue,
)
from quill.core.work_progress import ProgressThrottle
from quill.ui.transcription_queue_progress import QueueProgress, engine_words


class _Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def _tracker(tmp_path: Path, clock: _Clock) -> tuple[QueueProgress, TranscriptionQueue, str]:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="talk.mp3", state=TRANSCRIBING, model="moonshine")
    queue.add([job])
    tracker = QueueProgress(
        queue,
        job.id,
        model_id="moonshine",
        language="en",
        clock=clock,
        throttle=ProgressThrottle(clock=clock),
    )
    return tracker, queue, job.id


def test_writes_on_every_step_change_and_about_every_two_seconds(tmp_path: Path) -> None:
    clock = _Clock()
    tracker, queue, job_id = _tracker(tmp_path, clock)
    assert tracker.report(step="decoding")
    for second in range(1, 11):  # ten progress reports in ten seconds
        clock.now += 1
        tracker.heard(second / 100, second * 6.0)
    # decoding, then the first transcribing report (a step change), then one
    # write every two seconds -- not ten writes for ten reports.
    assert tracker.writes == 6
    stored = queue.get(job_id)
    assert stored is not None
    live = stored._extra[PROGRESS_KEY]
    assert live["step"] == "transcribing"
    assert live["heard_seconds"] > 0
    assert live["engine"] == "On this computer"
    assert live["language"] == "en"
    assert stored.progress == pytest.approx(live["percent"] / 100)


def test_the_estimate_and_speed_come_from_what_was_heard(tmp_path: Path) -> None:
    clock = _Clock()
    tracker, queue, job_id = _tracker(tmp_path, clock)
    clock.now += 60
    assert tracker.heard(0.5, 300.0)
    live = tracker.progress
    assert live.percent == 50.0
    assert live.total_seconds == pytest.approx(600.0)
    assert live.speed == pytest.approx(5.0)
    assert live.remaining_seconds == pytest.approx(60.0)


def test_a_busy_queue_file_never_stops_the_transcription(tmp_path: Path) -> None:
    class Busy:
        def set_progress(self, *_args: Any, **_kwargs: Any) -> bool:
            raise OSError("locked")

    tracker = QueueProgress(Busy(), "x")
    assert tracker.report(step="decoding") is False


def test_engine_words() -> None:
    assert engine_words("openai:gpt-4o-transcribe") == (
        "OpenAI, over the internet",
        "gpt-4o-transcribe",
    )
    engine, model = engine_words("moonshine")
    assert engine == "On this computer"
    assert model.startswith("Moonshine")
