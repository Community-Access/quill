"""Social frame commands."""

from __future__ import annotations

import webbrowser

import wx

from quill.apps.social import keymap as keymap_mod
from quill.apps.social.adapters.base import AdapterError
from quill.apps.social.model import (
    PublicationPlan,
    now_ms,
)
from quill.apps.social.ui import timeline_follow
from quill.apps.social.ui.format_time import _fmt_ms
from quill.apps.social.ui.reader_dialogs import FindDialog
from quill.ui.dialog_contract import show_modal_dialog


class SocialCommandsMixin:
    # -- keyboard dispatch ----------------------------------------------------

    def _on_char_hook(self, event: wx.KeyEvent) -> None:
        # Field navigation only when the list has focus.
        if self.FindFocus() is self.list:
            code = event.GetKeyCode()
            if code == wx.WXK_LEFT:
                self._announce_field(-1)
                return
            if code == wx.WXK_RIGHT:
                self._announce_field(1)
                return
        chord = keymap_mod.chord_from_event(event)
        command_id = self.keymap.command_for(chord) if chord else None
        if command_id and self._dispatch(command_id):
            return
        event.Skip()

    def _dispatch(self, command_id: str) -> bool:
        handler = self._command_handlers().get(command_id)
        if handler is None:
            return False
        handler()
        return True

    # -- navigation events ----------------------------------------------------

    def _on_nav_changed(self, event) -> None:
        if self._closing:
            return
        node = event.GetItem()
        try:
            data = self.nav.GetItemData(node)
        except RuntimeError:
            return  # tree being torn down
        if not data:
            return
        scope, label = data
        if scope in (
            "home",
            "attention",
            "library",
            "publishing",
            "discover",
            "github",
            "feeds",
        ):
            return  # parent header, not a feed
        self._load_scope(scope, label)

    def _run_search(self) -> None:
        self.last_search = self.search.GetValue().strip()
        node = self._nav_nodes.get("discover:search")
        if node:
            self.nav.SelectItem(node)
        self._load_scope("discover:search", "Search Results")

    # -- commands -------------------------------------------------------------

    def cmd_compose(self) -> None:
        self._open_composer()

    def cmd_reply(self) -> None:
        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post to reply to.")
            return
        self._open_composer(reply_to=item)

    def cmd_quote(self) -> None:
        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post to quote.")
            return
        self._open_composer(quote_of=item.remote_id)

    def _open_composer(self, *, reply_to=None, quote_of: str = "") -> None:
        from quill.apps.social.ui.composer import ComposerDialog

        accounts = self.store.list_accounts(include_paused=False)
        if not accounts:
            self.announcer.error("Add an account first.")
            return
        caps = {a.account_id: self.caps.get(a.account_id, a.network) for a in accounts}
        dlg = ComposerDialog(
            self, accounts, caps, store=self.store, reply_to=reply_to, quote_of=quote_of
        )
        self.announcer.say("Composer open. Editor has focus.", "normal")
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_draft:
            self._handle_compose_result(
                dlg.result_action,
                dlg.result_draft,
                schedule_at=getattr(dlg, "result_schedule_at", None),
            )
        dlg.Destroy()

    def _handle_compose_result(self, action: str, draft, *, schedule_at=None) -> None:
        if action == "save":
            self.store.put_draft(draft)
            self.announcer.say("Draft saved.", "normal")
            return
        if action == "schedule":
            self.store.put_draft(draft)
            when = schedule_at or (now_ms() + 60_000)
            for account_id in draft.targets:
                acct = self.store.get_account(account_id)
                self.store.put_plan(
                    PublicationPlan(
                        draft_id=draft.draft_id,
                        account_id=account_id,
                        network=acct.network if acct else "mock",
                        tier="local",
                        scheduled_for=when,
                        state="scheduled",
                    )
                )
            self.announcer.say(
                f"Scheduled for {len(draft.targets)} account(s) at "
                f"{_fmt_ms(when)}. The local scheduler runs while the app is "
                "open.",
                "normal",
            )
            return
        # publish now
        self._publish_now(draft)

    def _publish_now(self, draft) -> None:
        from quill.apps.social.services.thread_publisher import publish_thread
        from quill.apps.social.services.thread_splitter import mastodon_counter, split_thread

        results = []
        for account_id in draft.targets:
            acct = self.store.get_account(account_id)
            if acct is None:
                continue
            adapter = self._resolve_adapter(account_id)
            caps = self.caps.get(account_id, acct.network)
            counter = mastodon_counter if acct.network == "mastodon" else len
            try:
                if draft.thread_mode:
                    split = split_thread(draft.text, caps.char_limit, counter=counter)
                    res = publish_thread(
                        adapter,
                        split.texts(),
                        run_id=draft.draft_id,
                        visibility=draft.visibility,
                        content_warning=draft.content_warning,
                    )
                    results.append((acct.label, res.summary()))
                else:
                    from quill.apps.social.adapters.base import PublishRequest

                    adapter.publish(
                        PublishRequest(
                            text=draft.text,
                            visibility=draft.visibility,
                            content_warning=draft.content_warning,
                        )
                    )
                    results.append((acct.label, "Published."))
            except AdapterError as exc:
                results.append((acct.label, f"Failed: {exc}"))
        self._refresh_from_network(announce=False)
        self._timeline_changed(show_arrivals=True)  # your own post: shown at once
        msg = "; ".join(f"{label}: {status}" for label, status in results)
        self.announcer.say(msg or "Nothing published.", "normal")

    def _toggle_flag(self, column: str, verb: str) -> None:
        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post first.")
            return
        new_value = not getattr(item, column)
        self.store.set_flag(item.item_id, column, new_value)
        setattr(item, column, new_value)
        acct = self.store.get_account(item.account_id)
        if acct and column in ("favourited", "bookmarked", "reblogged"):
            try:
                adapter = self._resolve_adapter(acct.account_id)
                {
                    "favourited": adapter.set_favourite,
                    "bookmarked": adapter.set_bookmark,
                    "reblogged": adapter.set_reblog,
                }[column](item.remote_id, new_value)
            except AdapterError:
                pass
        state = "on" if new_value else "off"
        self.announcer.say(f"{verb} {state}.", "normal")

    def cmd_favourite(self) -> None:
        self._toggle_flag("favourited", "Favourite")

    def cmd_bookmark(self) -> None:
        self._toggle_flag("bookmarked", "Bookmark")

    def cmd_repost(self) -> None:
        self._toggle_flag("reblogged", "Boost")

    def cmd_flag(self) -> None:
        self._toggle_flag("flagged", "Follow-up flag")

    def cmd_mark_read(self) -> None:
        item = self._current_item()
        if item is None:
            return
        self.store.set_read(item.item_id, True)
        item.read = True
        self._refresh_feed_counts()
        self.announcer.say("Marked read.", "normal")

    def _move_unread(self, step: int) -> None:
        """Next (1) or Previous (-1) Unread in this view, from the focused row.

        Selecting the row is the whole announcement: the screen reader reads
        it, "unread" included, so nothing is added (GATE-13). Only running out
        is said, in the GitHub Workbench's words.
        """
        if not self._items:
            self.announcer.say("Nothing here.", "normal")
            return
        start = self.list.GetFirstSelected()
        if start < 0:
            start = -1 if step > 0 else len(self._items)
        index = start + step
        while 0 <= index < len(self._items):
            if not getattr(self._items[index], "read", True):
                self.list.SetFocus()
                if start >= 0:
                    self.list.Select(start, on=False)
                self.list.Select(index)
                self.list.Focus(index)
                self.list.EnsureVisible(index)
                return
            index += step
        self.announcer.say(
            "No more unread." if step > 0 else "No unread before this one.", "normal"
        )

    def cmd_open_conversation(self) -> None:
        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post first.")
            return
        thread = self.store.list_items(thread_root=item.thread_root or item.remote_id, limit=100)
        if not thread:
            thread = [item]
        # Its own scope (FUX-06): a refresh in the timeline behind it must not
        # throw the reader out of the thread, nor save a thread post as the
        # timeline's reading position.
        self._save_reading_position()
        self.current_scope = f"thread:{item.thread_root or item.remote_id}"
        self.current_scope_label = "Conversation"
        self._held = 0
        self._items = sorted(thread, key=lambda x: x.created_at)
        self._render_list()
        self.announcer.say(f"Conversation. {len(self._items)} posts.", "normal")

    def cmd_open_links(self) -> None:
        item = self._current_item()
        if item is None:
            return
        import re

        urls = re.findall(r"https?://\S+", item.text)
        if not urls:
            self.announcer.say("No links in this post.", "normal")
            return
        for url in urls:
            webbrowser.open(url)
        self.announcer.say(f"Opened {len(urls)} link(s).", "normal")

    def cmd_refresh(self) -> None:
        """F5: fetch, then show what arrived -- the reader asked (FUX-06)."""
        self._refresh_from_network(say_total=False)  # failures are still said
        self._refresh_feed_counts()
        if not timeline_follow.is_followable(self.current_scope):
            self._load_scope(self.current_scope, self.current_scope_label)
            return
        arrived = timeline_follow.refresh_in_place(self, wx, show_arrivals=True)
        noun = "post" if arrived == 1 else "posts"
        self.announcer.say(
            f"Refreshed. {arrived} new {noun}." if arrived else "Refreshed. Nothing new.", "normal"
        )

    def _timeline_changed(self, *, say_held: bool = True, show_arrivals: bool = False) -> None:
        """Posts changed behind the reader: refresh in place, hold the new ones."""
        if not timeline_follow.is_followable(self.current_scope):
            if self.current_scope.startswith("pub:"):
                self._load_scope(self.current_scope, self.current_scope_label)
            return
        before = int(getattr(self, "_held", 0))
        timeline_follow.refresh_in_place(self, wx, show_arrivals=show_arrivals)
        if say_held and self._held > before:
            self.announcer.say(self._held_sentence(), "normal")

    def _held_sentence(self) -> str:
        key = self.keymap.chord_for("refresh") if hasattr(self.keymap, "chord_for") else ""
        return timeline_follow.held_sentence(self._held, key)

    def cmd_focus_search(self) -> None:
        self.search.SetFocus()
        self.announcer.say("Search. Type a query and press Enter.", "normal")

    # -- find text (uniform across every network view) ------------------------

    def cmd_find_text(self) -> None:
        """Find a phrase in the current list; direction chosen by radio button."""
        dlg = FindDialog(self, self._find_query, self._find_direction)
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_query:
            self._find_query = dlg.result_query
            self._find_direction = dlg.result_direction
            self._do_find()
        dlg.Destroy()

    def cmd_find_next(self) -> None:
        if not self._find_query:
            self.cmd_find_text()
            return
        self._find_direction = "forward"
        self._do_find()

    def cmd_find_prev(self) -> None:
        if not self._find_query:
            self.cmd_find_text()
            return
        self._find_direction = "backward"
        self._do_find()

    def _find_in_list(self, query: str, direction: str, start: int) -> int:
        """Index of the next row matching ``query`` (wraps around), or -1.

        Searches the list control's row text, so Find works identically for every
        network -- posts, GitHub items, drafts, plans -- not just RSS.
        """
        q = query.lower()
        n = self.list.GetItemCount()
        if n == 0:
            return -1
        step = 1 if direction == "forward" else -1
        for offset in range(1, n + 1):
            idx = (start + step * offset) % n
            if q in self.list.GetItemText(idx).lower():
                return idx
        return -1

    def _do_find(self) -> None:
        n = self.list.GetItemCount()
        if n == 0:
            self.announcer.say("Nothing to search in this view.", "normal")
            return
        start = self.list.GetFirstSelected()
        if start < 0:
            start = -1 if self._find_direction == "forward" else 0
        idx = self._find_in_list(self._find_query, self._find_direction, start)
        if idx < 0:
            self.announcer.say(f"'{self._find_query}' not found.", "normal", interrupt=True)
            return
        # Give the list keyboard focus first (focus may have returned elsewhere
        # after the Find dialog), then select -- the native selection read speaks
        # the row once. We add only the position, politely, so JAWS says the row
        # once plus "3 of 20" rather than double-speaking it (a11y review #3/#4).
        self.list.SetFocus()
        self.list.Select(idx)
        self.list.Focus(idx)
        self.list.EnsureVisible(idx)
        self.announcer.say(f"{idx + 1} of {n}", "normal")

    def cmd_catchup(self) -> None:
        node = self._nav_nodes.get("discover:catchup")
        if node:
            self.nav.SelectItem(node)
        self._load_scope("discover:catchup", "Catch Up")
