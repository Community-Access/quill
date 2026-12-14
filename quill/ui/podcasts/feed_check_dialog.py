"""Feed Check: which of your podcasts are healthy, and which need something (R2).

Cast has always known this. ``core/podcasts/check_state.py`` records, per podcast,
when it was last read, how many checks have failed in a row and when it last carried
something new -- and it uses those facts to decide when to check and when to speak.
What it never did was let anybody **ask**.

That asymmetry is the whole reason this window exists. The notices are latched: a
failing feed says so once per run of failures, a quiet one once per silence. That is
right for an app that must not nag, and useless to somebody who heard something a
week ago and now wants to know what is going on. "Which of my sixty podcasts is
broken" had no answer at all except re-subscribing to each one and watching.

The report itself is ``core/podcasts/feed_health.py``, wx-free and tested, so what is
here is a window and nothing more. **Opening it checks nothing** -- no new network
code, and Retry is the refresh Cast already has.

Four decisions in the window worth naming:

* **Worst first**, which the report decides, not this. A list sorted by title is one
  you read all of; a list sorted by trouble is one you read the top of, and a
  screen-reader user pays for every row.
* **Every label is constructed before the control it names.** On wxMSW that ordering
  *is* the accessible name -- see ``quill/tools/check_control_labels.py`` for the
  class of bug this avoids.
* **A context menu, on the Applications key and Shift+F10 as well as the right
  click**, because on a list that is where a keyboard user looks for what a row can
  do.
* **Retry says what it found**, per feed, rather than only refreshing. A button that
  silently does the thing the app does in the background anyway is a button nobody
  can tell worked.

A failing row says **why**, in a plain sentence, and a feed that is not coming back
at its address -- removed, a domain gone, a web page where the feed was, an empty
feed -- offers **Find This Show's New Feed** (check.md bug 8): a search of the
podcast directories by the show's title, verified candidates, and Replace Feed,
which keeps everything the podcast already has.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.dpi import dip_size

__all__ = ["FeedCheckWindow", "feed_answered", "open_feed_check"]

_COLUMNS: tuple[tuple[str, int], ...] = (
    # Status second, not last. The row is read out column by column, and a
    # listener scanning for trouble should meet the verdict before three dates.
    ("Podcast", 240),
    ("Status", 260),
    ("Last checked", 130),
    ("Last new episode", 140),
    # qc.md 5e: "when will it look again?" is a row, not a guess.
    ("Schedule", 220),
    ("Next check", 130),
)


class FeedCheckWindow:
    """The report, as a list with four actions -- a peer window (qc.md Phase 4).

    Made once; asked for again it is raised and re-read from the live
    bookkeeping, keeping the row you were on. Escape returns to the opener.
    """

    TITLE = "Feed Check"
    MENU_TITLE = "Feed C&heck"

    def __init__(
        self,
        parent: Any,
        *,
        library: Any,
        announce: Callable[[str], None],
        retry: Callable[[str], None],
        safe_mode: bool = False,
        change_schedule: Callable[[str], bool] | None = None,
        find_new_feed: Callable[[str], None] | None = None,
    ) -> None:
        import wx

        self._wx = wx
        self._library = library
        self._announce = announce
        self._retry = retry
        self._safe_mode = safe_mode
        self._change_schedule = change_schedule
        self._find_new_feed = find_new_feed
        self._rows: list[Any] = []
        self._retrying: set[str] = set()
        self._retry_batch: set[str] = set()

        self.frame = wx.Frame(parent, title="Feed Check", size=dip_size(parent, 1000, 480))
        self.frame.SetMinSize(dip_size(self.frame, 720, 420))
        panel = wx.Panel(self.frame, style=wx.TAB_TRAVERSAL)
        root = wx.BoxSizer(wx.VERTICAL)

        # The summary is a StaticText that changes, which is exactly what a screen
        # reader does not announce -- so it is also spoken on open and after every
        # retry (GATE-12's cure, not GATE-13's violation).
        self._summary = wx.StaticText(panel, label="")
        root.Add(self._summary, 0, wx.EXPAND | wx.ALL, 10)

        # Label first, then the list. The ordering is the accessible name.
        list_label = wx.StaticText(panel, label="Your feeds, &worst first:")
        root.Add(list_label, 0, wx.LEFT | wx.RIGHT, 10)
        self._list = wx.ListCtrl(panel, style=wx.LC_REPORT | wx.BORDER_SIMPLE)
        self._list.SetHelpText(
            "Every podcast you follow, worst first: the ones failing to check, with "
            "the reason, then any whose feed is empty, any never checked, any that "
            "have gone quiet, and then the healthy ones. Nothing here has been "
            "unfollowed and nothing has stopped being checked -- Cast keeps trying a "
            "failing feed. Shift+F10 opens what you can do to a row."
        )
        for index, (heading, width) in enumerate(_COLUMNS):
            self._list.InsertColumn(index, heading, width=width)
        root.Add(self._list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._retry_btn = wx.Button(panel, label="&Retry")
        self._retry_btn.SetHelpText("Check the selected feed again, now.")
        self._retry_btn.Enable(False)
        self._retry_all_btn = wx.Button(panel, label="Retry All &Failed")
        self._retry_all_btn.SetHelpText(
            "Check every failing feed again. Feeds that have gone quiet are left "
            "alone -- a quiet feed is working perfectly, and retrying it would "
            "report nothing new."
        )
        self._copy_btn = wx.Button(panel, label="&Copy Feed Address")
        self._copy_btn.SetHelpText(
            "Put the selected podcast's feed address on the clipboard, so you can "
            "open it in a browser and see what the publisher is actually sending."
        )
        self._copy_btn.Enable(False)
        self._find_btn = wx.Button(panel, label="Find This Show's &New Feed...")
        self._find_btn.SetHelpText(
            "For a feed that is not coming back at its address -- removed by the "
            "host, a web address that no longer exists, a web page where the feed "
            "was, or an empty feed: look for where the show went, in the podcast "
            "directories' records, on the show's own website and by its name, and "
            "open Review Feed Repairs with what Cast found and why. Update keeps "
            "everything the podcast already has."
        )
        self._find_btn.Enable(False)
        # No access key on Close: Escape already serves it, and the letter it gives
        # up resolves a collision elsewhere (GATE-14's first rule).
        close_btn = wx.Button(panel, label="Close")
        close_btn.SetHelpText(
            "Closes Feed Check and returns to where you were, without changing "
            "which podcasts you follow."
        )
        from quill.ui.dialog_contract import bind_close_button

        bind_close_button(self.frame, close_btn, modeless=True)
        for button in (self._retry_btn, self._retry_all_btn, self._copy_btn, self._find_btn):
            buttons.Add(button, 0, wx.RIGHT, 6)
        buttons.AddStretchSpacer()
        buttons.Add(close_btn, 0)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)

        panel.SetSizer(root)

        self._list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_selected)
        self._list.Bind(wx.EVT_LIST_ITEM_DESELECTED, self._on_deselected)
        self._list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self._on_retry())
        # Both routes to the row menu. EVT_CONTEXT_MENU is the keyboard one.
        self._list.Bind(wx.EVT_CONTEXT_MENU, self._on_context_menu)
        self._list.Bind(wx.EVT_LIST_ITEM_RIGHT_CLICK, self._on_context_menu)
        self._retry_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_retry())
        self._retry_all_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_retry_all())
        self._copy_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_copy())
        self._find_btn.Bind(wx.EVT_BUTTON, lambda _e: self._on_find_new_feed())

        self.frame.CentreOnParent()
        self._reload()

    # -- the report -------------------------------------------------------- #

    def _reload(self, *, keep_index: int = -1) -> None:
        """Rebuild from live bookkeeping when opened or after a settings change."""
        from quill.core.podcasts import feed_health

        self._rows = feed_health.rows(self._library)
        self._list.DeleteAllItems()
        for index, row in enumerate(self._rows):
            self._list.InsertItem(index, row.title)
            self._set_columns(index, row)
        self._update_summary()
        if self._rows:
            wanted = keep_index if 0 <= keep_index < len(self._rows) else 0
            self._list.Select(wanted)
            self._list.Focus(wanted)

    def _set_columns(self, index: int, row: Any) -> None:
        self._list.SetItem(index, 1, row.status)
        self._list.SetItem(index, 2, row.checked_ago)
        self._list.SetItem(index, 3, row.published_ago)
        self._list.SetItem(index, 4, row.schedule)
        self._list.SetItem(index, 5, row.next_check)

    def _update_summary(self) -> str:
        from quill.core.podcasts import feed_health

        said = feed_health.summary(self._rows)
        self._summary.SetLabel(said)
        self._retry_all_btn.Enable(any(row.is_failing for row in self._rows))
        return said

    def before_hide(self) -> None:
        self._retrying.clear()
        self._retry_batch.clear()

    def _answered(self, show: Any) -> None:
        """Refresh only the answering show, preserving the selected podcast by ID."""
        from bisect import bisect_right

        from quill.core.podcasts import feed_health

        index = next((i for i, item in enumerate(self._rows) if item.show_id == show.id), None)
        if index is None:
            return
        selected = self._selected_row()
        row = feed_health.row_for(self._library, show)
        self._rows.pop(index)
        target = bisect_right(self._rows, feed_health.sort_key(row), key=feed_health.sort_key)
        self._rows.insert(target, row)
        if target == index:
            self._list.SetItem(index, 0, row.title)
        else:
            self._list.DeleteItem(index)
            self._list.InsertItem(target, row.title)
        self._set_columns(target, row)
        if target != index and selected is not None:
            wanted = target if selected.show_id == show.id else self._rows.index(selected)
            if self._list.GetFirstSelected() != wanted:
                self._list.Select(wanted)
                self._list.Focus(wanted)
        self._on_selected(None)
        summary = self._update_summary()
        if show.id in self._retrying:
            self._retrying.remove(show.id)
            self._announce(f"{row.title}. {row.status}")
        if show.id in self._retry_batch:
            self._retry_batch.remove(show.id)
            if not self._retry_batch:
                self._announce(summary)

    def _selected_row(self) -> Any:
        index = self._list.GetFirstSelected()
        return self._rows[index] if 0 <= index < len(self._rows) else None

    def _on_selected(self, _event: object) -> None:
        row = self._selected_row()
        # A local show has no feed, so neither Retry nor Copy means anything on it.
        # Disabled rather than silently doing nothing, so the row's own status line
        # ("Local files, no feed to check") and the buttons agree.
        usable = row is not None and not row.is_local
        self._retry_btn.Enable(usable)
        self._copy_btn.Enable(usable)
        self._find_btn.Enable(self._can_find(row))

    def _on_deselected(self, _event: object) -> None:
        self._retry_btn.Enable(False)
        self._copy_btn.Enable(False)
        self._find_btn.Enable(False)

    def _can_find(self, row: Any) -> bool:
        return bool(
            row is not None
            and row.worth_a_search
            and self._find_new_feed is not None
            and not self._safe_mode
        )

    def _on_find_new_feed(self) -> None:
        """Find This Show's New Feed on the selected row."""
        row = self._selected_row()
        if row is None or self._find_new_feed is None:
            return
        if self._safe_mode:
            self._announce("Finding podcasts is disabled in Safe Mode.")
            return
        if not row.worth_a_search:
            self._announce(
                f"{row.title}'s feed is not lost, so there is nothing to look for. "
                "Retry checks it again."
            )
            return
        self._find_new_feed(row.show_id)

    # -- the actions ------------------------------------------------------- #

    def _on_retry(self) -> None:
        row = self._selected_row()
        if row is None or row.is_local:
            return
        if self._safe_mode:
            self._announce("Checking a feed is disabled in Safe Mode.")
            return
        self._retrying.add(row.show_id)
        # Said before, not after: the refresh is asynchronous, so an announcement
        # afterwards would arrive before anything had happened and read as a result.
        self._announce(f"Checking {row.title}")
        self._retry(row.show_id)

    def _on_retry_all(self) -> None:
        """Retry every failing feed. Quiet feeds are deliberately left alone."""
        from quill.core.podcasts import feed_health

        if self._safe_mode:
            self._announce("Checking feeds is disabled in Safe Mode.")
            return
        failing = feed_health.failing_rows(self._rows)
        if not failing:
            self._announce("Nothing is failing, so there is nothing to retry.")
            return
        self._retry_batch = {row.show_id for row in failing}
        self._announce(
            f"Checking {len(failing)} failing feed{'' if len(failing) == 1 else 's'}. "
            "The list updates as each one answers."
        )
        for row in failing:
            self._retry(row.show_id)

    def _on_copy(self) -> None:
        """Copy the feed address, and say so.

        Announced because a clipboard write is the textbook thing a screen reader
        cannot report: nothing on screen changed, and the only way to find out
        whether it worked would be to paste it somewhere.
        """
        row = self._selected_row()
        if row is None or not row.feed_url:
            self._announce("That row has no feed address.")
            return
        clipboard = self._wx.TheClipboard
        if not clipboard.Open():
            self._announce("The clipboard could not be opened, so nothing was copied.")
            return
        try:
            clipboard.SetData(self._wx.TextDataObject(row.feed_url))
        finally:
            clipboard.Close()
        self._announce(f"Feed address for {row.title} copied")

    def _on_change_schedule(self) -> None:
        """Change Schedule... on the selected podcast (qc.md 5e)."""
        row = self._selected_row()
        if row is None or self._change_schedule is None:
            return
        if self._change_schedule(row.show_id):
            self._reload(keep_index=self._list.GetFirstSelected())

    def _on_context_menu(self, event: object) -> None:
        """The row's own menu, positioned on the list rather than at the pointer.

        On the list, because it has to appear in the same place whether it was
        opened with the Applications key, with Shift+F10 or with a right click --
        and here the first two are how it will usually be opened.
        """
        wx = self._wx
        row = self._selected_row()
        if row is None:
            return
        menu = wx.Menu()
        retry_id, copy_id, schedule_id = wx.NewIdRef(), wx.NewIdRef(), wx.NewIdRef()
        find_id = wx.NewIdRef()
        menu.Append(retry_id, "Chec&k Now")
        menu.Append(find_id, "Find This Show's &New Feed...")
        menu.Append(schedule_id, "Change Sc&hedule...")
        menu.Append(copy_id, "&Copy Feed Address")
        menu.Enable(retry_id, not row.is_local and not self._safe_mode)
        menu.Enable(find_id, self._can_find(row))
        menu.Enable(schedule_id, not row.is_local and self._change_schedule is not None)
        menu.Enable(copy_id, bool(row.feed_url))
        menu.Bind(wx.EVT_MENU, lambda _e: self._on_retry(), id=retry_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self._on_find_new_feed(), id=find_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self._on_change_schedule(), id=schedule_id)
        menu.Bind(wx.EVT_MENU, lambda _e: self._on_copy(), id=copy_id)
        try:
            self._list.PopupMenu(menu)
        finally:
            menu.Destroy()
        if hasattr(event, "Skip"):
            event.Skip(False)

    # -- showing it -------------------------------------------------------- #

    def focus_target(self) -> Any:
        # Focus on the thing this window is for, not on whatever control happens
        # to come first in it (qc.md 6b: eight windows landed on a filter or a
        # chooser).
        return self._list

    def refresh(self) -> None:
        """Raised again: re-read the bookkeeping, keeping the row you were on."""
        self._reload(keep_index=self._list.GetFirstSelected())

    def summary(self) -> str:
        return str(self._summary.GetLabel())


