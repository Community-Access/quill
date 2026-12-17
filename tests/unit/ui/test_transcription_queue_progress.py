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


# -- stages, and the speaker-finding choice ------------------------------------


def test_run_transcriber_passes_a_stage_only_to_a_run_that_takes_one() -> None:
    from quill.ui.transcription_queue_progress import run_transcriber

    class Old:
        def run(self, progress: Any, cancelled: Any) -> str:
            return "old"

    class New:
        def run(self, progress: Any, cancelled: Any, stage: Any = None) -> str:
            stage("Finding speakers")
            return "new"

    stages: list[str] = []
    assert run_transcriber(Old(), None, lambda: False, stages.append) == "old"
    assert run_transcriber(New(), None, lambda: False, stages.append) == "new"
    assert stages == ["Finding speakers"]


def test_a_stage_reaches_the_queue_and_holds_against_late_progress(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from quill.ui.transcription_queue_progress import StageReport, said_stage, step_for_stage

    clock = _Clock()
    tracker, queue, job_id = _tracker(tmp_path, clock)
    entry = SimpleNamespace(tracker=tracker, queue_job=queue.get(job_id))
    forwarded: list[Any] = []
    notices: list[dict[str, Any]] = []
    report = StageReport(
        queue, entry, "talk.mp3", forwarded.append, lambda e, **f: notices.append(f)
    )
    report("Finding speakers")
    assert step_for_stage("Finding speakers") == "finding_speakers"
    assert tracker.progress.step == "finding_speakers"
    stored = queue.get(job_id)
    assert stored is not None and stored.message == "Finding speakers in talk.mp3"
    assert notices[0]["body"] == "Finding speakers in talk.mp3."
    assert forwarded == [("stage", "Finding speakers in talk.mp3")]
    tracker.heard(1.0, 60.0)  # the recognizer's last report does not take the step back
    assert tracker.progress.step == "finding_speakers"
    assert said_stage(entry, forwarded[0]) == "Finding speakers in talk.mp3"
    assert said_stage(entry, forwarded[0]) == ""  # once
    assert said_stage(entry, (0.5, 30.0)) == ""


def test_the_speaker_choice_survives_a_restart(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from quill.ui.transcription_queue_record import stored_job

    host = SimpleNamespace(_dictation_app_name=lambda: "QUILL")
    choice = SimpleNamespace(
        path=tmp_path / "talk.mp3",
        model="moonshine",
        language="en",
        timestamps=False,
        obey_commands=False,
        remove_fillers=False,
        dash="em",
        translate=False,
        keywords=(),
        find_speakers=True,
        speaker_count=3,
    )
    queue = TranscriptionQueue(tmp_path)
    queue.add([stored_job(choice, host, batch="", cloud_approved=False)])
    reread = TranscriptionQueue(tmp_path).jobs()[0]
    assert reread.find_speakers is True
    del choice.find_speakers  # a FileJob from before speaker finding
    assert stored_job(choice, host, batch="", cloud_approved=False).find_speakers is False
    old_entry = TranscriptionJob.from_mapping({"id": "x", "source_path": "a.mp3"})
    assert old_entry is not None and old_entry.find_speakers is False
    assert old_entry.file_job().speaker_count == 0
    made = reread.file_job()
    assert made.find_speakers is True and made.speaker_count == 3


@pytest.mark.parametrize("count", [-1, 1, 9, "invalid", None])
def test_invalid_saved_speaker_count_means_not_sure(count: object) -> None:
    job = TranscriptionJob.from_mapping({
        "id": "test",
        "find_speakers": True,
        "speaker_count": count,
    })
    assert job is not None and job.file_job().speaker_count == 0


def test_speakers_first_then_words_without_doubling_the_audio_length(tmp_path: Path) -> None:
    """Speakers come first (FIRST_SHARE of the bar over the whole decoded
    recording), then the words fill the rest; neither doubles the length."""
    from quill.core.windows_dictation.speakers_first import FIRST_SHARE

    clock = _Clock()
    _, queue, job_id = _tracker(tmp_path, clock)
    tracker = QueueProgress(
        queue, job_id, find_speakers=True, clock=clock, throttle=ProgressThrottle(clock=clock)
    )
    assert tracker.report(step="finding_speakers")
    clock.now += 3
    assert tracker.heard(FIRST_SHARE / 2, 60.0)
    stored = queue.get(job_id)
    assert stored is not None
    assert stored._extra[PROGRESS_KEY]["step"] == "finding_speakers"
    assert stored._extra[PROGRESS_KEY]["total_seconds"] == pytest.approx(60.0)
    clock.now += 3
    for late in (None, FIRST_SHARE / 4):
        assert not tracker.heard(late, 60.0)  # never backwards
    assert tracker.report(step="transcribing")
    clock.now += 3
    halfway = FIRST_SHARE + (1 - FIRST_SHARE) / 2
    assert tracker.heard(halfway, 30.0)
    assert tracker.progress.total_seconds == pytest.approx(60.0)
    assert tracker.progress.step == "transcribing"


def test_without_a_speaker_step_the_words_fill_the_whole_bar(tmp_path: Path) -> None:
    """Find speakers on but its model missing: no speaker step runs."""
    clock = _Clock()
    _, queue, job_id = _tracker(tmp_path, clock)
    tracker = QueueProgress(
        queue, job_id, find_speakers=True, clock=clock, throttle=ProgressThrottle(clock=clock)
    )
    assert tracker.heard(0.25, 15.0)
    assert tracker.progress.total_seconds == pytest.approx(60.0)
