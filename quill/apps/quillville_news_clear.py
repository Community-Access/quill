"""Clearing notifications on QuillVille's Notifications page (QuillVille 1.1.0).

Jeff, 2026-12-26: "if you saw them you do not have to see them again".

* **Clear This Notification** (Delete on the list, or the View menu and the
  list's context menu) takes the selected message off. The reader lands on the
  next one, or the one before at the end, and hears "Cleared. 3 left." once
  the row has been read. When nothing is left, focus goes to the Summary box,
  whose own words say so -- nothing is spoken over them.
* **Clear All Read Notifications** takes every message already read. Above
  :data:`CLEAR_WITHOUT_ASKING` it asks first, and the question answers No by
  default.
* **Show Cleared Notifications** lists them again, each led by "Cleared:", and
  **Restore This Notification** puts one back. Shown or hidden is for this
  session only.

Cleared is kept by message id in the family's shared messages file
(:func:`quill.core.quillville.messages.mark`), so a message cleared here is
cleared in every app's Family News too, and is never counted new.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.apps.quillville_view import NOTIFICATIONS_PAGE

__all__ = ["CLEAR_WITHOUT_ASKING", "SAY_AFTER_MOVE_MS", "QuillVilleNewsClearMixin"]

#: Clear All Read Notifications asks first only when more than this many would go.
CLEAR_WITHOUT_ASKING = 5
#: How long after the list moved an outcome is said (``say_when_settled``'s wait).
SAY_AFTER_MOVE_MS = 400


class QuillVilleNewsClearMixin:
    """Mixed into ``QuillVilleFrame`` beside the messages mixin, which owns the list."""

    _news_say_timer: Any = None

    def _left_sentence(self, done: str) -> str:
        cleared = self._news_cleared  # type: ignore[attr-defined]
        left = sum(1 for item in self._news_items if item.id not in cleared)  # type: ignore[attr-defined]
        return f"{done} {left} left." if left else f"{done} No notifications left."

    def _news_window_active(self) -> bool:
        try:
            return bool(self.frame.IsActive())  # type: ignore[attr-defined]
        except RuntimeError:
            return False

    def _say_after_move(self, text: str) -> None:
        """Said once the reader has read the row it landed on, and only in this window
        (``list_stay_still.say_when_settled``'s rule). Only the latest is said: three
        quick Deletes say one outcome, not three cut into each row's reading."""
        previous = self._news_say_timer
        if previous is not None:
            try:
                previous.Stop()
            except RuntimeError:
                pass

        def say() -> None:
            self._news_say_timer = None
            if self._news_window_active():
                self._announce(text)  # type: ignore[attr-defined]

        self._news_say_timer = wx.CallLater(SAY_AFTER_MOVE_MS, say)

    def _named_with_key(self, title: str, command_id: str) -> str:
        """ "Restore This Notification, Ctrl+Shift+Z," -- the key as bound now."""
        label = str(self._menu_label(title, command_id))  # type: ignore[attr-defined]
        name, _tab, key = label.partition("\t")
        name = name.replace("&", "")
        return f"{name}, {key}," if key else name

    def _selected_news(self) -> tuple[int, Any]:
        index = self._news_list.GetFirstSelected()  # type: ignore[attr-defined]
        news = getattr(self, "_news_items", [])
        return (index, news[index]) if 0 <= index < len(news) else (-1, None)

    def _on_notifications_page(self) -> bool:
        if self._notebook.GetSelection() == NOTIFICATIONS_PAGE:  # type: ignore[attr-defined]
            return True
        self._announce("Go to the Notifications page first, on the View menu.")  # type: ignore[attr-defined]
        return False

    def _focus_summary_when_empty(self) -> bool:
        """Nothing left to stand on: focus the Summary box, whose words say so."""
        if self._news_items:  # type: ignore[attr-defined]
            return False
        self._news_summary.SetFocus()  # type: ignore[attr-defined]
        return True

    def cmd_clear_news(self) -> None:
        """Delete on the Messages list, View > Clear This Notification."""
        from quill.core.quillville.messages import mark

        if not self._on_notifications_page():
            return
        index, item = self._selected_news()
        if item is None:
            self._announce("No notification is selected.")  # type: ignore[attr-defined]
            return
        if item.id in self._news_cleared:  # type: ignore[attr-defined]
            restore = self._named_with_key("Res&tore This Notification", "quillville.news_restore")
            self._announce(f"This one is already cleared. {restore} puts it back.")  # type: ignore[attr-defined]
            return
        mark(cleared=[item.id])
        # Hidden, the next message moves up into its row; shown as Cleared, it
        # stays, so the next one is one further on.
        stays = bool(self._show_cleared_news)  # type: ignore[attr-defined]
        self._fill_news(target=index + 1 if stays else index)  # type: ignore[attr-defined]
        self._refresh_unseen()  # type: ignore[attr-defined]
        if not self._focus_summary_when_empty():
            self._say_after_move(self._left_sentence("Cleared."))

    def cmd_clear_read_news(self) -> None:
        """View > Clear All Read Notifications: every message already read."""
        from quill.core.quillville.messages import load_state, mark

        seen = set(load_state().seen)
        cleared = self._news_cleared  # type: ignore[attr-defined]
        read = [item for item in self._all_news() if item.id in seen and item.id not in cleared]  # type: ignore[attr-defined]
        if not read:
            self._say_after_move("No read notifications to clear.")
            return
        count = len(read)
        if count > CLEAR_WITHOUT_ASKING and not self._ask(  # type: ignore[attr-defined]
            f"Clear {count} read notifications? Show Cleared Notifications, on the View "
            "menu, brings them back.",
            "Clear Read Notifications",
        ):
            return
        in_list = wx.Window.FindFocus() is self._news_list  # type: ignore[attr-defined]
        mark(cleared=[item.id for item in read])
        self._fill_news()  # type: ignore[attr-defined]
        self._refresh_unseen()  # type: ignore[attr-defined]
        if in_list and self._focus_summary_when_empty():
            return
        noun = "notification" if count == 1 else "notifications"
        self._say_after_move(self._left_sentence(f"Cleared {count} read {noun}."))

    def cmd_show_cleared_news(self, checked: bool | None = None) -> None:
        """View > Show Cleared Notifications: cleared ones listed again, to restore."""
        show = (not self._show_cleared_news) if checked is None else bool(checked)  # type: ignore[attr-defined]
        self._show_cleared_news = show
        item_id = getattr(self, "_show_cleared_item_id", None)
        bar = self.frame.GetMenuBar()  # type: ignore[attr-defined]
        if item_id is not None and bar is not None:
            bar.Check(int(item_id), show)
        self._fill_news()  # type: ignore[attr-defined]
        count = len(self._news_cleared)  # type: ignore[attr-defined]
        if show:
            noun = "notification" if count == 1 else "notifications"
            said = f"Showing {count} cleared {noun}." if count else "Nothing has been cleared."
        else:
            said = "Cleared notifications hidden."
        self._say_after_move(said)

    def cmd_restore_news(self) -> None:
        """View > Restore This Notification: a cleared message back on the list."""
        from quill.core.quillville.messages import restore

        if not self._on_notifications_page():
            return
        index, item = self._selected_news()
        if item is None or item.id not in self._news_cleared:  # type: ignore[attr-defined]
            show = self._named_with_key(
                "Show Clear&ed Notifications", "quillville.news_show_cleared"
            )
            self._say_after_move(
                f"This notification is not cleared. {show} lists the ones that are."
            )
            return
        restore([item.id])
        self._fill_news(target=index)  # type: ignore[attr-defined]
        self._refresh_unseen()  # type: ignore[attr-defined]
        self._say_after_move("Restored.")

    def _on_news_context_menu(self, _event: Any) -> None:
        from quill.apps.quillville_menus import build_news_context_menu
        from quill.ui.menu_lifetime import destroy_menu

        menu = build_news_context_menu(self)
        try:
            self._news_list.PopupMenu(menu)  # type: ignore[attr-defined]
        finally:
            destroy_menu(menu)