def feed_answered(host: Any, show: Any) -> None:
    """The refresh has updated live bookkeeping on the UI thread."""
    window = host.__dict__.get("_feed_check_window")
    if window is None or window._library is not host._podcast_library:
        return
    try:
        if window.frame.IsShown():
            window._answered(show)
    except RuntimeError:  # The peer was destroyed while the check ran.
        pass


def _change_schedule(host: Any, show_id: str) -> bool:
    from quill.ui.podcasts.schedule_dialog import change_schedule

    show = host._podcast_library.find_show(show_id)
    return bool(show is not None and change_schedule(host, show))


def _find_new_feed(host: Any, show_id: str) -> None:
    """Find This Show's New Feed: Feed Repair's search, then its review window.

    One search for the whole app (podcastfix.md item 8): the one that asks the
    directories' records, the show's own website and its podcast ID, not a
    title alone -- "The Daily Podcast" by title is the New York Times' show.
    """
    from quill.ui.podcasts.feed_repair_hooks import start_search
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    show = host._podcast_library.find_show(show_id)
    if show is None:
        return
    if getattr(host, "_safe_mode", False):
        host._announce("Finding podcasts is disabled in Safe Mode.")
        return

    def _done(findings: Any) -> None:
        if findings is None:
            return
        window = getattr(host, "_feed_check_window", None)
        if window is not None:
            try:
                window.refresh()
            except RuntimeError:  # the window was closed while the search ran
                pass
        open_feed_repairs(host)

    if start_search(host, show, on_done=_done):
        # Said before, not after: the search reads several directories and feeds.
        host._announce(f"Looking for where {show.title} went...")
    else:
        host._announce(f"Cast is already looking for {show.title}.")


def open_feed_check(host: Any, *, focus: bool = True, opener: Any = None) -> FeedCheckWindow:
    """Podcasts > Feed Check...: the report, with Retry wired to the real refresh."""
    from quill.ui.podcasts.feed_refresh import refresh_feed
    from quill.ui.podcasts.peer_window import open_peer

    def _make(owner: Any) -> FeedCheckWindow:
        return FeedCheckWindow(
            owner.frame,
            library=owner._podcast_library,
            announce=owner._announce,
            retry=lambda show_id: refresh_feed(owner, show_id),
            safe_mode=bool(getattr(owner, "_safe_mode", False)),
            change_schedule=lambda show_id: _change_schedule(owner, show_id),
            find_new_feed=lambda show_id: _find_new_feed(owner, show_id),
        )

    window: FeedCheckWindow = open_peer(
        host, "_feed_check_window", _make, focus=focus, opener=opener
    )
    # The summary is spoken on arrival: it is the answer to the question
    # somebody opened this window to ask, and a StaticText is silent.
    host._announce(window.summary())
    return window
