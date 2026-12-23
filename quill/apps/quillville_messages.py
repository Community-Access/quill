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
"""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.notification_center import NotificationCenterMixin

__all__ = ["QuillVilleMessagesMixin"]


class QuillVilleMessagesMixin(NotificationCenterMixin):
    """Mixed into ``QuillVilleFrame``. Call :meth:`_init_messages` once.

    Brings the family's Notifications window (Help > Notifications) with it:
    it is where every message QuillVille records can be found again.
    """

    def _init_messages(self) -> None:
        self._messages_showing = False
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
            return
        if arrivals.to_record:
            record_arrivals(arrivals.to_record)
        for item in arrivals.to_toast:
            if self._toast_message(item):
                mark(toasted=[item.id])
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

    # -- Family News and Notifications ----------------------------------------------- #

    def open_family_news(self, *, select_id: str = "") -> None:
        """Help > Family News: this computer's messages, in the family's window."""
        from quill.ui.family_news import open_family_news

        open_family_news(
            self, app_key="quillville", select_id=select_id, items=self._news_for_window()
        )
