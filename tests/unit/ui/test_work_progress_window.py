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
    PROGRESS_KEY,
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
        self.quiet: list[str] = []
        self.opened: list[Path] = []
        self.settings = SimpleNamespace(open_progress_on_start=True)

    def _dictation_data_dir(self) -> Path:
        return self.data_dir

    def _dictation_app_name(self) -> str:
        return "QUILL"

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_say_quietly(self, text: str) -> None:
        self.quiet.append(text)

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


def _jobs(
    tmp_path: Path, *, runner_pid: int = 0
) -> tuple[TranscriptionQueue, list[TranscriptionJob]]:
    queue = TranscriptionQueue(tmp_path)
    running = TranscriptionJob(
        app="QUILL Transcribe",
        source_path=str(tmp_path / "Episode 212.mp3"),
        state=TRANSCRIBING,
        created_at=1.0,
        started_at=1.0,
        _extra={
            "runner_pid": runner_pid,
            PROGRESS_KEY: WorkProgress(
                step="transcribing", percent=42.0, remaining_seconds=360.0
            ).to_mapping(),
        },
    )
    waiting = [
        TranscriptionJob(source_path=str(tmp_path / f"{name}.mp3"), created_at=float(at))
        for at, name in ((2, "first"), (3, "second"), (4, "third"))
    ]
    queue.add([running, *waiting])
    return queue, [running, *waiting]


