"""The shared Progress window, its status cell and Say Progress (transcription plan 6)."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.windows_dictation.file_queue import (
    DONE,
    QUEUED,
    TRANSCRIBING,
    TranscriptionJob,
    TranscriptionQueue,
)
from quill.core.work_progress import KIND_MODEL_DOWNLOAD, WorkProgress
from quill.core.work_progress_store import WorkStore
from quill.ui import work_progress_commands as commands
from quill.ui import work_progress_window as progress_window


class _Host:
    """An app that watches the queue (as Cast and Radio do) and can speak."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.said: list[str] = []
        self.opened: list[Path] = []
        self.settings = SimpleNamespace(open_progress_on_start=True)

    def _dictation_data_dir(self) -> Path:
        return self.data_dir

    def _dictation_app_name(self) -> str:
        return "QUILL"

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_open_transcript(self, path: Path) -> None:
        self.opened.append(path)


@pytest.fixture(autouse=True)
def _fresh_cache() -> Any:
    commands._CACHE.clear()
    progress_window._TOLD.clear()
    yield
    commands._CACHE.clear()


@pytest.fixture
def window_for(wx_session_app: Any) -> Any:
    made: list[Any] = []

    def make(host: _Host) -> progress_window.WorkProgressWindow:
        window = progress_window.open_progress(host)
        made.append(window)
        return window

    yield make
    for window in made:
        try:
            window._stop_timer()
            window.Destroy()
        except RuntimeError:
            pass
    wx_session_app.Yield()


def _jobs(tmp_path: Path) -> tuple[TranscriptionQueue, list[TranscriptionJob]]:
    queue = TranscriptionQueue(tmp_path)
    running = TranscriptionJob(
        app="QUILL Transcribe",
        source_path=str(tmp_path / "Episode 212.mp3"),
        state=TRANSCRIBING,
        created_at=1.0,
        started_at=1.0,
    )
    waiting = [
        TranscriptionJob(source_path=str(tmp_path / f"{name}.mp3"), created_at=float(at))
        for at, name in ((2, "first"), (3, "second"), (4, "third"))
    ]
    queue.add([running, *waiting])
    queue.set_progress(
        running.id,
        WorkProgress(step="transcribing", percent=42.0, remaining_seconds=360.0).to_mapping(),
    )
    return queue, [running, *waiting]


