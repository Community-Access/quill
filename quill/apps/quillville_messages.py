"""QuillVille's half of the family's messages: record, toast once, show once.

``qv.md`` "Talking to the town", with Jeff's answers of 2026-12-22 (Q-N1 to
Q-N3). The rules are :mod:`quill.core.quillville.messages`'s; this mixin is
where QuillVille acts on them, every time the catalogue is applied:

* **Everything is recorded** in the family's Notifications list, once, so a
  message is findable again from Help > Notifications in QuillVille or in any
  listening app. Opening such a row opens the message in Family News.
* **An urgent message raises one Windows notification**, once, and only for
  the people it applies to. Windows reads its own toast the way it reads any
  toast; QuillVille says nothing over it. Choosing it opens the window, where
  the message is then shown.
* **A notice or an urgent message is shown once**, as a small dialog, the next
  time QuillVille's window is opened (Q-N1: "if one exists when loading
  QuillVille or showing the window that hasn't been seen, show that
  notification once"). Never from the tray, never over another app. Remind Me
  Later shows it one more time; after that it is seen.
* **The Notifications page shows only what is for QuillVille and this
  computer**: messages tagged ``show_in: ["quillville", ...]``
  (:mod:`quill.core.quillville.news_schema`; an untagged, older item is legacy
  and never shown here), aimed at an app that is installed here, on its version
  and channel, whose dates are current. The same messages are the only ones
  QuillVille records, toasts or shows in its once-only dialog.
* **Help > Notifications and Help > Family News open that page** (Jeff,
  2026-12-23): in QuillVille the page *is* the list of its messages, so there
  is no second window for them.
* **What you have read, you can clear** (:mod:`quill.apps.quillville_news_clear`):
  cleared in every app's Family News too, never counted new, and restorable.
* **Each row is its name, then its date** (Jeff, 2026-12-26): Title first and
  Date after it, the date said as "26 December 2026", the same words Family
  News reads (:func:`quill.ui.family_news.row_label`).

QuillVille hears the messages for **every installed app** (plus its own); each
app's Help > Family News hears only its own.

**How many are new** is said in four places, all from one count
(:func:`quill.core.quillville.messages.unseen`, over the shared seen list):
the window title ("QuillVille, 2 new notifications"), the page's tab
("Notifications (2 new)"), the Help > Notifications row ("Notifications (2
new)") and the status bar's Notifications cell. All follow every change -- a
catalogue applied, a message read here or in another app -- and none is
announced: the screen reader reads a title when the window takes focus, a tab
or a menu row when it is reached, and a cell when F6 arrives on it (GATE-13).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.quillville_view import (
    _PAD,
    _READ_STYLE,
    NOTIFICATIONS_PAGE,
    notifications_tab_label,
)
from quill.ui.dpi import dip
from quill.ui.notification_center import NotificationCenterMixin

__all__ = [
    "WINDOW_NAME",
    "QuillVilleMessagesMixin",
    "access_index",
    "keep_access_index",
    "notifications_row_label",
    "window_title",
]


class QuillVilleMessagesMixin(NotificationCenterMixin):
    """Mixed into ``QuillVilleFrame``. Call :meth:`_init_messages` once.

    Owns the Notifications page. The family's Notifications window comes with
    the mixin (every app records into the same list), but in QuillVille Help >
    Notifications opens the page instead.
    """

    def _init_messages(self) -> None:
        self._messages_showing = False
        #: The count the title and the Notifications row last showed.
        self._unseen_shown: int | None = None
        #: Put off with Remind Me Later while the window is open: shown again
        #: the next time it is opened, not when focus merely comes back.
        self._messages_put_off: set[str] = set()
        self._message_toasts: list[Any] = []
        #: View > Show Cleared Notifications: for this session only.
        self._show_cleared_news = False
        self._news_cleared: set[str] = set()
        # A second handler on the same event: each Skips, so both run.
        self.frame.Bind(wx.EVT_ACTIVATE, self._on_messages_activate)  # type: ignore[attr-defined]
        self.frame.Bind(wx.EVT_SHOW, self._on_messages_show)  # type: ignore[attr-defined]

    # -- who is listening ------------------------------------------------------- #

    def _messages_audience(self) -> Any:
        from quill.core.quillville.builtin import current_quillville_version
        from quill.core.quillville.messages import Audience, audience_for_app

        # Only an app on the street: in a release build a dark app (not on the
        # owner's roster, or missing a sign) is in no list, so no message for it
        # may arrive here either, even when it is installed (quillville-hub.md 4.2b).
        listed = {row.key for row in getattr(self, "_rows", [])}
        installed = {
            key: local.version
            for key, local in getattr(self, "_locals", {}).items()
            if getattr(local, "installed", False) and key in listed
        }
        installed.setdefault("quillville", current_quillville_version())
        base = audience_for_app("quillville", installed=installed)
        env = getattr(self, "_local_env", None)
        edition = "portable" if env is not None and getattr(env, "portable", False) else None
        if edition is None:
            return base
        return Audience(base.app_key, base.versions, base.channels, edition)

    def _news_for_window(self) -> list[Any]:
        """The catalogue's messages tagged for QuillVille, aimed here, current today."""
        from quill.core.quillville.messages import for_audience

        catalogue = getattr(self, "_catalogue", None)
        news = [
            item
            for item in (catalogue.news if catalogue is not None else ())
            if item.shown_in("quillville")
        ]
        try:
            return for_audience(news, self._messages_audience())
        except Exception:  # noqa: BLE001 - a message is never worth a broken page
            return news

    # -- on every applied catalogue ------------------------------------------------ #

    def _deliver_messages(self) -> None:
        """Record what arrived, raise the one urgent toast, and show what is due."""
        from quill.core.quillville.messages import (
            load_state,
            mark,
            plan_arrivals,
            record_arrivals,
        )

        try:
            arrivals = plan_arrivals(self._all_news(), self._messages_audience(), load_state())
        except Exception:  # noqa: BLE001 - never worth a crash
            self._refresh_unseen()
            return
        if arrivals.to_record:
            record_arrivals(arrivals.to_record)
        for item in arrivals.to_toast:
            if self._toast_message(item):
                mark(toasted=[item.id])
        self._refresh_unseen()
        if arrivals.to_show and self._window_is_open():
            self._queue_message_dialogs()

    def _toast_message(self, item: Any) -> bool:
        """The one Windows notification for an urgent message. True if shown.

        Not held back by Quiet Hours: those govern what the apps *say*, and a
        toast is Windows' own, which Focus Assist already governs. There are
        very few of these and each is raised once.
        """
        from quill.ui.toast import show_toast

        note = show_toast(
            f"QuillVille urgent message: {item.title}",
            item.summary,
            parent=self.frame,  # type: ignore[attr-defined]
            on_click=lambda: wx.CallAfter(self._open_from_toast),
        )
        if note:
            self._message_toasts = [*self._message_toasts[-4:], note]
        return bool(note)

    def _open_from_toast(self) -> None:
        self._restore_from_tray()  # type: ignore[attr-defined]
        self._queue_message_dialogs()

    # -- the window opening -------------------------------------------------------- #

    def _window_is_open(self) -> bool:
        frame = self.frame  # type: ignore[attr-defined]
        try:
            return bool(frame.IsShown() and not frame.IsIconized())
        except Exception:  # noqa: BLE001 - a frame being destroyed is not open
            return False

    def _on_messages_activate(self, event: Any) -> None:
        event.Skip()
        if event.GetActive():
            # Another app may have read a message since: the shared list says.
            self._refresh_unseen()
            self._queue_message_dialogs()

    def _on_messages_show(self, event: Any) -> None:
        event.Skip()
        if event.IsShown():
            self._queue_message_dialogs()
        else:
            self._messages_put_off.clear()

    def _queue_message_dialogs(self) -> None:
        if self._messages_showing or self._welcome_still_due() or not self._pending_messages():
            return
        self._messages_showing = True
        wx.CallAfter(self._show_pending_messages)

    def _welcome_still_due(self) -> bool:
        """The first start's welcome comes first; the messages follow when it closes.

        Closing it activates the window again, which is what brings them.
        """
        settings = getattr(self, "_settings", None)
        return bool(
            settings is not None
            and not getattr(settings, "welcome_shown", True)
            and not getattr(settings, "read_only", False)
        )

    def _pending_messages(self) -> list[Any]:
        from quill.core.quillville.messages import load_state, plan_arrivals

        try:
            arrivals = plan_arrivals(self._all_news(), self._messages_audience(), load_state())
        except Exception:  # noqa: BLE001
            return []
        return [item for item in arrivals.to_show if item.id not in self._messages_put_off]

    def _show_pending_messages(self) -> None:
        """Each message due, one dialog at a time, urgent first. Seen unless put off."""
        from quill.core.quillville.messages import load_state, mark, remind_later
        from quill.ui.family_news import show_message_dialog

        try:
            if not self._window_is_open():
                return
            for item in self._pending_messages():
                last_time = item.id in load_state().deferred
                choice = show_message_dialog(self, item, can_defer=not last_time)
                if choice == "later" and remind_later(item.id):
                    self._messages_put_off.add(item.id)
                else:
                    mark(seen=[item.id])
        finally:
            self._messages_showing = False
            self._refresh_unseen()

    # -- the Notifications page -------------------------------------------------- #

    def _build_news_page(self, parent: Any) -> Any:
        page = wx.Panel(parent)
        root = wx.BoxSizer(wx.VERTICAL)
        label = wx.StaticText(page, label="&Messages:")
        self._news_list = wx.ListCtrl(page, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self._news_list.SetName("Messages")
        self._news_list.SetHelpText(
            "The QUILL family's messages for the apps on this computer, newest first, in "
            "two columns, Title and Date: news, tips, and notices or urgent messages; "
            "selecting one shows it in full in Summary, below. A tip, a notice or an urgent "
            "message says so first. Reading one takes it off the count on this page's "
            "tab, and a tip is never counted. Enter opens its page on the QUILL website. "
            "Delete clears the selected message from the list, in every QUILL app; Clear "
            "All Read Notifications, on the View menu, clears every one you have read, "
            "and Show Cleared Notifications brings them back to restore. The "
            "Applications key lists all of these."
        )
        for index, (title, width) in enumerate((("Title", 400), ("Date", 160))):
            self._news_list.InsertColumn(index, title, width=dip(page, width))
        self._news_list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._on_news_selected)
        self._news_list.Bind(wx.EVT_CONTEXT_MENU, self._on_news_context_menu)
        from quill.ui.list_stay_still import select_follows_focus

        # The row the reader is on is the row that is selected (quillville_view).
        select_follows_focus(wx, self._news_list)
        self._news_list.Bind(wx.EVT_SET_FOCUS, self._on_news_focus)
        self._news_list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _e: self.cmd_open_news())
        summary_label = wx.StaticText(page, label="&Summary:")
        self._news_summary = wx.TextCtrl(page, style=_READ_STYLE)
        self._news_summary.SetName("Summary")
        self._news_summary.SetHelpText(
            "The selected message in full: its title, its date and all of its text, "
            "to read with the arrow keys."
        )
        self._news_button = wx.Button(page, label="Open in &Browser")
        self._news_button.SetHelpText(
            "Opens the selected message's own page on the QUILL website, with the "
            "same full text, in your browser. Every message has one."
        )
        self._news_button.Bind(wx.EVT_BUTTON, lambda _e: self.cmd_open_news())
        from quill.ui.family_news import MORE_INFORMATION_LABEL

        self._news_more = wx.Button(page, label=MORE_INFORMATION_LABEL)
        self._news_more.SetHelpText(
            "Opens the page the selected message points to for more, such as an "
            "app's page or a download. Only a message with such a page has this button."
        )
        self._news_more.Bind(wx.EVT_BUTTON, lambda _e: self.cmd_open_news_more())
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, _PAD)
        root.Add(self._news_list, 1, wx.EXPAND | wx.ALL, _PAD)
        root.Add(summary_label, 0, wx.LEFT | wx.RIGHT, _PAD)
        root.Add(self._news_summary, 1, wx.EXPAND | wx.ALL, _PAD)
        links = wx.BoxSizer(wx.HORIZONTAL)
        links.Add(self._news_button, 0, wx.RIGHT, _PAD)
        links.Add(self._news_more, 0)
        root.Add(links, 0, wx.ALL, _PAD)
        page.SetSizer(root)
        return page

    def show_notifications(self, *, select_id: str = "") -> None:
        """Help > Notifications and Help > Family News: the Notifications page.

        On *select_id*'s message when it is there (a toast, a Notifications row
        elsewhere), else on the row already selected. Arriving in the list reads
        the selected row, so it is then not new (``_on_news_focus``).
        """
        news = getattr(self, "_news_items", [])
        index = next((i for i, item in enumerate(news) if item.id == select_id), -1)
        if index >= 0:
            state = wx.LIST_STATE_SELECTED | wx.LIST_STATE_FOCUSED
            self._news_list.SetItemState(index, state, state)
            self._news_list.EnsureVisible(index)
            self._show_news(index)
        self.show_page(NOTIFICATIONS_PAGE)  # type: ignore[attr-defined]

    def _all_news(self) -> list[Any]:
        """Every message for this window, the cleared ones too (the counts' input)."""
        everything = getattr(self, "_news_all", None)
        if everything is None:
            everything = getattr(self, "_news_items", [])
        return list(everything)

    def _populate_news(self) -> None:
        # Only the messages tagged for QuillVille and aimed at this computer.
        self._news_all = self._news_for_window()
        self._fill_news()
        self._deliver_messages()

    def _fill_news(self, *, target: int | None = None) -> None:
        """Put the messages on screen, keeping the reader on the same one.

        A refresh lands here with the list possibly focused, so the message the
        reader was on is found again by its id and is focused *and* selected
        (``list_stay_still``) -- the first row selected and no row focused was
        the "not selected" bug. *target* is the row to land on instead, after
        a clear. Never moves keyboard focus and never speaks.
        """
        from quill.core.quillville.messages import load_state
        from quill.ui.family_news import row_title, spoken_date
        from quill.ui.list_stay_still import capture_report, restore_report

        lst = self._news_list
        old = list(getattr(self, "_news_items", []))
        anchor = capture_report(lst)
        keep = old[anchor.index].id if 0 <= anchor.index < len(old) else ""
        everything = self._all_news()
        try:
            cleared = set(load_state().cleared)
        except Exception:  # noqa: BLE001 - a message is never worth a crash
            cleared = set()
        self._news_cleared = {item.id for item in everything if item.id in cleared}
        show = bool(getattr(self, "_show_cleared_news", False))
        news = [item for item in everything if show or item.id not in self._news_cleared]
        self._news_items = news
        cells = [
            (
                # Cleared is said first, as a kind is: the reason the row differs.
                f"Cleared: {row_title(item)}" if item.id in self._news_cleared else row_title(item),
                spoken_date(item),
            )
            for item in news
        ]
        lst.Freeze()  # one repaint, not an empty list the reader might hear first
        try:
            while lst.GetItemCount() > len(cells):
                lst.DeleteItem(lst.GetItemCount() - 1)
            while lst.GetItemCount() < len(cells):
                lst.InsertItem(lst.GetItemCount(), "")
            for index, row in enumerate(cells):
                for column, text in enumerate(row):
                    if lst.GetItemText(index, column) != text:
                        lst.SetItem(index, column, text)
        finally:
            lst.Thaw()
        if not news:
            self._show_news(-1)
            return
        if target is None:  # gone (cleared elsewhere, expired): the one now in its place
            fallback = anchor.index if anchor.index >= 0 else 0
            target = next((i for i, item in enumerate(news) if item.id == keep), fallback)
        target = max(0, min(target, len(news) - 1))
        restore_report(wx, lst, anchor, target)
        self._show_news(target)

    def _show_news(self, index: int) -> None:
        news = getattr(self, "_news_items", [])
        if 0 <= index < len(news):
            from quill.ui.family_news import message_text

            item = news[index]
            self._set_box(self._news_summary, message_text(item))  # type: ignore[attr-defined]
            self._news_button.Enable(True)
        else:
            text = "There are no messages for the apps on this computer."
            if getattr(self, "_news_cleared", None):
                text = (
                    "All notifications cleared. Show Cleared Notifications, on the View "
                    "menu, lists them again to restore any of them."
                )
            self._set_box(self._news_summary, text)  # type: ignore[attr-defined]
            self._news_button.Enable(False)
        more = 0 <= index < len(news) and bool(news[index].more_url)
        if self._news_more.Show(more):  # no second link, no button
            self._news_more.GetParent().Layout()

    def _on_news_selected(self, event: Any) -> None:
        index = self._news_list.GetFirstSelected()
        self._show_news(index)
        # Read only when the person moved to it: filling the list selects the
        # first row too, and that is not reading it.
        if wx.Window.FindFocus() is self._news_list:
            self.mark_news_read(index)
        event.Skip()

    def _on_news_focus(self, event: Any) -> None:
        # Arriving in the list reads its selected row: that row is read. Marks
        # only; says nothing (GATE-13 -- the reader reads the row itself).
        event.Skip()
        self.mark_news_read(self._news_list.GetFirstSelected())

    def cmd_open_news(self) -> None:
        """Open in Browser: the selected message's own page."""
        self._open_news_link("url")

    def cmd_open_news_more(self) -> None:
        """More Information: the page the selected message points to."""
        self._open_news_link("more_url")

    def _open_news_link(self, field: str) -> None:
        news = getattr(self, "_news_items", [])
        index = self._news_list.GetFirstSelected()
        url = str(getattr(news[index], field, "")) if 0 <= index < len(news) else ""
        if not url:
            self._announce("This message has no page to open.")  # type: ignore[attr-defined]
            return
        if not self._services.open_url(url):  # type: ignore[attr-defined]
            self._announce(f"Could not open the browser. The page is {url}")  # type: ignore[attr-defined]

    # -- Family News and Notifications ----------------------------------------------- #

    def open_family_news(self, *, select_id: str = "") -> None:
        """Help > Family News: in QuillVille, the Notifications page."""
        try:
            self.show_notifications(select_id=select_id)
        finally:
            self._refresh_unseen()

    def open_notifications(self) -> None:
        """Help > Notifications: the Notifications page, not a second window."""
        try:
            self.show_notifications()
        finally:
            self._refresh_unseen()

    # -- how many are new: the title and the Notifications row --------------------- #

    def mark_news_read(self, index: int) -> None:
        """The Notifications page's row *index* was read: seen everywhere, and the count follows."""
        from quill.core.quillville.messages import load_state, mark

        news = getattr(self, "_news_items", [])
        if not 0 <= index < len(news):
            return
        if news[index].id not in load_state().seen:
            mark(seen=[news[index].id])
            self._refresh_unseen()

    def _unseen_count(self) -> int:
        """How many messages for this computer nobody has seen. Never raises."""
        from quill.core.quillville.messages import load_state, unseen

        try:
            items = self._all_news()
            return len(unseen(items, self._messages_audience(), load_state()))
        except Exception:  # noqa: BLE001 - a count is never worth a crash
            return 0

    def _refresh_unseen(self) -> None:
        """Put the count in the title, the tab, the Help row and the status bar.

        Silent on purpose (GATE-13): the reader reads the new title itself when
        the window takes focus, the tab and the row when they are reached.
        """
        count = self._unseen_count()
        if count == getattr(self, "_unseen_shown", None):
            return
        self._unseen_shown = count
        frame = self.frame  # type: ignore[attr-defined]
        title = window_title(count)
        try:
            if frame.GetTitle() != title:
                frame.SetTitle(title)
        except Exception:  # noqa: BLE001 - a frame being destroyed keeps its title
            pass
        self._relabel_notifications_tab(count)
        self._relabel_notifications_row(count)
        refresh = getattr(self, "_refresh_status_cells", None)
        if callable(refresh):
            refresh()

    def _relabel_notifications_tab(self, count: int) -> None:
        notebook = getattr(self, "_notebook", None)
        if notebook is None:
            return
        label = notifications_tab_label(count)
        try:
            if notebook.GetPageText(NOTIFICATIONS_PAGE) != label:
                notebook.SetPageText(NOTIFICATIONS_PAGE, label)
        except Exception:  # noqa: BLE001 - a stale tab is better than a crash
            pass

    def _relabel_notifications_row(self, count: int) -> None:
        item_id = getattr(self, "_unseen_menu_id", None)
        if item_id is None:
            return
        label = keep_access_index(
            notifications_row_label(self, count), getattr(self, "_unseen_menu_access", 0)
        )
        try:
            menu_bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
            if menu_bar is not None:
                menu_bar.SetLabel(int(item_id), label)
        except Exception:  # noqa: BLE001 - a stale label is better than a crash
            pass


