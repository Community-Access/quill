"""Drive Radio's calendar and schedule commands with no feed, thread, wake or recorder."""

from __future__ import annotations

import threading
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import calendar_actions, recording_schedule
from quill.core.radio.ics import CalendarEvent
from quill.core.radio.recording_schedule import (
    RecordingScheduleEntry,
    RecordingScheduler,
    load_schedule,
    save_schedule,
)
from quill.ui import dialog_contract
from quill.ui.radio import calendar_dialog, calendar_wiring, schedule_marks, schedule_wake_ui
from quill.ui.radio.schedule_recording_dialog import ScheduleRecordingDialog


class _Choice:
    def Set(self, labels):
        self.labels = labels
        self.index = -1

    def GetSelection(self):
        return self.index

    def SetSelection(self, index):
        self.index = index

    def GetString(self, index):
        return self.labels[index]


def _event(day=10, channel=4, title="News"):
    start = datetime(2035, 6, day, 12, tzinfo=UTC)
    return CalendarEvent(
        uid=f"{day}-{channel}-{title}",
        start=start,
        end=start + timedelta(minutes=30),
        summary=title,
        categories=(f"ACB Media {channel}",),
    )


def _window():
    host = SimpleNamespace(
        _task_manager=Mock(),
        _announce=Mock(),
        _refresh_radio_wake_task=Mock(),
        _update_sleep_inhibitor=Mock(),
    )
    wx = SimpleNamespace(NOT_FOUND=-1, CallAfter=lambda fn, *args: fn(*args))
    window = calendar_dialog._CalendarWindow(host, wx)
    window.dialog = None
    window._streams = _Choice()
    window._date_choice = _Choice()
    window._list = _Choice()
    window._search = SimpleNamespace(GetValue=lambda: "News")
    window._summary = Mock()
    window._sync = Mock()
    return window


def _deliver(window, *events):
    submit = window._host._task_manager.submit
    submit.call_args.kwargs["on_success"]("calendar", (list(events), 0))


@pytest.mark.parametrize("community", [True, False])
def test_refresh_retains_current_filters_even_when_indices_and_counts_change(
    monkeypatch, community
):
    window = _window()
    monkeypatch.setattr(calendar_dialog, "_OPEN", window)
    window._refresh()
    _deliver(window, _event())
    if community:
        calendar_wiring.refresh_calendar(window._host)
    else:
        window._refresh()
    # Choose filters while the second fetch is pending.
    window._streams.SetSelection(1)
    window._on_stream()
    window._date_choice.SetSelection(1)
    window._on_date()
    window._on_query()
    _deliver(window, _event(9), _event(10, 2), _event(10, 4, "Music"), _event())
    assert window._rows == [_event()]
    assert window._streams.GetSelection() == 2
    assert window._date_choice.GetSelection() == 2
    assert window._query == "News"

    window._refresh()
    _deliver(window, _event(10, 2), _event(9, 2))
    assert window._streams.GetSelection() == 0
    assert window._date_choice.GetSelection() == 2
    assert window._rows == [_event(10, 2)]
    assert "every channel" in window._host._announce.call_args.args[0].lower()
    window._refresh()
    _deliver(window, _event(9, 2))
    assert window._date_choice.GetSelection() == 0
    assert "all dates" in window._host._announce.call_args.args[0].lower()


def _scheduler(tmp_path):
    scheduler = RecordingScheduler.__new__(RecordingScheduler)
    scheduler._data_dir = tmp_path
    scheduler._lock = threading.RLock()
    scheduler.entries = []
    return scheduler


def _record(window, event):
    window._rows = [event]
    window._list.SetSelection(0)
    window._invoke(SimpleNamespace(enabled=True, action_id=calendar_actions.RECORD))


def test_calendar_record_is_live_once_and_respects_disabled_jobs(monkeypatch, tmp_path):
    wx = pytest.importorskip("wx")

    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(dialog_contract, "show_message_box", Mock(return_value=wx.YES))
    window = _window()
    host = window._host
    scheduler = host._radio_scheduler = _scheduler(tmp_path)
    _record(window, _event())
    _record(window, _event())
    assert len(load_schedule(tmp_path)) == 1
    assert scheduler.entries == load_schedule(tmp_path)
    assert "already" in host._announce.call_args.args[0].lower()
    host._refresh_radio_wake_task.assert_called_once_with()
    host._update_sleep_inhibitor.assert_called_once_with()
    job = scheduler.entries[0]
    disabled = replace(job, run_at=job.run_at + ":00", duration_minutes=45, enabled=False)
    assert scheduler.update(disabled)
    _record(window, _event())
    assert "disabled" in host._announce.call_args.args[0].lower()
    assert load_schedule(tmp_path) == [disabled]
    _record(window, _event(11))
    _record(window, _event(10, 2))
    assert len(scheduler.entries) == 3
    assert scheduler.entries == load_schedule(tmp_path)
    monkeypatch.setattr(dialog_contract, "show_message_box", Mock(return_value=wx.NO))
    _record(window, _event(12))
    assert len(scheduler.entries) == 3
    assert host._refresh_radio_wake_task.call_count == 3


