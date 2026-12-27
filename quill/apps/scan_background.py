"""Work while you are elsewhere, and say more when you pause (qs.md Part 6, items 13, 14).

**Read waiting pages in the background** (Scanning options, off by default):
while Scan is idle, pages that have never been read are read, one at a time,
quietly; one sentence says how many when the queue is done, held until you are
back in Scan if you are not. Escape stops it like any reading. Only reading: a
description sends a picture to an AI, and Scan never does that without asking.

**Say a page's summary and description when I pause on it** (off by default):
the page list's row is read by the screen reader as you arrow; after a short
pause on one, Scan adds what the row does not say -- the summary made when the
page was read and the description made when it was described. Each is made
once, kept with the page and saved with the session, so nothing is redone.
"""

import logging
import sqlite3

import wx

from quill.io.scanning import scan_paths
from quill.io.scanning.recognition_jobs import RecognitionJobQueue

#: How often idle Scan looks for waiting pages, in milliseconds.
IDLE_EVERY = 4_000
#: How long to rest on a page before its summary and description are said.
PAUSE = 900
_log = logging.getLogger(__name__)


def pause_sentence(page, row_items):
    """What a pause on *page* adds to its row, or ""."""
    parts = []
    if page.summary and "summary" not in row_items:
        parts.append(page.summary)
    if page.description:
        parts.append(f"Description, which may be wrong: {page.description}")
    return " ".join(parts)


class ScanBackground:
    def start_background(self):
        self.idle_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.read_when_idle(), self.idle_timer)
        self.pause_call = None
        self.page_list.Bind(wx.EVT_LISTBOX, self.paused_on_page)
        self.recognition_jobs = None
        self.background_job = None

    def start_background_queue(self):
        """Open the optional durable queue after the first window is ready."""
        try:
            self.recognition_jobs = RecognitionJobQueue(
                scan_paths.recovery_root().parent / "recognition-jobs.sqlite3"
            )
        except (OSError, sqlite3.Error):
            self.recognition_jobs = None
            _log.exception("Could not open the durable Scan recognition queue.")
            self.say(
                "Background recognition recovery is unavailable. Reading can still be "
                "started manually from the Batch menu."
            )
        finally:
            if not getattr(self, "closed", False):
                self.idle_timer.Start(IDLE_EVERY)

    def read_when_idle(self):
        if not self.options.background_read or self.busy or getattr(self, "closed", False):
            return
        queue = getattr(self, "recognition_jobs", None)
        if queue is None:
            if any(not page.attempted and not page.problem for page in self.pages):
                self.batch_ocr(False, quiet=True)
            return
        if getattr(self, "background_job", None) is not None:
            return
        for page in self.pages:
            if not page.attempted and not page.problem:
                queue.add(
                    "current-session",
                    page.page_id,
                    {"engine": self.ocr.engine, "language": self.ocr.language},
                )
        job = queue.claim()
        while job is not None:
            page = next((item for item in self.pages if item.page_id == job.page_id), None)
            # A page with a problem is still read while its job has attempts left:
            # the queue re-offers a failed reading up to MAX_ATTEMPTS times, and
            # only then keeps it, for Batch, Failed recognition jobs.
            if page is None or page.attempted:
                queue.finish(job.id)
                job = queue.claim()
                continue
            self.background_job = (job, page)
            self.recognize_page(page)
            return

    def finish_background_job(self):
        current = getattr(self, "background_job", None)
        queue = getattr(self, "recognition_jobs", None)
        if current is None or queue is None:
            return
        job, page = current
        self.background_job = None
        if page.attempted and not page.problem:
            queue.finish(job.id)
        else:
            queue.fail(job.id, page.problem or "Recognition was cancelled before completion.")

    def close_background_jobs(self):
        current = getattr(self, "background_job", None)
        queue = getattr(self, "recognition_jobs", None)
        if current is not None and queue is not None:
            # A running job becomes queued for recovery when Scan starts again.
            queue.release(current[0].id, "Scan closed before recognition completed.")
            self.background_job = None
        if queue is not None:
            queue.close()
            self.recognition_jobs = None

    def paused_on_page(self, event):
        event.Skip()
        if self.pause_call is not None:
            self.pause_call.Stop()
            self.pause_call = None
        if not self.options.pause_speak:
            return
        index = self.page_list.GetSelection()
        if 0 <= index < len(self.pages):
            self.pause_call = wx.CallLater(PAUSE, self.say_pause, self.pages[index])

    def say_pause(self, page):
        self.pause_call = None
        index = self.page_list.GetSelection()
        still = 0 <= index < len(self.pages) and self.pages[index] is page
        if not still or not self.page_list.HasFocus():
            return
        sentence = pause_sentence(page, self.page_label_items())
        if sentence:
            self._announce(sentence)