#: The window's own name, the start of every title it shows.
WINDOW_NAME = "QuillVille"


def window_title(count: int) -> str:
    """QuillVille's title: its name, then how many notifications are new."""
    if count <= 0:
        return WINDOW_NAME
    noun = "notification" if count == 1 else "notifications"
    return f"{WINDOW_NAME}, {count} new {noun}"


def notifications_row_label(host: Any, count: int) -> str:
    """Help > Notifications: "&Notifications (2 new)", with its key.

    No ellipsis: the row opens a page of this window, not a dialog.
    """
    title = f"&Notifications ({count} new)" if count > 0 else "&Notifications"
    return str(host._menu_label(title, "app.notifications"))


def access_index(label: str) -> int:
    """Where *label*'s access letter is, in its name without the ``&``; -1 for none."""
    text = label.partition("\t")[0]
    return text.index("&") if "&" in text else -1


def keep_access_index(label: str, index: int) -> str:
    """*label* with its access letter moved to *index* of its name (-1: none).

    The Notifications row's letter is chosen once, when the menu is built
    (:func:`quill.ui.family_news.free_access_label`); the count is appended
    after the name, so the same position is the same letter every time and
    the row never wanders onto a letter another row holds (GATE-14).
    """
    text, tab, key = label.partition("\t")
    name = text.replace("&", "")
    if 0 <= index < len(name):
        name = f"{name[:index]}&{name[index:]}"
    return f"{name}{tab}{key}"
