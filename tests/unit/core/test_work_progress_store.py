"""The durable sources of background work, and the provider interface."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.core.windows_dictation.file_queue import (
    PROGRESS_KEY,
    QUEUED,
    TRANSCRIBING,
    TranscriptionJob,
    TranscriptionQueue,
)
from quill.core.work_progress import (
    DONE,
    FAILED,
    HISTORY_LIMIT,
    KIND_MODEL_DOWNLOAD,
    KIND_TRANSCRIPTION,
    RUNNING,
    STOPPED,
    ProgressThrottle,
    WorkProgress,
)
from quill.core.work_progress_store import WorkStore, collect, from_transcription_job


def test_a_transcription_job_becomes_a_row_with_its_live_progress(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(app="QUILL", source_path=str(tmp_path / "Episode 212.mp3"))
    queue.add([job])
    queue.update(job.id, state=TRANSCRIBING)
    written = WorkProgress(step="transcribing", percent=42.0, remaining_seconds=360.0)
    assert queue.set_progress(job.id, written.to_mapping(), fraction=0.42, message="Transcribing")
    stored = queue.get(job.id)
    assert stored is not None
    assert stored.progress == pytest.approx(0.42)  # what older builds read
    row = from_transcription_job(stored)
    assert row.kind == KIND_TRANSCRIPTION
    assert row.title == "Episode 212"
    assert row.state == RUNNING
    assert row.progress.percent == 42.0
    assert row.app == "QUILL"


def test_an_old_queue_file_reads_unchanged(tmp_path: Path) -> None:
    folder = tmp_path / "dictation"
    folder.mkdir()
    (folder / "transcription-queue.json").write_text(
        json.dumps({
            "version": 1,
            "jobs": [
                {"id": "old", "source_path": "a.mp3", "state": "transcribing", "progress": 0.3}
            ],
        }),
        encoding="utf-8",
    )
    [row] = collect(tmp_path)
    assert row.state == RUNNING
    assert row.progress.percent == pytest.approx(30.0)
    assert row.progress.step == "decoding"


def test_progress_is_kept_through_unrelated_updates_and_cleared_on_retry(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="a.mp3", state="failed")
    queue.add([job])
    queue.set_progress(job.id, {"failure": "bad"})
    queue.update(job.id, message="still failed")
    stored = queue.get(job.id)
    assert stored is not None and stored._extra[PROGRESS_KEY] == {"failure": "bad"}
    assert queue.retry(job.id)
    stored = queue.get(job.id)
    assert stored is not None and PROGRESS_KEY not in stored._extra


def test_move_reorders_waiting_jobs_and_the_runner_takes_them_in_that_order(
    tmp_path: Path,
) -> None:
    queue = TranscriptionQueue(tmp_path)
    jobs = [
        TranscriptionJob(source_path=f"{name}.mp3", created_at=float(index))
        for index, name in enumerate("abc")
    ]
    queue.add(jobs)
    a, b, c = jobs
    assert queue.move(c.id, -1)
    assert queue.move(c.id, -1)
    assert not queue.move(c.id, -1)  # already first
    assert not queue.move(a.id, 5)
    order = [job.id for job in sorted(queue.jobs(), key=lambda job: job.created_at)]
    assert order == [c.id, a.id, b.id]
    claimed = queue.claim_next()
    assert claimed is not None and claimed.id == c.id


def test_move_breaks_a_tie(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    first = TranscriptionJob(source_path="1.mp3", created_at=5.0)
    second = TranscriptionJob(source_path="2.mp3", created_at=5.0)
    queue.add([first, second])
    assert queue.move(second.id, -1)
    claimed = queue.claim_next()
    assert claimed is not None and claimed.id == second.id


def test_a_running_job_cannot_move(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="a.mp3", state=TRANSCRIBING)
    other = TranscriptionJob(source_path="b.mp3", state=QUEUED)
    queue.add([job, other])
    assert not queue.move(job.id, 1)


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_the_reporter_throttles_and_finishes(tmp_path: Path) -> None:
    clock = _Clock()
    store = WorkStore(tmp_path, clock=clock)
    reporter = store.begin(KIND_MODEL_DOWNLOAD, "Parakeet", extra={"model_id": "p"})
    reporter._throttle = ProgressThrottle(clock=clock)
    assert reporter.report(step="downloading", percent=10.0)
    assert not reporter.report(percent=11.0)  # within two seconds, same step
    assert reporter.report(step="verifying")  # a step change writes at once
    clock.now += 2.5
    assert reporter.report(percent=50.0)
    row = store.get(reporter.item_id)
    assert row is not None and row.state == RUNNING and row.progress.percent == 50.0
    assert row.progress.elapsed_seconds == pytest.approx(2.5)
    assert store.extra(reporter.item_id) == {"model_id": "p"}
    reporter.finish(DONE, output_path="C:/models/p")
    reporter.finish(FAILED)  # once only
    row = store.get(reporter.item_id)
    assert row is not None and row.state == DONE and row.progress.percent == 100.0


def test_stop_reaches_the_runner_and_only_finished_jobs_are_forgotten(tmp_path: Path) -> None:
    store = WorkStore(tmp_path)
    reporter = store.begin(KIND_MODEL_DOWNLOAD, "M")
    assert not reporter.should_stop()
    assert not store.remove(reporter.item_id)
    assert store.request_stop(reporter.item_id)
    reporter._stop_checked = float("-inf")
    assert reporter.should_stop()
    reporter.finish(STOPPED)
    assert not store.request_stop(reporter.item_id)
    assert store.remove(reporter.item_id)
    assert store.items() == []


def test_an_abandoned_running_job_reads_as_interrupted(tmp_path: Path) -> None:
    clock = _Clock()
    store = WorkStore(tmp_path, clock=clock)
    store.begin(KIND_MODEL_DOWNLOAD, "M")
    clock.now += 600
    [row] = store.items()
    assert row.state == STOPPED
    assert "Interrupted" in row.message


def test_history_is_capped(tmp_path: Path) -> None:
    store = WorkStore(tmp_path)
    store.folder.mkdir(parents=True)
    finished = [
        {
            "id": f"m{index}",
            "kind": KIND_MODEL_DOWNLOAD,
            "title": f"M{index}",
            "state": DONE,
            "finished_at": float(index),
        }
        for index in range(HISTORY_LIMIT + 5)
    ]
    store.path.write_text(json.dumps({"version": 1, "jobs": finished}), encoding="utf-8")
    store.begin(KIND_MODEL_DOWNLOAD, "new").finish(DONE)
    rows = store.items()
    assert len(rows) == HISTORY_LIMIT
    assert "M0" not in {row.title for row in rows}
    assert "new" in {row.title for row in rows}


def test_collect_reads_both_sources_and_survives_damage(tmp_path: Path) -> None:
    TranscriptionQueue(tmp_path).add([TranscriptionJob(source_path="a.mp3")])
    WorkStore(tmp_path).begin(KIND_MODEL_DOWNLOAD, "M")
    assert {row.kind for row in collect(tmp_path)} == {KIND_TRANSCRIPTION, KIND_MODEL_DOWNLOAD}
    (tmp_path / "activity" / "background-work.json").write_text("{not json", encoding="utf-8")
    assert {row.kind for row in collect(tmp_path)} == {KIND_TRANSCRIPTION}


def test_a_done_job_points_at_its_transcript() -> None:
    job = SimpleNamespace(
        id="x",
        state="done",
        source_path="a.mp3",
        output_path="C:/t.txt",
        message="Done",
        _extra={},
        language="en",
        model="moonshine",
        app="QUILL",
        created_at=0.0,
        started_at=0.0,
        finished_at=0.0,
        progress=1.0,
    )
    row = from_transcription_job(job)
    assert row.state == DONE
    assert row.progress.output_path == "C:/t.txt"
    assert row.progress.percent == 100.0
