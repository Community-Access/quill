"""Batch, Failed recognition jobs: the pages background reading gave up on (#5103).

Read waiting pages in the background keeps its work in a durable queue, and a
page that still cannot be read after three tries is kept there as a failed job.
This window lists each one: the page, when it gave up and why. **Retry** queues
the page again with a fresh three tries (and clears the page's problem, so it
is waiting again); **Remove** forgets the job and keeps the page; **Close** (or
Escape) leaves.

Only outcomes are said, through the window's announcement service: the screen
reader already reads the window's title, the list and the row in focus. Focus
stays on the list after Retry or Remove. An empty list holds one row that says
"No failed jobs", so there is always something to land on and hear.
"""

from __future__ import annotations

from datetime import datetime

import wx

from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog

TITLE = "Failed recognition jobs"
NONE_LEFT = "No failed jobs"
UNAVAILABLE = (
    "Background recognition recovery is unavailable, so no failed jobs are kept. "
    "Reading can still be started from the Batch menu."
)


def when_failed(stamp: str) -> str:
    """*stamp* (ISO 8601) as a reader says it; "Not recorded" for an older job."""
    try:
        moment = datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return "Not recorded"
    return f"{moment:%B} {moment.day}, {moment.year} at {moment:%H:%M}"


class FailedJobsDialog(wx.Dialog):
    """The failed jobs of *host*'s queue, with Retry, Remove and Close."""

    def __init__(self, host, queue):
        super().__init__(host, title=TITLE)
        self.host, self.queue = host, queue
        self.jobs = []
        panel = wx.Panel(self)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(
            wx.StaticText(
                panel,
                label=(
                    "Pages background reading could not read after three tries. Retry "
                    "queues a page again; Remove forgets the job and keeps the page."
                ),
            ),
            0,
            wx.EXPAND | wx.ALL,
            8,
        )
        # The label is made just before its list, so a screen reader names the list.
        layout.Add(wx.StaticText(panel, label="Failed &jobs"), 0, wx.LEFT | wx.RIGHT, 8)
        self.list = wx.ListCtrl(
            panel,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN,
            name="Failed jobs",
        )
        self.list.SetHelpText(
            "Each page background reading gave up on: the page, when it failed and why. "
            "Up and Down Arrow choose a job; Retry queues it again and Remove forgets it."
        )
        for column, (heading, width) in enumerate((
            ("Page", 140),
            ("When it failed", 200),
            ("Why", 360),
        )):
            self.list.InsertColumn(column, heading, width=self.FromDIP(width))
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.retry_button = wx.Button(panel, label="&Retry")
        self.retry_button.SetHelpText(
            "Queue the selected page to be read again, with three fresh tries. The page "
            "waits to be read; the job leaves this list."
        )
        self.remove_button = wx.Button(panel, label="Re&move")
        self.remove_button.SetHelpText(
            "Forget the selected failed job. The page and its picture are kept."
        )
        # Close carries no access key: Escape already closes the window.
        self.close_button = wx.Button(panel, wx.ID_CLOSE, label="Close")
        self.close_button.SetHelpText("Close this window. Nothing is changed.")
        for button in (self.retry_button, self.remove_button):
            buttons.Add(button, 0, wx.RIGHT, 8)
        buttons.AddStretchSpacer()
        buttons.Add(self.close_button, 0)
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(layout)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.SetSizerAndFit(outer)
        self.SetMinSize(self.FromDIP((720, 360)))

        self.retry_button.Bind(wx.EVT_BUTTON, lambda _event: self.retry())
        self.remove_button.Bind(wx.EVT_BUTTON, lambda _event: self.remove())
        bind_close_button(self, self.close_button, modeless=False)
        apply_modal_ids(self, cancel_id=wx.ID_CLOSE)
        self.fill()
        self.list.SetFocus()

    # -- the rows ------------------------------------------------------------- #

    def page_of(self, job):
        """(number, page) of *job*'s page in this session, or (0, None)."""
        for number, page in enumerate(self.host.pages, 1):
            if page.page_id == job.page_id:
                return number, page
        return 0, None

    def fill(self, select=0):
        self.jobs = list(self.queue.failed_jobs())
        self.list.DeleteAllItems()
        if not self.jobs:
            self.list.InsertItem(0, NONE_LEFT)
        for row, job in enumerate(self.jobs):
            number, _page = self.page_of(job)
            self.list.InsertItem(row, f"Page {number}" if number else "Not in this session")
            self.list.SetItem(row, 1, when_failed(job.failed_at))
            self.list.SetItem(row, 2, job.error or "No reason was recorded.")
        row = min(max(select, 0), self.list.GetItemCount() - 1)
        self.list.SetItemState(
            row,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
            wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED,
        )

    def selected(self):
        row = self.list.GetFirstSelected()
        return (row, self.jobs[row]) if 0 <= row < len(self.jobs) else (row, None)

    def done(self, message, row):
        """Show the list as it now is, keep focus on it, and say what happened."""
        self.fill(select=row)
        self.list.SetFocus()
        if not self.jobs:
            message = f"{message} {NONE_LEFT}."
        self.host.say(message)

    # -- the buttons ---------------------------------------------------------- #

    def retry(self):
        row, job = self.selected()
        if job is None:
            self.list.SetFocus()
            self.host.say(f"{NONE_LEFT}." if not self.jobs else "Choose a job first.")
            return
        number, page = self.page_of(job)
        if page is None:
            self.list.SetFocus()
            self.host.say(
                "That page is not in this session, so Scan cannot read it again. "
                "Remove takes the job off the list."
            )
            return
        if not self.queue.retry(job.id):
            self.done("That job had already left the queue.", row)
            return
        page.problem = ""  # waiting again, so the queue and Read all waiting pages take it
        if getattr(self.host.options, "background_read", False):
            how = "It will be read while Scan is idle."
        else:
            how = "Choose Batch, Read all waiting pages to read it now."
        self.done(f"Page {number} is waiting to be read again. {how}", row)

    def remove(self):
        row, job = self.selected()
        if job is None:
            self.list.SetFocus()
            self.host.say(f"{NONE_LEFT}." if not self.jobs else "Choose a job first.")
            return
        number, _page = self.page_of(job)
        self.queue.remove(job.id)
        what = f"Page {number}" if number else "The page"
        self.done(f"Job removed. {what} is kept.", row)


class ScanFailedJobs:
    """The Batch menu's Failed recognition jobs row."""

    def failed_jobs_commands(self):
        return [("failed_jobs", "Failed recognition jobs...", self.show_failed_jobs)]

    def show_failed_jobs(self):
        queue = getattr(self, "recognition_jobs", None)
        if queue is None:
            self.say(UNAVAILABLE)
            return
        dialog = FailedJobsDialog(self, queue)
        try:
            show_modal_dialog(dialog, TITLE)
        finally:
            dialog.Destroy()
