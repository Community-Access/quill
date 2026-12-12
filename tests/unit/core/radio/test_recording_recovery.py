"""Recordings, schedules and reminders in an isolated Radio profile."""

import json
from datetime import datetime

import pytest

from quill.core.radio import recording_resume, recording_schedule, reminders
from quill.core.radio.recording import RecordingSettings
from quill.core.radio.recording_song_watch import SongSplitter


def _schedule(name):
    return dict(
        id=name,
        station_name=name,
        stream_url="https://radio.example/music",
        recurrence="once",
        run_at="2026-12-12T08:00:00",
    )


@pytest.mark.parametrize(
    "broken",
    [
        {"duration_minutes": float("inf")},
        {"duration_minutes": 10**18},
        {"duration_minutes": True},
        {"recurrence": "weekly", "weekday": 5.5},
        {"recurrence": "weekly", "weekday": float("nan")},
    ],
)
def test_load_and_poll_keep_the_other_recording(tmp_path, broken):
    path = tmp_path / "radio_recording_schedule.json"
    path.write_text(json.dumps([dict(_schedule("A"), **broken), _schedule("B")]), encoding="utf-8")
    before = path.read_bytes()
    entries = recording_schedule.load_schedule(tmp_path)
    assert len(entries) == 2
    due = recording_schedule.due_entries(entries, datetime(2026, 12, 12, 8, 15))
    assert [entry.id for entry in due] == ["B"]
    assert path.read_bytes() == before


def test_poll_isolates_calendar_overflow_even_after_load():
    bad = recording_schedule.RecordingScheduleEntry(**_schedule("A"), duration_minutes=10**18)
    good = recording_schedule.RecordingScheduleEntry(**_schedule("B"))
    assert recording_schedule.due_entries([bad, good], datetime(2026, 12, 12, 8, 15)) == [good]


def test_recovery_skips_only_an_unreadable_marker(tmp_path):
    source = tmp_path / "radio_active_recording.json"
    source.write_text(json.dumps({"duration_minutes": float("inf")}), encoding="utf-8")
    marker = recording_resume.ActiveRecordingMarker(
        "Radio",
        "https://radio.example/music",
        "part",
        "done",
        "2026-12-12T09:00:00",
        "2026-12-12T09:30:00",
        30,
        job_id="one",
    )
    recording_resume.save_marker(tmp_path, marker)
    assert recording_resume.load_markers(tmp_path) == [marker]
    assert source.is_file()


@pytest.mark.parametrize("lead", [float("inf"), 10**18])
def test_invalid_lead_keeps_reminders_at_their_due_time(tmp_path, lead):
    source = reminders.store_path(tmp_path)
    source.write_text(
        json.dumps([
            {"reminder_id": "a", "due": "2026-12-12T10:00:00", "lead_seconds": lead},
            {"reminder_id": "b", "due": "2026-12-12T09:30:00", "lead_seconds": 300},
        ]),
        encoding="utf-8",
    )
    first, second = reminders.load_reminders(tmp_path)
    assert first.reminder_id == "b" and first.fires_at.minute == 25
    assert second.reminder_id == "a" and second.fires_at == second.due and second.lead_seconds == 0


def test_missing_recording_folders_use_the_normal_defaults():
    settings = RecordingSettings.from_dict({"destination_root": None, "temp_dir": None})
    assert settings.destination_root == settings.temp_dir == ""


def test_recording_reduces_title_requests_after_signal_loss_and_recovers(monkeypatch):
    events = iter(["A - First", "", OSError("offline"), "  ", "", "", "B - Second", "B - Second"])

    def read(url):
        title = next(events)
        if isinstance(title, Exception):
            raise title
        return title

    splitter = SongSplitter(read_title=read, start_threads=False)
    splitter.connection("one", "https://radio.example/stream", enabled=True, continuation=False)
    watch = splitter._watches["one"]
    waits = []

    def wait(interval):
        waits.append(interval)
        if len(waits) >= 8:
            watch.stopped.set()

    monkeypatch.setattr(watch.stopped, "wait", wait)
    watch._run()
    assert waits == [10, 10, 20, 40, 60, 60, 10, 10]
    assert watch.timeline.first_title == "A - First"
    assert len(watch.timeline.changes) == 1