def test_it_is_a_modeless_frame_with_one_instance_per_app(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    _jobs(tmp_path)
    window = window_for(host)
    assert isinstance(window, wx.Frame)
    assert not isinstance(window, wx.Dialog)
    assert window.GetTitle() == "Progress"
    assert window.close_button.GetId() == wx.ID_CLOSE
    assert progress_window.open_progress(host) is window
    assert window.list.GetItemCount() == 4
    first = [window.list.GetItemText(0, column) for column in range(6)]
    assert first[:3] == ["Transcription: Episode 212", "Transcribing", "42%"]
    assert first[4] == "6 minutes"
    assert window.gauge.GetValue() == 42
    assert window.gauge.GetName() == "Progress: 42 percent"
    assert "Step: Transcribing" in window.details.GetValue()


def test_refresh_keeps_the_selection_and_updates_rows_in_place(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[2].id)
    rebuilt: list[bool] = []
    real = window._rebuild
    monkeypatch.setattr(window, "_rebuild", lambda *a: (rebuilt.append(True), real(*a)))
    queue.set_progress(jobs[0].id, WorkProgress(step="transcribing", percent=60.0).to_mapping())
    window.refresh()
    assert rebuilt == []  # same jobs: rewritten in place, not rebuilt
    assert window.list.GetItemText(0, 2) == "60%"
    assert window.selected_id() == jobs[2].id
    queue.add([TranscriptionJob(source_path=str(tmp_path / "new.mp3"), created_at=0.5)])
    window.refresh()
    assert rebuilt == [True]
    assert window.selected_id() == jobs[2].id  # the place survives a new row


def test_move_up_and_down_reorder_the_durable_queue(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    assert window.select(jobs[3].id)
    assert window.up_button.IsEnabled() and not window.down_button.IsEnabled()
    window._move(-1)
    window._move(-1)
    claimed = queue.claim_next()
    assert claimed is not None and claimed.id == jobs[3].id
    assert window.selected_id() == jobs[3].id  # focus follows the moved row
    queue.requeue(claimed.id)
    window.select(jobs[1].id)
    window._move(1)
    order = [
        job.id
        for job in sorted(queue.jobs(), key=lambda job: job.created_at)
        if job.state == QUEUED
    ]
    assert order.index(jobs[1].id) > order.index(jobs[2].id)


def test_stop_retry_forget_and_open(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    transcript = tmp_path / "saved.txt"
    transcript.write_text("Words.", encoding="utf-8")
    queue = TranscriptionQueue(tmp_path)
    waiting = TranscriptionJob(source_path=str(tmp_path / "wait.mp3"))
    done = TranscriptionJob(
        source_path=str(tmp_path / "done.mp3"), state=DONE, output_path=str(transcript)
    )
    queue.add([waiting, done])
    window = window_for(host)
    window.select(waiting.id)
    window._stop()
    stored = queue.get(waiting.id)
    assert stored is not None and stored.state == "stopped"
    assert window.retry_button.IsEnabled()
    window._retry()
    stored = queue.get(waiting.id)
    assert stored is not None and stored.state == QUEUED
    window.select(done.id)
    assert window.open_button.IsEnabled()
    window._open()
    assert host.opened == [transcript]
    window._forget()
    assert queue.get(done.id) is None


def test_close_closes_and_the_work_goes_on(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    timer = window._timer
    window.Close()
    wx.GetApp().Yield()
    assert not timer.IsRunning()
    assert getattr(host, "_work_progress_window", None) is None
    stored = queue.get(jobs[0].id)
    assert stored is not None and stored.state == TRANSCRIBING
    assert window_for(host) is not window


def test_escape_minimizes_to_the_status_bar_and_says_so_once(
    window_for: Any, tmp_path: Path
) -> None:
    host = _Host(tmp_path)
    _jobs(tmp_path)
    window = window_for(host)
    escape = SimpleNamespace(GetKeyCode=lambda: wx.WXK_ESCAPE, HasAnyModifiers=lambda: False)
    window._on_char_hook(escape)
    assert not window.IsShown()
    assert host.said == ["Still working. The status bar shows progress."]
    progress_window.open_progress(host)
    assert window.IsShown()
    window.minimize_to_status_bar()
    assert host.said == ["Still working. The status bar shows progress."]  # once


def test_a_job_another_app_finishes_is_said_once(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    queue.update(jobs[0].id, state=DONE)
    window.refresh()
    window.refresh()
    assert host.said == ["Transcribed Episode 212."]


def test_a_download_this_process_runs_is_not_said_twice(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    store = WorkStore(tmp_path)
    reporter = store.begin(KIND_MODEL_DOWNLOAD, "Parakeet")
    window = window_for(host)
    assert window.list.GetItemText(0, 0) == "Download: Parakeet"
    assert not window.up_button.IsEnabled()
    reporter.finish(DONE)
    window.refresh()
    assert host.said == []
    assert store.items()[0].pid == os.getpid()


def test_the_cell_says_everything_and_opens_the_window(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    _jobs(tmp_path)
    WorkStore(tmp_path).begin(
        KIND_MODEL_DOWNLOAD,
        "Parakeet Ultra",
        progress=WorkProgress(step="downloading", percent=61, remaining_seconds=120),
    )
    assert commands.cell_text(host) == (
        "Transcribing Episode 212, 42%, 6 min left; "
        "Downloading Parakeet Ultra, 61%, 2 min left; 3 transcriptions queued"
    )
    from quill.ui.radio.status_cells import CellSpec

    spec = commands.progress_cell_spec(CellSpec, host, wx)
    assert spec.key == "progress" and spec.name == "Progress"
    spec.activate()
    window = getattr(host, "_work_progress_window", None)
    assert window is not None and window.IsShown()
    window_for(host)  # cleaned up with the others
    assert window.selected() is not None and window.selected().state == "running"


def test_say_progress_speaks_the_whole_sentence(tmp_path: Path) -> None:
    host = _Host(tmp_path)
    assert commands.say_progress(host) == "Nothing is running in the background."
    _jobs(tmp_path)
    said = commands.say_progress(host)
    assert said.startswith("Transcribing Episode 212, 42 percent, about 6 minutes left;")
    assert said.endswith("3 transcriptions queued.")
    assert host.said[-1] == said


def test_the_preference_is_read_and_kept(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    host = _Host(tmp_path)
    saved: list[Any] = []
    monkeypatch.setattr("quill.core.settings.save_settings", saved.append)
    assert commands.opens_on_start(host)
    commands.set_opens_on_start(host, False)
    assert host.settings.open_progress_on_start is False
    assert saved == [host.settings]
    opened: list[Any] = []
    monkeypatch.setattr(commands, "_open_safely", lambda *a: opened.append(a))
    commands.open_when_work_starts(host, "job")
    assert opened == []


def test_activity_lists_work_another_app_runs(tmp_path: Path) -> None:
    host = _Host(tmp_path)
    _jobs(tmp_path)
    lines = commands.activity_lines(host)
    assert lines == [
        "Transcribing Episode 212, 42 percent, about 6 minutes left (in QUILL Transcribe)"
    ]
