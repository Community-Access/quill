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
* **The News page shows only what is for this computer**: messages aimed at
  an app that is installed here, on its version and channel, whose dates are
  current.

QuillVille hears the messages for **every installed app** (plus its own); each
app's Help > Family News hears only its own.

**How many are new** is said in two places, both from one count
(:func:`quill.core.quillville.messages.unseen`, over the shared seen list):
the window title ("QuillVille, 2 new announcements") and the Help >
Notifications row ("Notifications (2 new)..."). Both follow every change -- a
catalogue applied, a message read here or in another app -- and neither is
announced: the screen reader reads a title when the window takes focus, and a
menu row when it is reached (GATE-13).
"""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.notification_center import NotificationCenterMixin

__all__ = [
    "WINDOW_NAME",
    "QuillVilleMessagesMixin",
    "access_index",
    "keep_access_index",
    "window_title",
]


class QuillVilleMessagesMixin(NotificationCenterMixin):
    """Mixed into ``QuillVilleFrame``. Call :meth:`_init_messages` once.

    Brings the family's Notifications window (Help > Notifications) with it:
    it is where every message QuillVille records can be found again.
    """

    def _init_messages(self) -> None:
        self._messages_showing = False
        #: The count the title and the Notifications row last showed.
        self._unseen_shown: int | None = None
        #: Put off with Remind Me Later while the window is open: shown again
        #: the next time it is opened, not when focus merely comes back.
        self._messages_put_off: set[str] = set()
        self._message_toasts: list[Any] = []
        # A second handler on the same event: each Skips, so both run.
        self.frame.Bind(wx.EVT_ACTIVATE, self._on_messages_activate)  # type: ignore[attr-defined]
        self.frame.Bind(wx.EVT_SHOW, self._on_messages_show)  # type: ignore[attr-defined]

    # -- who is listening ------------------------------------------------------- #

    def _messages_audience(self) -> Any:
        from quill.core.quillville.builtin import current_quillville_version
        from quill.core.quillville.messages import Audience, audience_for_app

        installed = {
            key: local.version
            for key, local in getattr(self, "_locals", {}).items()
            if getattr(local, "installed", False)
        }
        installed.setdefault("quillville", current_quillville_version())
        base = audience_for_app("quillville", installed=installed)
        env = getattr(self, "_local_env", None)
        edition = "portable" if env is not None and getattr(env, "portable", False) else None
        if edition is None:
            return base
        return Audience(base.app_key, base.versions, base.channels, edition)

    def _news_for_window(self) -> list[Any]:
        """The catalogue's messages aimed at this computer, current today."""
        from quill.core.quillville.messages import for_audience

        catalogue = getattr(self, "_catalogue", None)
        news = list(catalogue.news) if catalogue is not None else []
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
            arrivals = plan_arrivals(self._news_items, self._messages_audience(), load_state())  # type: ignore[attr-defined]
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
            arrivals = plan_arrivals(
                getattr(self, "_news_items", []), self._messages_audience(), load_state()
            )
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

    # -- Family News and Notifications ----------------------------------------------- #

    def open_family_news(self, *, select_id: str = "") -> None:
        """Help > Family News: this computer's messages, in the family's window."""
        from quill.ui.family_news import open_family_news

        try:
            open_family_news(
                self, app_key="quillville", select_id=select_id, items=self._news_for_window()
            )
        finally:
            self._refresh_unseen()

    def open_notifications(self) -> None:
        """Help > Notifications; a message opened from it is then not new."""
        try:
            super().open_notifications()
        finally:
            self._refresh_unseen()

    # -- how many are new: the title and the Notifications row --------------------- #

    def mark_news_read(self, index: int) -> None:
        """The News page's row *index* was read: seen everywhere, and the count follows."""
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
            items = getattr(self, "_news_items", [])
            return len(unseen(items, self._messages_audience(), load_state()))
        except Exception:  # noqa: BLE001 - a count is never worth a crash
            return 0

    def _refresh_unseen(self) -> None:
        """Put the count in the title and the Notifications row, if it changed.

        Silent on purpose (GATE-13): the reader reads the new title itself when
        the window takes focus, and the row when the Help menu reaches it.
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
        self._relabel_notifications_row(count)

    def _relabel_notifications_row(self, count: int) -> None:
        from quill.ui.support_menu import notifications_label

        item_id = getattr(self, "_unseen_menu_id", None)
        if item_id is None:
            return
        label = keep_access_index(
            notifications_label(self, count), getattr(self, "_unseen_menu_access", 0)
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
    """QuillVille's title: its name, then how many announcements are new."""
    if count <= 0:
        return WINDOW_NAME
    noun = "announcement" if count == 1 else "announcements"
    return f"{WINDOW_NAME}, {count} new {noun}"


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
