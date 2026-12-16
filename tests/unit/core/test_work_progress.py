"""The family progress model: its sentences, its detail, its order and its throttle."""

from __future__ import annotations

from quill.core.work_progress import (
    DONE,
    FAILED,
    KIND_MODEL_DOWNLOAD,
    KIND_TRANSCRIPTION,
    QUEUED,
    RUNNING,
    STOPPED,
    ProgressThrottle,
    WorkItem,
    WorkProgress,
    detail_lines,
    duration_words,
    estimate_remaining,
    gauge_name,
    item_sentence,
    ordered,
    spoken_summary,
    summary,
)


def _running(title: str = "Episode 212", **facts: object) -> WorkItem:
    progress = WorkProgress(step="transcribing", percent=42.0, remaining_seconds=360.0)
    for name, value in facts.items():
        setattr(progress, name, value)
    return WorkItem(
        id=title, kind=KIND_TRANSCRIPTION, title=title, state=RUNNING, progress=progress
    )


def test_the_cell_sentence_reads_like_the_plan() -> None:
    assert item_sentence(_running()) == "Transcribing Episode 212, 42%, 6 minutes left"


def test_the_spoken_sentence_uses_words_not_symbols() -> None:
    said = item_sentence(_running(), short=False)
    assert said == "Transcribing Episode 212, 42 percent, about 6 minutes left"
    assert "%" not in said and "min " not in said


def test_unknown_facts_render_as_nothing() -> None:
    item = _running(percent=None, remaining_seconds=None)
    assert item_sentence(item) == "Transcribing Episode 212"
    lines = detail_lines(item)
    assert not any(line.startswith(("Speakers", "Phrases", "Done:", "Time left")) for line in lines)


def test_each_step_names_its_own_verb() -> None:
    assert item_sentence(_running(step="finding_speech")).startswith("Finding speech in Episode")
    assert item_sentence(_running(step="saving")).startswith("Saving the transcript of Episode")


def test_a_download_says_its_kind() -> None:
    item = WorkItem(
        id="d",
        kind=KIND_MODEL_DOWNLOAD,
        title="Parakeet Ultra",
        state=RUNNING,
        progress=WorkProgress(step="downloading", percent=61.4, remaining_seconds=120),
    )
    assert item_sentence(item) == "Downloading Parakeet Ultra, 61%, 2 minutes left"
    item.progress.step = "verifying"
    assert item_sentence(item).startswith("Checking Parakeet Ultra")


def test_summary_joins_running_work_and_counts_what_waits() -> None:
    download = WorkItem(
        id="d",
        kind=KIND_MODEL_DOWNLOAD,
        title="Parakeet Ultra",
        state=RUNNING,
        progress=WorkProgress(step="downloading", percent=61, remaining_seconds=120),
    )
    queued = WorkItem(id="q", kind=KIND_TRANSCRIPTION, title="Episode 213", state=QUEUED)
    assert summary([download, queued]) == (
        "Downloading Parakeet Ultra, 61%, 2 minutes left; 1 transcription queued"
    )
    two = [queued, WorkItem(id="r", kind=KIND_TRANSCRIPTION, title="x", state=QUEUED)]
    assert summary(two) == "2 transcriptions queued"


def test_idle_is_empty_and_said_plainly() -> None:
    finished = WorkItem(id="f", kind=KIND_TRANSCRIPTION, title="Old", state=DONE)
    assert summary([finished]) == ""
    assert spoken_summary([finished]) == "Nothing is running in the background."
    assert spoken_summary([_running()]) == (
        "Transcribing Episode 212, 42 percent, about 6 minutes left."
    )


def test_finished_sentences() -> None:
    failed = WorkItem(
        id="f",
        kind=KIND_TRANSCRIPTION,
        title="Episode 9",
        state=FAILED,
        progress=WorkProgress(failure="The recording could not be read."),
    )
    assert (
        item_sentence(failed) == "Could not transcribe Episode 9: The recording could not be read."
    )
    assert item_sentence(WorkItem(id="s", kind=KIND_MODEL_DOWNLOAD, title="M", state=STOPPED)) == (
        "Stopped M"
    )
    assert item_sentence(WorkItem(id="d", kind=KIND_MODEL_DOWNLOAD, title="M", state=DONE)) == (
        "Downloaded M"
    )


def test_duration_words() -> None:
    assert duration_words(40) == "40 seconds"
    assert duration_words(1) == "1 second"
    assert duration_words(360) == "6 minutes"
    assert duration_words(3900) == "1 hour 5 minutes"
    assert duration_words(3900, short=True) == "1 hr 5 min"
    assert duration_words(7200) == "2 hours"


