"""Batch, Failed recognition jobs: opens, lists, retries, removes and closes (#5103).

The durable queue kept failed jobs (``failed_jobs()``) with nowhere to see them.
A stand-in Scan window and a real queue in a temporary folder, with a fixed
clock; every modal answer is a function that works the real dialog.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("wx")

from quill.apps import scan_failed_jobs
from quill.io.scanning.document import ScanPage
from quill.io.scanning.recognition_jobs import MAX_ATTEMPTS, RecognitionJobQueue

WHEN = datetime(2026, 12, 22, 15, 4, tzinfo=timezone(timedelta(hours=-5)))


@pytest.fixture
def queue(tmp_path):
    made = RecognitionJobQueue(tmp_path / "jobs.sqlite3", clock=lambda: WHEN)
    try:
        yield made
    finally:
        made.close()


def fail_for_good(queue, page_id, reason):
    queue.add("current-session", page_id, {})
    for _attempt in range(MAX_ATTEMPTS):
        job = queue.claim()
        queue.fail(job.id, reason)


@pytest.fixture
def host(wx_session_app, queue, tmp_path):
    import wx

    class Host(scan_failed_jobs.ScanFailedJobs, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.pages = [ScanPage(Path(tmp_path / f"{n}.png")) for n in (1, 2, 3)]
            self.recognition_jobs = queue
            self.options = SimpleNamespace(background_read=True)
            self.said = []

        def say(self, message):
            self.said.append(message)

    made = Host()
    try:
        yield made
    finally:
        made.Destroy()


def opened(monkeypatch, *steps):
    """Run *steps* inside the shown window; record what each saw."""
    import wx

    seen = SimpleNamespace(titles=[], rows=[], focus=[])

    def show(dialog, title):
        seen.titles.append((title, dialog.GetTitle()))
        refocus = []
        monkeypatch.setattr(dialog.list, "SetFocus", lambda: refocus.append("list"))
        for step in steps:
            step(dialog)
            seen.rows.append(rows(dialog))
            seen.focus.append(list(refocus))
            refocus.clear()
        return wx.ID_CLOSE

    monkeypatch.setattr(scan_failed_jobs, "show_modal_dialog", show)
    # The outcome waits SAY_DELAY_MS after focus returns; run it at once here.
    delays = seen.delays = []

    def call_later(milliseconds, function, *args):
        delays.append(milliseconds)
        function(*args)

    monkeypatch.setattr(scan_failed_jobs.wx, "CallLater", call_later)
    return seen


def rows(dialog):
    listed = dialog.list
    return [
        tuple(listed.GetItem(row, column).GetText() for column in range(listed.GetColumnCount()))
        for row in range(listed.GetItemCount())
    ]


def press(button):
    import wx

    event = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def select(dialog, row):
    import wx

    dialog.list.SetItemState(row, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)


def test_it_is_in_the_batch_menu_rows():
    keys = [
        key for key, _label, _action in scan_failed_jobs.ScanFailedJobs().failed_jobs_commands()
    ]
    assert keys == ["failed_jobs"]


def test_it_opens_and_lists_each_job_with_its_page_time_and_reason(host, queue, monkeypatch):
    host.pages[1].problem = "Reading failed. Check the image."
    fail_for_good(queue, host.pages[1].page_id, "Reading failed. Check the image.")
    fail_for_good(queue, "a-page-from-another-day", "The model is not installed.")
    seen = opened(monkeypatch, lambda dialog: None)
    host.show_failed_jobs()
    assert seen.titles == [("Failed recognition jobs", "Failed recognition jobs")]
    assert seen.rows[0] == [
        ("Page 2", "December 22, 2026 at 3:04 PM", "Reading failed. Check the image."),
        ("Not in this session", "December 22, 2026 at 3:04 PM", "The model is not installed."),
    ]
    assert host.said == [], "opening says nothing: the reader reads the title and the list"


def test_an_empty_list_says_no_failed_jobs(host, monkeypatch):
    seen = opened(
        monkeypatch,
        lambda dialog: press(dialog.retry_button),
        lambda dialog: press(dialog.remove_button),
    )
    host.show_failed_jobs()
    assert seen.rows[0] == [("No failed jobs", "", "")]
    assert host.said == [
        "There are no failed jobs to retry.",
        "There are no failed jobs to remove.",
    ]
    assert seen.focus == [["list"], ["list"]]
    assert seen.delays == [scan_failed_jobs.SAY_DELAY_MS] * 2


def test_retry_queues_the_page_again_and_focus_stays_on_the_list(host, queue, monkeypatch):
    page = host.pages[2]
    page.problem = "Reading failed."
    fail_for_good(queue, page.page_id, "Reading failed.")

    def retry(dialog):
        select(dialog, 0)
        press(dialog.retry_button)

    seen = opened(monkeypatch, retry)
    host.show_failed_jobs()
    assert host.said == ["Page 3 is waiting to be read again. It will be read while Scan is idle."]
    assert seen.delays == [scan_failed_jobs.SAY_DELAY_MS], "said after focus speech"
    assert seen.focus[0] == ["list"]
    assert seen.rows[0] == [("No failed jobs", "", "")]
    assert page.problem == "", "the page is waiting again"
    assert queue.failed_jobs() == () and queue.waiting() == 1
    job = queue.claim()
    assert job.page_id == page.page_id and job.attempts == 1, "three fresh tries"


def test_retry_with_background_reading_off_says_how_to_read_it(host, queue, monkeypatch):
    host.options.background_read = False
    fail_for_good(queue, host.pages[0].page_id, "Reading failed.")
    opened(monkeypatch, lambda dialog: press(dialog.retry_button))
    host.show_failed_jobs()
    assert host.said[0].startswith("Page 1 is waiting to be read again. Choose Batch, Read all")


def test_a_page_not_in_this_session_cannot_be_retried_and_says_so(host, queue, monkeypatch):
    fail_for_good(queue, "gone", "Reading failed.")
    seen = opened(monkeypatch, lambda dialog: press(dialog.retry_button))
    host.show_failed_jobs()
    assert host.said == [
        "That page is not in this session, so Scan cannot read it again. "
        "Remove takes the job off the list."
    ]
    assert len(queue.failed_jobs()) == 1 and seen.focus[0] == ["list"]


def test_remove_forgets_the_job_keeps_the_page_and_focus(host, queue, monkeypatch):
    fail_for_good(queue, host.pages[0].page_id, "First reason.")
    fail_for_good(queue, host.pages[1].page_id, "Second reason.")

    def remove_first(dialog):
        select(dialog, 0)
        press(dialog.remove_button)

    seen = opened(monkeypatch, remove_first, remove_first)
    host.show_failed_jobs()
    assert seen.rows[0] == [("Page 2", "December 22, 2026 at 3:04 PM", "Second reason.")]
    assert seen.rows[1] == [("No failed jobs", "", "")]
    assert host.said == [
        "Removed the failed job. Page 1 is kept.",
        "Removed the failed job. Page 2 is kept.",
    ]
    assert seen.focus == [["list"], ["list"]]
    assert len(host.pages) == 3 and queue.failed_jobs() == ()


class Key:
    """A list key event: only the code and Skip are read."""

    def __init__(self, code):
        self.code, self.skipped = code, False

    def GetKeyCode(self):  # noqa: N802 - the wx name
        return self.code

    def Skip(self):  # noqa: N802 - the wx name
        self.skipped = True


def test_delete_on_the_list_removes_the_job_and_other_keys_pass(host, queue, monkeypatch):
    import wx

    fail_for_good(queue, host.pages[0].page_id, "Reading failed.")
    passed = []

    def keys(dialog):
        down = Key(wx.WXK_DOWN)
        dialog.on_list_key(down)
        passed.append(down.skipped)
        delete = Key(wx.WXK_DELETE)
        dialog.on_list_key(delete)
        passed.append(delete.skipped)

    seen = opened(monkeypatch, keys)
    host.show_failed_jobs()
    assert passed == [True, False], "arrows move as usual; Delete is taken"
    assert host.said == ["Removed the failed job. Page 1 is kept."]
    assert queue.failed_jobs() == () and seen.focus[0] == ["list"]


def test_enter_on_a_row_retries_it(host, queue, monkeypatch):
    fail_for_good(queue, host.pages[1].page_id, "Reading failed.")
    seen = opened(monkeypatch, lambda dialog: dialog.on_activated(None))
    host.show_failed_jobs()
    assert host.said[0].startswith("Page 2 is waiting to be read again.")
    assert queue.failed_jobs() == () and queue.waiting() == 1
    assert seen.focus[0] == ["list"]


def test_close_ends_the_window_and_escape_is_close(host, monkeypatch):
    import wx

    ended = []

    def close(dialog):
        assert dialog.GetEscapeId() == wx.ID_CLOSE
        assert dialog.close_button.GetLabel() == "Close"
        monkeypatch.setattr(dialog, "EndModal", ended.append)
        press(dialog.close_button)

    opened(monkeypatch, close)
    host.show_failed_jobs()
    assert ended == [wx.ID_CANCEL]


def test_every_control_is_named_helped_and_keyed_once(host, monkeypatch):
    import wx

    from quill.ui.app_context_help import ensure_help_provider

    ensure_help_provider()  # SetHelpText keeps nothing without one, as at activation

    def check(dialog):
        assert dialog.list.GetName() == "Failed jobs" and dialog.list.GetHelpText()
        labels = [dialog.retry_button.GetLabel(), dialog.remove_button.GetLabel()]
        assert labels == ["&Retry", "Re&move"]
        for button in (dialog.retry_button, dialog.remove_button, dialog.close_button):
            assert button.GetHelpText()
        texts = [c.GetLabel() for c in dialog.GetChildren()[0].GetChildren()]
        keys = [text[text.index("&") + 1].lower() for text in texts if "&" in text]
        assert sorted(keys) == ["j", "m", "r"]
        assert "Delete also removes it." in dialog.list.GetHelpText()
        assert "Enter" in dialog.list.GetHelpText()
        assert isinstance(dialog.list, wx.ListCtrl)

    opened(monkeypatch, check)
    host.show_failed_jobs()


def test_without_a_queue_it_says_why_and_opens_nothing(host, monkeypatch):
    host.recognition_jobs = None
    seen = opened(monkeypatch)
    host.show_failed_jobs()
    assert seen.titles == [] and host.said == [scan_failed_jobs.UNAVAILABLE]


def test_a_failed_job_keeps_when_and_why_and_an_older_queue_is_upgraded(tmp_path):
    import sqlite3

    database = tmp_path / "old.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute(
        "CREATE TABLE recognition_jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "document_id TEXT NOT NULL, page_id TEXT NOT NULL, options TEXT NOT NULL, "
        "priority INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, "
        "state TEXT NOT NULL, error TEXT NOT NULL DEFAULT '')"
    )
    connection.execute(
        "INSERT INTO recognition_jobs(document_id, page_id, options, priority, attempts, "
        "state, error) VALUES ('d', 'old', '{}', 5, 3, 'failed', 'Old reason.')"
    )
    connection.commit()
    connection.close()
    queue = RecognitionJobQueue(database, clock=lambda: WHEN)
    try:
        [old] = queue.failed_jobs()
        assert (old.error, old.failed_at) == ("Old reason.", "")
        assert scan_failed_jobs.when_failed(old.failed_at) == "Not recorded"
        fail_for_good(queue, "new", "New reason.")
        assert queue.failed_jobs()[1].failed_at == "2026-12-22T15:04:00-05:00"
        assert queue.remove(old.id) and not queue.remove(old.id)
    finally:
        queue.close()
