"""Find in Saved Conversations: search every saved AI conversation (#2535).

Opened from **Find in Saved Conversations...** in the AI Conversation window
both editors share. The search itself -- every branch, all the words, sentence
results -- is the wx-free :mod:`quill.core.ai.session_search`; this is the
window.

**Top to bottom:** Find what, where focus starts; Results, one sentence a row
("Build, yesterday 10:42, AI: ...the database migration ran..."); Find, Open,
Close.

**The search runs in the background.** Enter in the box (or Find) starts it and
says how many conversations there are to read; while it runs it says how far it
has got every ten seconds, and Escape (or the same button, now Stop) stops it
and keeps what was found. When it ends, the count is announced once -- it is a
background result, which a screen reader does not say -- and focus moves to the
first result when there is one.

**Enter on a result opens that conversation on that message**, on the branch
the message is on.

**The last search is kept for ten minutes.** Close this window to read a
result, come back, and the same words and results are here; after ten minutes
the window opens empty rather than showing old results as if they were new.

Nothing is sent anywhere: the conversations are files on this computer.

Every control has its F1 sentence at construction; Close has no access key.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import wx

from quill.core.ai import session_search as search
from quill.core.ai import sessions as store
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import (
    apply_listbox_activation,
    apply_modal_ids,
    bind_close_button,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

__all__ = ["TITLE", "FindConversationsDialog", "cache_for", "find_in_saved_conversations"]

TITLE = "Find in Saved Conversations"
_NO_RESULTS = "No results yet."
_NO_MATCHES = "No matches."

#: The last search in each store, kept across windows for the ten minutes.
_CACHES: dict[str, search.ResultCache] = {}


def cache_for(directory: Path) -> search.ResultCache:
    """The kept search for the saved conversations in *directory*."""
    return _CACHES.setdefault(str(Path(directory)).casefold(), search.ResultCache())


def _in_background(work: Callable[[], Any], done: Callable[[Any], None]) -> None:
    """Run *work* on the shared worker; *done* gets its result on the UI thread."""
    from quill.ui.hosted_ai_service_support import _call_after, _submit

    _submit(
        "quill-ai-find-conversations",
        lambda **_kwargs: work(),
        on_success=lambda _name, result: _call_after(done, result),
        on_failure=lambda _name, _error: _call_after(done, None),
    )


class FindConversationsDialog(wx.Dialog):
    """Search the saved conversations in *directory*."""

    def __init__(
        self,
        parent: wx.Window | None,
        directory: Path,
        announce: Callable[[str], None],
        cache: search.ResultCache,
        *,
        run: Callable[[Callable[[], Any], Callable[[Any], None]], None] = _in_background,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self._directory = Path(directory)
        self._announce = announce
        self._cache = cache
        self._run = run
        self._clock = clock
        self._hits: list[search.SearchHit] = []
        #: Set to stop the search on its way; None when none is running.
        self._stop: threading.Event | None = None
        self._asked_from: Any = None
        self._progress = (0, 0)
        #: ``(session, index)``: the conversation to open and the message to land on.
        self.chosen: tuple[store.WritingSession, int] | None = None

        sizer = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(self, label="Find &what")
        self.query = wx.TextCtrl(self, style=wx.TE_PROCESS_ENTER)
        set_accessible_name(self.query, "Find what")
        self.query.SetHelpText(
            "Type the words you remember and press Enter. A message matches when it "
            "has every word, in any order; put words in double quotes to find them "
            "together. Every saved conversation is searched, on every branch."
        )
        sizer.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        sizer.Add(self.query, 0, wx.EXPAND | wx.ALL, 8)

        list_label = wx.StaticText(self, label="&Results")
        self.results = wx.ListBox(self, style=wx.LB_SINGLE)
        set_accessible_name(self.results, "Results")
        self.results.SetHelpText(
            "The messages that matched, newest conversation first: the conversation, "
            "when the message was said, who said it, and the words around the match. "
            "Press Enter to open that conversation on that message."
        )
        self.results.SetMinSize(dip_size(self.results, 600, 200))
        sizer.Add(list_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        sizer.Add(self.results, 1, wx.EXPAND | wx.ALL, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._find = wx.Button(self, label="&Find")
        self._find.SetHelpText(
            "Searches every saved conversation for the words in the box. While a "
            "search is running this button is Stop, and Escape stops it too; what "
            "was found so far is kept."
        )
        self._open = wx.Button(self, label="&Open")
        self._open.SetHelpText(
            "Opens the conversation the chosen result is in, on the message that "
            "matched, so you can read it and carry on from there."
        )
        close = wx.Button(self, wx.ID_CANCEL, label="Close")
        close.SetHelpText(
            "Closes this window. The results are kept for ten minutes, so you can "
            "come back to them."
        )
        for button in (self._find, self._open):
            buttons.Add(button, 0, wx.RIGHT, 8)
        buttons.AddStretchSpacer(1)
        buttons.Add(close, 0)
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(sizer)

        self.query.Bind(wx.EVT_TEXT_ENTER, lambda _e: self.find())
        self._find.Bind(wx.EVT_BUTTON, lambda _e: self.find_or_stop())
        self._open.Bind(wx.EVT_BUTTON, lambda _e: self.open_current())
        apply_listbox_activation(self.results, lambda _e: self.open_current())
        bind_close_button(self, close, modeless=False)
        apply_modal_ids(self, escape_id=wx.ID_CANCEL)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _e: self.say_progress(), self._timer)

        self.SetInitialSize(dip_size(self, 700, 460))
        kept = cache.recall(self._clock())
        if kept is not None:
            self.query.SetValue(kept.query)
            self._show(kept)
            (self.results if kept.hits else self.query).SetFocus()
        else:
            self._show(None)
            self.query.SetFocus()

    # -- state ------------------------------------------------------------------ #

    @property
    def searching(self) -> bool:
        return self._stop is not None

    def _show(self, result: search.SearchResult | None) -> None:
        self._hits = list(result.hits) if result is not None else []
        rows = [search.hit_sentence(hit) for hit in self._hits]
        self.results.Set(rows or [_NO_MATCHES if result is not None else _NO_RESULTS])
        self.results.SetSelection(0)

    def _on_key(self, event: wx.KeyEvent) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers() and self.searching:
            self.stop()
            return  # consumed: Escape stopped the search, it does not also close
        event.Skip()

    def _on_close(self, event: wx.CloseEvent) -> None:
        self._end_search()
        event.Skip()

    def _end_search(self) -> None:
        if self._stop is not None:
            self._stop.set()
            self._stop = None
        if self._timer.IsRunning():
            self._timer.Stop()

    # -- searching ---------------------------------------------------------------- #

    def find_or_stop(self) -> None:
        if self.searching:
            self.stop()
        else:
            self.find()

    def find(self) -> None:
        if self.searching:
            return
        query = self.query.GetValue().strip()
        if not search.query_terms(query):
            self._announce("Type the words to find first.")
            return
        try:
            total = sum(1 for _path in self._directory.glob("*.json"))
        except OSError:
            total = 0
        stop = threading.Event()
        self._stop = stop
        # Where focus was when the search began: it is only moved from there.
        self._asked_from = wx.Window.FindFocus()
        self._progress = (0, total)
        self._find.SetLabel("&Stop")
        self._announce(search.progress_sentence(0, total))
        self._timer.Start(search.PROGRESS_SECONDS * 1000)
        directory = self._directory

        def note(done: int, of: int) -> None:
            if self._stop is stop:
                self._progress = (done, of)  # one tuple assignment: safe to read anywhere

        def work() -> search.SearchResult:
            return search.search_sessions(
                directory, query, should_stop=stop.is_set, on_progress=note
            )

        self._run(work, lambda result: self._finished(stop, query, result))

    def say_progress(self) -> None:
        """Every ten seconds while a search runs: how far it has got."""
        if self.searching:
            self._announce(search.progress_sentence(*self._progress))

    def stop(self) -> None:
        """Stop the search on its way. What it found is shown when it returns."""
        if self._stop is not None:
            self._stop.set()

    def _finished(self, stop: threading.Event, query: str, result: Any) -> None:
        if not self or self._stop is not stop:
            return  # the window closed, or this is not the search in front
        self._stop = None
        self._timer.Stop()
        self._find.SetLabel("&Find")
        if result is None:
            self._announce("The saved conversations could not be searched.")
            return
        self._show(result)
        if not result.stopped:
            self._cache.keep(result, self._clock())
        # A background result: the one thing here a screen reader does not say.
        self._announce(search.result_sentence(result))
        # To the first result -- unless the person has moved on or is typing new
        # words: focus pulled from under them would make their next Enter open row 1.
        focus = wx.Window.FindFocus()
        still_there = focus is None or focus in (self._asked_from, self._find)
        if result.hits and still_there and self.query.GetValue().strip() == query:
            self.results.SetFocus()

    # -- opening ------------------------------------------------------------------ #

    def open_current(self) -> None:
        index = self.results.GetSelection()
        if not 0 <= index < len(self._hits):
            self._announce("There is no result to open.")  # not a dead key
            return
        hit = self._hits[index]
        try:
            session = store.load_session(hit.session_id, directory=self._directory)
        except (ValueError, OSError):
            session = None
        opened = search.open_on_branch(session, hit.turn_id) if session is not None else None
        if opened is None:
            self._announce("That conversation is no longer saved. Nothing was opened.")
            return
        self.chosen = opened
        self._end_search()
        self.EndModal(wx.ID_OK)


def find_in_saved_conversations(
    parent: wx.Window | None,
    directory: Path,
    announce: Callable[[str], None],
    cache: search.ResultCache,
) -> tuple[store.WritingSession, int] | None:
    """Show the window; the conversation and message to open, or ``None``."""
    dialog = FindConversationsDialog(parent, directory, announce, cache)
    try:
        show_modal_dialog(dialog, TITLE)
        return dialog.chosen
    finally:
        dialog._end_search()  # noqa: SLF001 - Close mid-search: stop the worker and the timer
        dialog.Destroy()