def test_it_is_a_modeless_frame_with_one_instance_per_app(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    _jobs(tmp_path)
    window = window_for(host)
    assert isinstance(window, wx.Frame)
    assert not isinstance(window, wx.Dialog)
    assert window.GetTitle() == "Progress - QUILL"
    assert window.close_button.GetId() == wx.ID_CLOSE
    assert progress_window.open_progress(host) is window
    assert window.list.GetItemCount() == 4
    first = [window.list.GetItemText(0, column) for column in range(6)]
    assert first[:3] == ["Transcription: Episode 212", "Transcribing", "42%"]
    assert first[4] == "about 6 minutes left"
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
    said = "Still working. Say Progress, Ctrl+Shift+PageDown, tells you where it has got."
    assert host.said == [said]
    progress_window.open_progress(host)
    assert window.IsShown()
    window.minimize_to_status_bar()
    assert host.said == [said]  # once


def test_a_job_another_app_finishes_is_said_once(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path, runner_pid=os.getpid() + 1)
    monkeypatch.setattr(progress_window, "process_running", lambda pid: False)
    window = window_for(host)
    queue.update(jobs[0].id, state=DONE)
    window.refresh()
    window.refresh()
    # News nobody asked for: the quiet path, which Quiet Mode may hold back.
    assert host.quiet == ["Transcribed Episode 212."]
    assert host.said == []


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
        "Transcribing Episode 212, 42%, 6 minutes left; "
        "Downloading Parakeet Ultra, 61%, 2 minutes left; 3 transcriptions queued"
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


# -- the accessibility review, 15 December 2026 --------------------------------


def test_stop_puts_focus_on_the_list_before_it_speaks(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B1: Stop disables itself; focus goes to the row first, then the sentence."""
    host = _Host(tmp_path)
    queue = TranscriptionQueue(tmp_path)
    waiting = TranscriptionJob(source_path=str(tmp_path / "wait.mp3"))
    queue.add([waiting])
    window = window_for(host)
    window.select(waiting.id)
    order: list[str] = []
    real_focus = window.focus_list
    monkeypatch.setattr(window, "focus_list", lambda: (order.append("focus"), real_focus()))
    monkeypatch.setattr(host, "_dictation_say", lambda text: order.append(text))
    window.stop_button.SetFocus()
    window._stop()
    assert order[0] == "focus"
    assert order[-1] == "Removed wait from the queue."  # N8
    assert wx.Window.FindFocus() is not window.stop_button


def test_the_tick_moves_focus_off_a_button_it_is_about_to_disable(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[0].id)
    assert window.stop_button.IsEnabled()
    moved: list[bool] = []
    monkeypatch.setattr(window, "focus_list", lambda: moved.append(True))
    monkeypatch.setattr(wx.Window, "FindFocus", staticmethod(lambda: window.stop_button))
    queue.update(jobs[0].id, state=DONE)
    window.refresh()
    assert moved and not window.stop_button.IsEnabled()


def test_f1_is_wired_and_every_app_answers_for_the_window(
    tmp_path: Path, wx_session_app: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """B4: F1 is bound on the window, and each catalogue knows "Progress - <app>"."""
    from quill.core import lite_surface_help
    from quill.core.podcasts import surface_help as cast_help
    from quill.core.radio import surface_help as radio_help
    from quill.core.transcribe import surface_help as transcribe_help
    from quill.core.windows_dictation.surface_help import PROGRESS_PURPOSE
    from quill.ui import app_context_help
    from quill.ui.context_help import quill_window_purpose

    installed: list[Any] = []
    monkeypatch.setattr(
        app_context_help, "install", lambda window, wx=None: installed.append(window)
    )
    window = progress_window.WorkProgressWindow(None, _Host(tmp_path))
    try:
        assert installed == [window]
    finally:
        window._stop_timer()
        window.Destroy()
    for app, lookup in (
        ("QUILL", quill_window_purpose),
        ("QUILL Lite", lite_surface_help.purpose_for_title),
        ("QUILL Transcribe", transcribe_help.purpose_for_title),
        ("QUILL Cast", cast_help.purpose_for_title),
        ("Quill Radio", radio_help.purpose_for_title),
    ):
        assert lookup(f"Progress - {app}") == PROGRESS_PURPOSE, app


def test_f1_on_the_window_asks_for_help(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.ui import app_context_help

    asked: list[Any] = []
    monkeypatch.setattr(app_context_help, "show_help", lambda window: asked.append(window))
    window = window_for(_Host(tmp_path))
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_F1)
    event.SetEventObject(window)
    window.GetEventHandler().ProcessEvent(event)
    assert asked == [window]


def test_with_nothing_to_show_one_row_says_so(window_for: Any, tmp_path: Path) -> None:
    """S6."""
    window = window_for(_Host(tmp_path))
    assert window.list.GetItemCount() == 1
    assert window.list.GetItemText(0, 0) == "Nothing is running in the background."
    assert window.selected() is None
    assert not any(button.IsEnabled() for button in window._buttons)
    assert window.summary.GetLabel() == "Nothing is running in the background."


def test_the_placeholder_goes_when_work_arrives(window_for: Any, tmp_path: Path) -> None:
    host = _Host(tmp_path)
    window = window_for(host)
    _jobs(tmp_path)
    window.refresh()
    assert window.list.GetItemCount() == 4
    assert window.list.GetItemText(0, 0) == "Transcription: Episode 212"


def test_when_the_selected_row_goes_the_row_now_in_its_place_is_chosen(
    window_for: Any, tmp_path: Path
) -> None:
    """S7: not the first row."""
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[2].id)
    queue.stop(jobs[2].id)
    queue.remove(jobs[2].id)  # gone, by another app's Forget
    window.refresh()
    assert window.selected_id() == jobs[3].id


def test_move_says_where_the_job_now_waits(window_for: Any, tmp_path: Path) -> None:
    """S8."""
    host = _Host(tmp_path)
    _queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[3].id)
    window._move(-1)
    assert host.said[-1] == "Moved third up; 2nd of 3 waiting."


def test_the_cells_say_what_they_are(window_for: Any, tmp_path: Path) -> None:
    """S9: "3 minutes taken", "about 6 minutes left"."""
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    queue.set_progress(
        jobs[0].id,
        WorkProgress(
            step="transcribing", percent=42.0, elapsed_seconds=180, remaining_seconds=360
        ).to_mapping(),
    )
    window = window_for(host)
    assert window.list.GetItemText(0, 3) == "3 minutes taken"
    assert window.list.GetItemText(0, 4) == "about 6 minutes left"


def test_enter_on_unfinished_work_says_there_is_nothing_yet(
    window_for: Any, tmp_path: Path
) -> None:
    """N1."""
    host = _Host(tmp_path)
    _queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[0].id)
    window._open()
    assert host.said[-1] == "Episode 212 is still transcribing; nothing to open yet."


def test_a_job_this_window_stopped_is_not_announced_when_it_ends(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """S2: the window acted on it, so its end is not news."""
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    window = window_for(host)
    window.select(jobs[0].id)
    monkeypatch.setattr(window._source().__class__, "stop", lambda self, item: "Stopping it.")
    window._stop()
    queue.update(jobs[0].id, state="stopped")
    window.refresh()
    assert host.quiet == []


def test_a_job_whose_app_is_still_running_is_left_to_that_app(
    window_for: Any, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A live runner reports its own completion."""
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path, runner_pid=os.getpid() + 1)
    window = window_for(host)
    monkeypatch.setattr(progress_window, "process_running", lambda pid: True)
    monkeypatch.setattr(window, "IsActive", lambda: False)
    queue.update(jobs[0].id, state=DONE)
    window.refresh()
    assert host.quiet == []


def test_hiding_returns_to_the_window_that_was_in_front(window_for: Any, tmp_path: Path) -> None:
    """S12."""
    host = _Host(tmp_path)
    window = window_for(host)
    other = wx.Frame(None, title="Other")
    try:
        other.Show()
        raised: list[bool] = []
        other.Raise = lambda: raised.append(True)  # type: ignore[method-assign]
        window.return_to = other
        window.minimize_to_status_bar()
        assert raised == [True]
    finally:
        other.Destroy()


def test_hide_is_the_button_where_there_is_no_cell(window_for: Any, tmp_path: Path) -> None:
    """S5: QUILL Transcribe has no status bar to minimize to."""
    host = _Host(tmp_path)
    host.has_progress_cell = False  # type: ignore[attr-defined]
    window = window_for(host)
    assert window.minimize_button.GetLabel() == "H&ide"


def test_the_gauge_has_a_visible_label(window_for: Any, tmp_path: Path) -> None:
    """S3: a gauge's name is not read on wxMSW."""
    window = window_for(_Host(tmp_path))
    siblings = list(window.panel.GetChildren())
    before = siblings[siblings.index(window.gauge) - 1]
    assert isinstance(before, wx.StaticText)
    assert before.GetLabel() == "Selected job's progress:"


def test_work_starting_with_no_window_in_front_says_a_sentence_instead(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_session_app: Any
) -> None:
    host = _Host(tmp_path)
    _queue, jobs = _jobs(tmp_path)
    opened: list[Any] = []
    monkeypatch.setattr(commands, "open_progress_window", lambda *a, **k: opened.append(a))
    monkeypatch.setattr(wx, "GetActiveWindow", lambda: None)
    commands._open_safely(host, jobs[0].id)
    assert opened == []
    assert host.quiet == [
        "Transcribing Episode 212, 42%, 6 minutes left. Progress: Ctrl+Shift+PageUp."
    ]


def test_a_focused_cell_holds_still_until_the_work_really_moves(tmp_path: Path) -> None:
    """S1: a new step, a new state or another ten percent; not every percent."""
    host = _Host(tmp_path)
    queue, jobs = _jobs(tmp_path)
    first = commands.held_text(host, focused=True)
    queue.set_progress(
        jobs[0].id,
        WorkProgress(step="transcribing", percent=44.0, remaining_seconds=300.0).to_mapping(),
    )
    commands._CACHE.clear()
    assert commands.held_text(host, focused=True) == first
    assert commands.held_text(host, focused=False) != first  # off it, it is live
    queue.set_progress(
        jobs[0].id,
        WorkProgress(step="transcribing", percent=51.0, remaining_seconds=240.0).to_mapping(),
    )
    commands._CACHE.clear()
    assert "51%" in commands.held_text(host, focused=True)


def test_lite_moves_focus_off_the_progress_cell_before_hiding_it() -> None:
    """S13: the neighbour, not wherever Windows chooses."""
    from quill.apps.lite_status_cells import CELLS, step_off_before_hiding

    class Button:
        def __init__(self, focused: bool = False) -> None:
            self.focused = focused

        def HasFocus(self) -> bool:  # noqa: N802 - wx's name
            return self.focused

        def IsShown(self) -> bool:  # noqa: N802 - wx's name
            return True

        def SetFocus(self) -> None:  # noqa: N802 - wx's name
            self.focused = True

    buttons = {cell.key: Button() for cell in CELLS}
    buttons["progress"].focused = True
    step_off_before_hiding(buttons, "progress")
    others = [key for key, button in buttons.items() if button.focused and key != "progress"]
    assert len(others) == 1
    keys = [cell.key for cell in CELLS]
    assert abs(keys.index(others[0]) - keys.index("progress")) == 1


def test_background_tasks_does_not_count_quills_own_transcription_twice(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """N7: a job this process runs is one of its background tasks already."""
    from quill.ui.main_frame_progress_status import ProgressStatusCellMixin

    class Base:
        _background_task_count = 1

        def _statusbar_text_for_item(self, item: str) -> str:
            return "1 active"

    class Frame(ProgressStatusCellMixin, Base):
        pass

    here = SimpleNamespace(state="running", pid=os.getpid())
    there = SimpleNamespace(state="running", pid=os.getpid() + 1)
    monkeypatch.setattr(commands, "items_for", lambda host: [here])
    assert Frame()._statusbar_text_for_item("background_tasks") == "1 active"
    monkeypatch.setattr(commands, "items_for", lambda host: [here, there])
    assert Frame()._statusbar_text_for_item("background_tasks") == "2 active"