def test_no_estimate_from_the_first_moments() -> None:
    assert estimate_remaining(None, 100) is None
    assert estimate_remaining(1, 100) is None
    assert estimate_remaining(50, 3) is None
    assert estimate_remaining(50, 60) == 60
    assert estimate_remaining(100, 60) is None


def test_detail_tells_the_whole_story() -> None:
    item = _running(
        heard_seconds=300,
        total_seconds=720,
        phrases=88,
        speakers=2,
        speed=4.2,
        elapsed_seconds=71,
        engine="On this computer",
        model="Parakeet",
        language="en",
        output_path="C:/t.txt",
        output_format="Plain text",
        warnings=["No speech in the first 2 minutes"],
    )
    lines = detail_lines(item)
    for expected in (
        "Step: Transcribing",
        "Done: 42 percent",
        "Heard: 5 minutes of 12 minutes",
        "Phrases: 88",
        "Speakers found: 2",
        "Speed: 4.2 times real time",
        "Time left: about 6 minutes",
        "Engine: On this computer",
        "Model: Parakeet",
        "Language: en",
        "Output: C:/t.txt (Plain text)",
        "Warning: No speech in the first 2 minutes",
    ):
        assert expected in lines


def test_a_failure_says_why_and_what_to_try() -> None:
    item = WorkItem(
        id="f",
        kind=KIND_MODEL_DOWNLOAD,
        title="M",
        state=FAILED,
        progress=WorkProgress(failure="It did not arrive.", advice="Press Retry."),
    )
    lines = detail_lines(item)
    assert "Why it failed: It did not arrive." in lines
    assert "What to try: Press Retry." in lines


def test_download_detail_counts_bytes_and_files() -> None:
    item = WorkItem(
        id="d",
        kind=KIND_MODEL_DOWNLOAD,
        title="M",
        state=RUNNING,
        progress=WorkProgress(
            step="verifying",
            bytes_done=300_000_000,
            bytes_total=600_000_000,
            file_name="encoder.onnx",
            file_index=2,
            file_count=4,
            bytes_per_second=5_000_000,
        ),
    )
    lines = detail_lines(item)
    assert "Step: Checking the download" in lines
    assert "Downloaded: 300 MB of 600 MB" in lines
    assert "File: encoder.onnx, 2 of 4 files" in lines
    assert "Speed: 5 MB a second" in lines


def test_order_is_running_then_queued_in_turn_then_newest_history() -> None:
    a = WorkItem(id="a", kind=KIND_TRANSCRIPTION, title="a", state=QUEUED, created_at=2)
    b = WorkItem(id="b", kind=KIND_TRANSCRIPTION, title="b", state=QUEUED, created_at=1)
    old = WorkItem(id="o", kind=KIND_TRANSCRIPTION, title="o", state=DONE, finished_at=1)
    new = WorkItem(id="n", kind=KIND_TRANSCRIPTION, title="n", state=FAILED, finished_at=5)
    run = _running("r")
    assert [item.id for item in ordered([a, old, run, b, new])] == ["r", "b", "a", "n", "o"]
    assert [item.id for item in ordered([old, new], history=1)] == ["n"]


def test_gauge_name_carries_the_percentage() -> None:
    assert gauge_name(_running()) == "Progress: 42 percent"
    assert gauge_name(None) == "Progress: nothing selected"
    assert "done" in gauge_name(WorkItem(id="d", kind=KIND_TRANSCRIPTION, title="d", state=DONE))


def test_progress_survives_a_round_trip_and_bad_values() -> None:
    original = _running(warnings=["w"], bytes_done=5).progress
    assert WorkProgress.from_mapping(original.to_mapping()) == original
    damaged = WorkProgress.from_mapping({
        "percent": "lots",
        "speakers": -3,
        "warnings": "not a list",
        "future_field": 1,
    })
    assert damaged.percent == 0.0
    assert damaged.speakers == 0
    assert damaged.warnings == []
    assert WorkProgress.from_mapping(None) == WorkProgress()


def test_throttle_writes_on_step_change_and_every_two_seconds() -> None:
    now = [0.0]
    throttle = ProgressThrottle(clock=lambda: now[0])
    assert throttle.due("decoding")
    now[0] = 0.5
    assert not throttle.due("decoding")
    assert throttle.due("transcribing")  # a new step is always written
    now[0] = 1.9
    assert not throttle.due("transcribing")
    now[0] = 2.6
    assert throttle.due("transcribing")