def _dialog(entries, callback):
    dialog = ScheduleRecordingDialog.__new__(ScheduleRecordingDialog)
    dialog._entries = list(entries)
    dialog._list = _Choice()
    dialog._list.SetSelection(0)
    dialog._announce = Mock()
    dialog._status = Mock()
    dialog._refresh_list = Mock()
    dialog._on_update = callback
    return dialog


def _job(key):
    return RecordingScheduleEntry(
        key, "News", "https://fixture.invalid/", "once", "2035-06-10T12:00"
    )


@pytest.mark.parametrize("edit", [False, True])
@pytest.mark.parametrize("write_error", [False, True])
def test_failed_change_is_reported_and_keeps_the_job_and_form(
    monkeypatch, tmp_path, edit, write_error
):
    job = _job("1")
    scheduler = _scheduler(tmp_path)
    if write_error:
        scheduler.add(job)
        monkeypatch.setattr(recording_schedule, "save_schedule", Mock(side_effect=OSError("full")))
    host = _window()._host
    dialog = _dialog([job], schedule_wake_ui.refreshing_after(host, scheduler.update))
    if edit:
        dialog._editing_id = job.id
        dialog._build_entry_from_form = Mock(return_value=replace(job, station_name="Edited"))
        dialog._on_add_click(None)
        assert dialog._editing_id == job.id
    else:
        schedule_marks.toggle_button(dialog)
    assert scheduler.entries == load_schedule(tmp_path) == ([job] if write_error else [])
    assert dialog._entries == [job]
    dialog._refresh_list.assert_not_called()
    dialog._announce.assert_called_once()
    said = dialog._announce.call_args.args[0]
    assert "could not" in said.lower()
    assert ("disk" if write_error else "reopen") in said.lower()
    dialog._status.SetLabel.assert_called_with(said)
    host._refresh_radio_wake_task.assert_not_called()


def test_partial_bulk_change_keeps_failed_marks_for_retry():
    jobs = [_job(str(index)) for index in range(3)]
    dialog = _dialog(jobs, Mock(side_effect=[OSError("full"), False, True]))
    marks = schedule_marks.marks_on(dialog)
    for job in jobs:
        marks.toggle(job.id)
    schedule_marks.toggle_button(dialog)
    assert [job.enabled for job in dialog._entries] == [True, True, False]
    assert [job.id in marks for job in jobs] == [True, True, False]
    assert "2 could not be changed" in dialog._announce.call_args.args[0]


def test_calendar_write_error_leaves_no_live_or_persisted_job(monkeypatch, tmp_path):
    wx = pytest.importorskip("wx")

    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(dialog_contract, "show_message_box", Mock(return_value=wx.YES))
    window = _window()
    scheduler = window._host._radio_scheduler = _scheduler(tmp_path)
    scheduler.entries = [_job("other")]
    save_schedule(tmp_path, scheduler.entries)
    monkeypatch.setattr(recording_schedule, "save_schedule", Mock(side_effect=OSError("full")))
    _record(window, _event())
    assert scheduler.entries == load_schedule(tmp_path) == [_job("other")]
    window._host._refresh_radio_wake_task.assert_not_called()
    assert "could not" in window._host._announce.call_args.args[0].lower()


def test_older_fetch_cannot_clear_current_choices():
    window = _window()
    window._refresh()
    stale = window._host._task_manager.submit.call_args.kwargs
    window._refresh()
    _deliver(window, _event())
    window._streams.SetSelection(1)
    window._on_stream()
    window._date_choice.SetSelection(1)
    window._on_date()
    stale["on_success"]("stale", ([_event(8, 3)], 0))
    stale["on_failure"]("stale", OSError("stale"))
    assert window._rows == [_event()]
    assert window._streams.GetSelection() == window._date_choice.GetSelection() == 1
    assert "stale" not in window._host._announce.call_args.args[0]


def test_unavailable_scheduler_cannot_claim_a_booking(monkeypatch, tmp_path):
    wx = pytest.importorskip("wx")
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(dialog_contract, "show_message_box", Mock(return_value=wx.YES))
    window = _window()
    window._host._radio_scheduler = None
    _record(window, _event())
    assert not load_schedule(tmp_path)
    assert "unavailable" in window._host._announce.call_args.args[0].lower()


def test_add_failure_does_not_clear_form_or_refresh_wake(monkeypatch, tmp_path):
    scheduler = _scheduler(tmp_path)
    host = _window()._host
    dialog = _dialog([], scheduler.update)
    dialog._on_add = schedule_wake_ui.refreshing_after(host, scheduler.add)
    dialog._editing_id = None
    dialog._build_entry_from_form = Mock(return_value=_job("new"))
    dialog._reset_form = Mock()
    monkeypatch.setattr(recording_schedule, "save_schedule", Mock(side_effect=OSError("full")))
    dialog._on_add_click(None)
    assert scheduler.entries == dialog._entries == []
    dialog._reset_form.assert_not_called()
    host._refresh_radio_wake_task.assert_not_called()
    assert "disk" in dialog._announce.call_args.args[0]
