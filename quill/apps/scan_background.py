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

import wx

#: How often idle Scan looks for waiting pages, in milliseconds.
IDLE_EVERY = 4_000
#: How long to rest on a page before its summary and description are said.
PAUSE = 900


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
        self.idle_timer.Start(IDLE_EVERY)
        self.pause_call = None
        self.page_list.Bind(wx.EVT_LISTBOX, self.paused_on_page)

    def read_when_idle(self):
        if not self.options.background_read or self.busy or getattr(self, "closed", False):
            return
        if any(not p.attempted and not p.problem for p in self.pages):
            self.batch_ocr(False, quiet=True)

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
