"""Social frame timeline."""

from __future__ import annotations

import wx

from quill.apps.social.adapters.base import AdapterError
from quill.apps.social.fields import read_fields, render_row
from quill.apps.social.model import (
    ReadingPosition,
    now_ms,
)
from quill.apps.social.services import subscriptions as subs_svc
from quill.apps.social.ui.format_time import _fmt_ms


class SocialTimelineMixin:
    # -- feeds navigation -----------------------------------------------------

    def _populate_feeds_nav(self, root) -> None:
        """Append the Feeds group: folders-of-folders + subscriptions.

        Each node's label carries its unread count so a screen reader announces
        e.g. "TechNews, 12 unread, folder" without relying on colour (plan
        xxx.md 3.10.1). Feeds filed at the root sit directly under Feeds; folders
        nest to any depth via ``Folder.parent_id``.
        """
        subs = subs_svc.list_subscriptions(self.store)
        if not subs and not self.store.list_folders(kind="manual"):
            return
        folders = self.store.list_folders(kind="manual")
        self._folders_by_parent: dict[str, list] = {}
        for f in folders:
            self._folders_by_parent.setdefault(f.parent_id, []).append(f)
        self._subs_by_folder: dict[str, list] = {}
        for s in subs:
            self._subs_by_folder.setdefault(s.folder_id, []).append(s)

        group = self.nav.AppendItem(root, self._count_label("Feeds", self._all_feeds_unread(subs)))
        self.nav.SetItemData(group, ("feeds", "Feeds"))
        self._nav_nodes["feeds"] = group
        self._append_folder_children(group, "")
        self.nav.Expand(group)

    def _populate_smart_nav(self, root) -> None:
        """Append a Smart Folders group listing each saved search (plan xxx.md 1.4).

        Each node evaluates its rule live via ``smartfolder`` and carries the
        count of matching *unread* items so a screen reader announces e.g.
        "Unread with images, 3 unread, smart folder" without relying on colour.
        """
        from quill.apps.social.services import smartfolder as smartfolder_svc

        smart = self.store.list_folders(kind="smart")
        if not smart:
            return
        unread_items = self.store.list_items(unread_only=True, limit=500)
        group = self.nav.AppendItem(root, "Smart Folders")
        self.nav.SetItemData(group, ("smart_group", "Smart Folders"))
        self._nav_nodes["smart_group"] = group
        for folder in smart:
            unread = len(smartfolder_svc.evaluate(unread_items, folder.rule))
            node = self.nav.AppendItem(
                group, self._count_label(folder.name or "Smart folder", unread)
            )
            scope = f"smart:{folder.folder_id}"
            self.nav.SetItemData(node, (scope, folder.name or "Smart folder"))
            self._nav_nodes[scope] = node
        self.nav.Expand(group)

    def _refresh_feed_counts(self) -> None:
        """Recompute unread counts in the feed tree without moving focus.

        Updates the affected node labels in place (never rebuilds the tree), so
        a bulk mark-all-read leaves the user exactly where they were while the
        spoken/visible counts stay honest (plan xxx.md 3.10.1, 3.10.3).
        """
        if not getattr(self, "_nav_nodes", None):
            return
        subs = subs_svc.list_subscriptions(self.store)
        folders = self.store.list_folders(kind="manual")
        self._folders_by_parent = {}
        for f in folders:
            self._folders_by_parent.setdefault(f.parent_id, []).append(f)
        subs_by_id = {s.account_id: s for s in subs}
        folders_by_id = {f.folder_id: f for f in folders}
        for scope, node in self._nav_nodes.items():
            try:
                if scope == "feeds":
                    self.nav.SetItemText(
                        node, self._count_label("Feeds", self._all_feeds_unread(subs))
                    )
                elif scope.startswith("feed:"):
                    sub = subs_by_id.get(scope.split(":", 1)[1])
                    if sub:
                        self.nav.SetItemText(
                            node,
                            self._count_label(
                                sub.title or sub.feed_url,
                                self.store.count_unread(sub.account_id),
                            ),
                        )
                elif scope.startswith("folder:"):
                    folder = folders_by_id.get(scope.split(":", 1)[1])
                    if folder:
                        self.nav.SetItemText(
                            node,
                            self._count_label(
                                folder.name or "Folder", self._folder_unread(folder.folder_id)
                            ),
                        )
            except RuntimeError:
                continue

    def _append_folder_children(self, tree_parent, folder_id: str) -> None:
        for folder in self._folders_by_parent.get(folder_id, []):
            unread = self._folder_unread(folder.folder_id)
            node = self.nav.AppendItem(
                tree_parent, self._count_label(folder.name or "Folder", unread)
            )
            scope = f"folder:{folder.folder_id}"
            self.nav.SetItemData(node, (scope, folder.name or "Folder"))
            self._nav_nodes[scope] = node
            self._append_folder_children(node, folder.folder_id)
        for sub in self._subs_by_folder.get(folder_id, []):
            unread = self.store.count_unread(sub.account_id)
            node = self.nav.AppendItem(
                tree_parent, self._count_label(sub.title or sub.feed_url, unread)
            )
            scope = f"feed:{sub.account_id}"
            self.nav.SetItemData(node, (scope, sub.title or sub.feed_url))
            self._nav_nodes[scope] = node

    @staticmethod
    def _count_label(name: str, unread: int) -> str:
        return f"{name} ({unread} unread)" if unread else name

    def _folder_subtree_ids(self, folder_id: str) -> set[str]:
        """The folder plus all its descendant folder ids."""
        out = {folder_id}
        for child in self._folders_by_parent.get(folder_id, []):
            out |= self._folder_subtree_ids(child.folder_id)
        return out

    def _folder_feed_account_ids(self, folder_id: str) -> list[str]:
        subtree = self._folder_subtree_ids(folder_id)
        subs = subs_svc.list_subscriptions(self.store)
        return [s.account_id for s in subs if s.folder_id in subtree]

    def _folder_unread(self, folder_id: str) -> int:
        return sum(self.store.count_unread(aid) for aid in self._folder_feed_account_ids(folder_id))

    def _all_feeds_unread(self, subs) -> int:
        return sum(self.store.count_unread(s.account_id) for s in subs)

    # -- data loading ---------------------------------------------------------

    def _refresh_from_network(
        self, *, announce: bool = True, say_total: bool = True, local_only: bool = False
    ) -> None:
        """Pull each active account's home timeline into the local store.

        Failures are per-account and never crash the app or block other
        accounts (PRD 32.3). Live adapters that are not wired report a clear
        state instead of an opaque error.
        """
        from quill.apps.social.services import feed_refresh

        pulled = 0
        for acct in self.store.list_accounts(include_paused=False):
            if local_only and acct.network != "mock":
                continue
            adapter = self._resolve_adapter(acct.account_id)
            try:
                # RSS feeds go through the feed path so a manual refresh applies
                # the same per-feed keyword rules, full-text, and retention as the
                # background tick -- not just a plain timeline pull.
                if acct.network == "rss":
                    sub = subs_svc.get_subscription(self.store, acct.account_id)
                    if sub is not None:
                        pulled += feed_refresh.refresh_feed(self.store, sub, adapter, now=now_ms())
                        continue
                for it in adapter.home_timeline(limit=60):
                    it.account_id = acct.account_id
                    self.store.upsert_item(it)
                    pulled += 1
                for it in adapter.notifications(limit=20):
                    it.account_id = acct.account_id
                    self.store.upsert_item(it)
            except AdapterError as exc:
                if announce:
                    self.announcer.say(f"{acct.label}: {exc}", "normal")
            except Exception as exc:  # pragma: no cover - defensive
                if announce:
                    self.announcer.say(f"{acct.label}: refresh failed ({exc})", "normal")
        if announce and say_total:
            self.announcer.say(f"Refreshed. {pulled} posts.", "normal")

    def _scope_items(self, scope: str) -> list:
        if scope == "home:all":
            return self.store.list_items(limit=500)
        if scope == "home:unread":
            return self.store.list_items(unread_only=True, limit=500)
        if scope == "attention:mentions":
            return [it for it in self.store.list_items(limit=500) if "@you" in it.text]
        if scope == "attention:notifications":
            return [
                it for it in self.store.list_items(limit=500) if "@you" in it.text or it.is_reply
            ]
        if scope == "attention:flagged":
            return self.store.list_items(flagged=True, limit=500)
        if scope == "library:bookmarks":
            return self.store.list_items(bookmarked=True, limit=500)
        if scope == "library:favourites":
            return self.store.list_items(favourited=True, limit=500)
        if scope == "discover:search":
            return self.store.search_items(self.last_search) if self.last_search else []
        if scope == "discover:catchup":
            return self._catchup_items()
        if scope.startswith("thread:"):
            thread = self.store.list_items(thread_root=scope.split(":", 1)[1], limit=100)
            return sorted(thread, key=lambda x: x.created_at)
        if scope.startswith("smart:"):
            from quill.apps.social.services import smartfolder as smartfolder_svc

            folder_id = scope.split(":", 1)[1]
            folders = {f.folder_id: f for f in self.store.list_folders(kind="smart")}
            folder = folders.get(folder_id)
            if folder:
                return smartfolder_svc.evaluate(self.store.list_items(limit=500), folder.rule)
        if scope.startswith("feed:"):
            account_id = scope.split(":", 1)[1]
            return self.store.list_items(account_id=account_id, limit=500)
        if scope.startswith("folder:"):
            folder_id = scope.split(":", 1)[1]
            account_ids = set(self._folder_feed_account_ids(folder_id))
            if not account_ids:
                return []
            return [it for it in self.store.list_items(limit=1000) if it.account_id in account_ids]
        return []

    def _catchup_items(self) -> list:
        from quill.apps.social.services import catchup as catchup_svc

        items = self.store.list_items(limit=500)
        items = catchup_svc.collapse_reposts(items)
        items = catchup_svc.collapse_cross_network(items)
        return items

    def _load_scope(self, scope: str, label: str) -> None:
        # Remember where we were in the scope we're leaving before switching.
        self._save_reading_position()
        self.current_scope = scope
        self.current_scope_label = label
        if scope.startswith("pub:"):
            self._load_publishing(scope, label)
            return
        if scope.startswith("gh:"):
            self._load_github(scope, label)
            return
        self._items = self._scope_items(scope)
        self._held = 0  # the whole scope is shown, arrivals included
        # Restore the last-read article (or first unread) for this scope.
        self._render_list(focus_index=self._reading_focus_index(scope))
        unread = sum(1 for it in self._items if not it.read)
        self.announcer.say(f"{label}. {len(self._items)} items, {unread} unread.", "normal")

    def _load_publishing(self, scope: str, label: str) -> None:
        self.list.DeleteAllItems()
        self._items = []
        if scope == "pub:drafts":
            drafts = self.store.list_drafts()
            for i, d in enumerate(drafts):
                preview = (d.text[:80] or "(empty)").replace("\n", " ")
                self.list.InsertItem(i, f"Draft: {preview}")
            self.announcer.say(f"{label}. {len(drafts)} drafts.", "normal")
            self._draft_rows = drafts
            return
        state = scope.split(":", 1)[1]
        plans = self.store.list_plans(state=state)
        for i, p in enumerate(plans):
            when = _fmt_ms(p.scheduled_for) if p.scheduled_for else "now"
            self.list.InsertItem(i, f"{p.network} -> {p.state}, {when}, retries {p.retry_count}")
        self.announcer.say(f"{label}. {len(plans)} items.", "normal")

    def _load_github(self, scope: str, label: str) -> None:
        """Render GitHub items as text rows (PRD 24.1).

        Backed by the deterministic MockGitHub so the collaboration surface is
        navigable out of the box; the live adapter plugs in behind the same
        interface. GitHub rows are not SocialItems, so item commands stay inert.
        """
        from quill.apps.social.adapters.github import MockGitHub

        self.list.DeleteAllItems()
        self._items = []
        gh = MockGitHub()
        try:
            if scope == "gh:notifications":
                objs = gh.notifications()
            elif scope == "gh:issues":
                objs = gh.issues("")
            elif scope == "gh:prs":
                objs = gh.pull_requests("")
            elif scope == "gh:discussions":
                objs = gh.discussions("")
            else:
                objs = gh.releases("")
        except AdapterError as exc:
            self.list.InsertItem(0, str(exc))
            self.announcer.say(str(exc), "normal")
            return
        for i, o in enumerate(objs):
            d = o.to_dict()
            num = d.get("number")
            title = d.get("title") or d.get("subject") or d.get("tag") or "(item)"
            state = d.get("state", "")
            labels = " ".join(d.get("labels", []) or [])
            head = f"#{num} " if num else ""
            tail = f" [{state}]" if state else ""
            row = f"{head}{title}{tail}{(' ' + labels) if labels else ''}".strip()
            self.list.InsertItem(i, row)
        self.announcer.say(f"{label}. {len(objs)} items.", "normal")

    def _row_texts(self, items: list) -> list[str]:
        """Each post's row, as the list reads it."""
        accounts = {a.account_id: a for a in self.store.list_accounts()}
        now = now_ms()
        return [
            render_row(
                it, self.profile, account=accounts.get(it.account_id), settings=self.a11y, now=now
            )
            or "(no text)"
            for it in items
        ]

    def _mark_unread_row(self, row: int, item) -> None:
        # Read state is spoken, never color-only (PRD 6.5); we still bold
        # unread rows for low-vision users as a secondary cue.
        font = self.list.GetFont()
        font.SetWeight(wx.FONTWEIGHT_NORMAL if item.read else wx.FONTWEIGHT_BOLD)
        self.list.SetItemFont(row, font)

    def _render_list(self, *, keep_selection: bool = False, focus_index: int | None = None) -> None:
        sel = self.list.GetFirstSelected() if keep_selection else -1
        self.list.DeleteAllItems()
        for i, (it, row) in enumerate(zip(self._items, self._row_texts(self._items), strict=True)):
            idx = self.list.InsertItem(i, row)
            if not it.read:
                self._mark_unread_row(idx, it)
        if self._items:
            if focus_index is not None and 0 <= focus_index < len(self._items):
                target = focus_index
            else:
                target = sel if 0 <= sel < len(self._items) else 0
            self.list.Select(target)
            self.list.Focus(target)

    # -- reading-position memory (plan xxx.md 1.5) ----------------------------

    _READER_POS_KEY = "__reader__"  # a stable pseudo-account for feed positions

    @staticmethod
    def _is_reader_scope(scope: str) -> bool:
        """Reader scopes render SocialItems (publishing/GitHub views don't)."""
        return not (scope.startswith("pub:") or scope.startswith("gh:"))

    def _save_reading_position(self) -> None:
        """Remember the focused article for the current scope, before leaving it."""
        scope = self.current_scope
        if not self._is_reader_scope(scope):
            return
        idx = self.list.GetFirstSelected()
        if 0 <= idx < len(self._items):
            self.store.set_position(
                ReadingPosition(
                    account_id=self._READER_POS_KEY,
                    feed=scope,
                    item_id=self._items[idx].item_id,
                )
            )

    def _reading_focus_index(self, scope: str) -> int | None:
        """Index to focus when opening ``scope``: last-read article, else first unread.

        Returns ``None`` when there is no remembered position and everything is
        read (so the caller's default of row 0 applies).
        """
        if not self._is_reader_scope(scope):
            return None
        pos = self.store.get_position(self._READER_POS_KEY, scope)
        if pos and pos.item_id:
            for i, it in enumerate(self._items):
                if it.item_id == pos.item_id:
                    return i
        for i, it in enumerate(self._items):
            if not it.read:
                return i  # first unread on a feed with no saved spot
        return None

    # -- selection + field navigation -----------------------------------------

    def _current_item(self):
        idx = self.list.GetFirstSelected()
        if 0 <= idx < len(self._items):
            return self._items[idx]
        return None

    def _on_item_selected(self, event) -> None:
        if self._closing:
            return
        self._field_index = 0
        item = self._current_item()
        if item is not None:
            self._show_details(item)
            # A refresh putting the reader on a neighbour is not the reader
            # opening it, so it is not marked read (FUX-06).
            if not item.read and not getattr(self, "_following", False):
                self.store.set_read(item.item_id, True)
                item.read = True
        if event:
            event.Skip()

    def _show_details(self, item) -> None:
        accounts = {a.account_id: a for a in self.store.list_accounts()}
        acct = accounts.get(item.account_id)
        lines = [
            f"Author: {item.author_display} {item.author_handle}",
            f"Network: {item.network}" + (f" ({acct.label})" if acct else ""),
            f"When: {_fmt_ms(item.created_at)}",
            f"Visibility: {item.visibility}",
        ]
        if item.content_warning:
            lines.append(f"Content warning: {item.content_warning}")
        if item.is_repost:
            lines.append(f"Boosted by {item.reblog_by}")
        if item.is_reply:
            lines.append("This is a reply.")
        lines.append("")
        lines.append(item.text)
        if item.media:
            lines.append("")
            for m in item.media:
                alt = m.alt_text or "(no alt text -- undescribed)"
                lines.append(f"Media ({m.kind}): {alt}")
        if item.poll:
            lines.append("")
            lines.append(
                f"Poll, {item.poll.total_votes} votes" + (", you voted" if item.poll.voted else "")
            )
            for opt in item.poll.options:
                lines.append(f"  {opt.title}: {opt.votes}")
        lines.append("")
        lines.append(
            f"Replies {item.reply_count}, boosts {item.reblog_count}, "
            f"favourites {item.favourite_count}"
        )
        if item.missing_alt_count:
            lines.append(f"Accessibility: {item.missing_alt_count} media without alt text.")
        self.details.SetValue("\n".join(lines))

    def _announce_field(self, delta: int) -> None:
        item = self._current_item()
        if item is None:
            return
        accounts = {a.account_id: a for a in self.store.list_accounts()}
        pairs = read_fields(
            item, self.profile, account=accounts.get(item.account_id), settings=self.a11y
        )
        if not pairs:
            return
        self._field_index = (self._field_index + delta) % len(pairs)
        label, value = pairs[self._field_index]
        self.announcer.say(f"{label}: {value}", "normal", interrupt=True)
