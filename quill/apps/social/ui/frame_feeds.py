"""Social frame feeds."""

from __future__ import annotations

from pathlib import Path

import wx

from quill.apps.social.model import (
    Folder,
)
from quill.apps.social.services import opml_io
from quill.apps.social.services import subscriptions as subs_svc
from quill.apps.social.ui.reader_dialogs import AddFeedDialog, NewFolderDialog
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


class SocialFeedsMixin:
    # -- feed reader commands -------------------------------------------------

    def cmd_add_feed(self) -> None:
        """Subscribe to a feed by URL or by autodiscovery from a site URL."""
        folders = self.store.list_folders(kind="manual")
        dlg = AddFeedDialog(self, folders)
        if show_modal_dialog(dlg, dlg.GetTitle()) != wx.ID_OK or not dlg.result_url:
            dlg.Destroy()
            return
        url, title, site, folder_id = (
            dlg.result_url,
            dlg.result_title,
            dlg.result_site,
            dlg.result_folder_id,
        )
        dlg.Destroy()
        try:
            sub = subs_svc.subscribe(
                self.store, url, title=title, site_url=site, folder_id=folder_id
            )
        except Exception as exc:  # noqa: BLE001 - surface any store/validation error
            self.announcer.error(f"Could not subscribe: {exc}")
            return
        self._refresh_from_network(announce=False)
        self._populate_nav()
        node = self._nav_nodes.get(f"feed:{sub.account_id}")
        if node:
            self.nav.SelectItem(node)
        self.announcer.say(f"Subscribed to {sub.title}.", "normal")

    def cmd_new_folder(self) -> None:
        """Create a folder, optionally nested under another (any depth)."""
        folders = self.store.list_folders(kind="manual")
        dlg = NewFolderDialog(self, folders)
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_name:
            self.store.put_folder(
                Folder(name=dlg.result_name, parent_id=dlg.result_parent_id, kind="manual")
            )
            self._populate_nav()
            self.announcer.say(f"Created folder {dlg.result_name}.", "normal")
        dlg.Destroy()

    def cmd_new_smart_folder(self) -> None:
        """Create a smart folder / saved search over cached articles."""
        from quill.apps.social.ui.feeds import SmartFolderDialog

        dlg = SmartFolderDialog(self)
        try:
            if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_rule:
                folder = self.store.put_folder(
                    Folder(name=dlg.result_name, kind="smart", rule=dlg.result_rule)
                )
                self._populate_nav()
                node = self._nav_nodes.get(f"smart:{folder.folder_id}")
                if node:
                    self.nav.SelectItem(node)
                self.announcer.say(f"Created smart folder {folder.name}.", "normal")
        finally:
            dlg.Destroy()

    def _selected_smart_folder(self):
        """The Folder for the currently selected smart-folder scope, or None."""
        scope = self.current_scope
        if not scope.startswith("smart:"):
            return None
        folder_id = scope.split(":", 1)[1]
        return next(
            (f for f in self.store.list_folders(kind="smart") if f.folder_id == folder_id),
            None,
        )

    def cmd_edit_smart_folder(self) -> None:
        """Edit the selected smart folder's name and conditions."""
        from quill.apps.social.ui.feeds import SmartFolderDialog

        folder = self._selected_smart_folder()
        if folder is None:
            self.announcer.error("Select a smart folder to edit it.")
            return
        dlg = SmartFolderDialog(
            self, name=folder.name, rule=folder.rule, folder_id=folder.folder_id
        )
        try:
            if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_rule:
                folder.name = dlg.result_name
                folder.rule = dlg.result_rule
                self.store.put_folder(folder)
                self._populate_nav()
                self.announcer.say(f"Updated smart folder {folder.name}.", "normal")
        finally:
            dlg.Destroy()

    def cmd_delete_smart_folder(self) -> None:
        """Delete the selected smart folder (its matched articles are untouched)."""
        folder = self._selected_smart_folder()
        if folder is None:
            self.announcer.error("Select a smart folder to delete it.")
            return
        if (
            show_message_box(
                f"Delete smart folder {folder.name}? Your articles are not affected.",
                "Delete smart folder",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            != wx.YES
        ):
            return
        self.store.delete_folder(folder.folder_id)
        self.current_scope = "home:all"
        self._populate_nav()
        self.announcer.say(f"Deleted smart folder {folder.name}.", "normal")

    def _scope_account_ids(self) -> list[str] | None:
        """The feed account ids the current scope covers (None = everything)."""
        scope = self.current_scope
        if scope.startswith("feed:"):
            return [scope.split(":", 1)[1]]
        if scope.startswith("folder:"):
            return self._folder_feed_account_ids(scope.split(":", 1)[1])
        return None

    def cmd_mark_all_read(self) -> None:
        """Mark every item in the current scope read; keep focus; offer undo."""
        if self.current_scope.startswith("thread:"):  # just this conversation
            changed = [it.item_id for it in self._items if not it.read]
            self.store.set_read_bulk(changed, read=True)
        else:
            changed = self.store.mark_all_read(account_ids=self._scope_account_ids())
        self._undo_mark = changed
        for it in self._items:
            it.read = True
        self._render_list(keep_selection=True)
        self._refresh_feed_counts()
        if changed:
            self.announcer.say(
                f"Marked {len(changed)} items as read. Press Control Z to undo.",
                "normal",
                interrupt=True,
            )
        else:
            self.announcer.say("Nothing to mark read.", "normal", interrupt=True)

    def cmd_undo_mark(self) -> None:
        """Reverse the last bulk mark-all-read."""
        if not self._undo_mark:
            self.announcer.say("Nothing to undo.", "normal")
            return
        ids = self._undo_mark
        self._undo_mark = []
        self.store.set_read_bulk(ids, read=False)
        restored = set(ids)
        for it in self._items:
            if it.item_id in restored:
                it.read = False
        self._render_list(keep_selection=True)
        self._refresh_feed_counts()
        self.announcer.say(f"Undo. {len(ids)} items marked unread.", "normal", interrupt=True)

    def _ensure_folder_path(self, path: list[str]) -> str:
        """Find or create the nested manual folders for ``path``; return leaf id.

        Supports arbitrarily deep nesting so OPML folders-of-folders round-trip.
        """
        if not path:
            return ""
        existing = self.store.list_folders(kind="manual")
        parent_id = ""
        for name in path:
            match = next((f for f in existing if f.name == name and f.parent_id == parent_id), None)
            if match is None:
                match = self.store.put_folder(Folder(name=name, parent_id=parent_id, kind="manual"))
                existing.append(match)
            parent_id = match.folder_id
        return parent_id

    def cmd_import_opml(self) -> None:
        """Import a nested OPML subscription list, recreating its folder tree."""
        with wx.FileDialog(
            self,
            "Import OPML",
            wildcard="OPML files (*.opml;*.xml)|*.opml;*.xml|All files (*.*)|*.*",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fd:
            if show_modal_dialog(fd, fd.GetTitle()) != wx.ID_OK:
                return
            path = fd.GetPath()
        try:
            text = Path(path).read_text(encoding="utf-8", errors="replace")
            feeds = opml_io.parse_opml(text)
        except (OSError, opml_io.OpmlError) as exc:
            self.announcer.error(f"Could not read OPML: {exc}")
            return
        added = 0
        for feed in feeds:
            if subs_svc.find_by_url(self.store, feed.feed_url) is not None:
                continue
            folder_id = self._ensure_folder_path(feed.folder_path)
            subs_svc.subscribe(
                self.store,
                feed.feed_url,
                title=feed.title,
                site_url=feed.site_url,
                folder_id=folder_id,
                tags=feed.categories,
            )
            added += 1
        self._refresh_from_network(announce=False)
        self._populate_nav()
        self.announcer.say(
            f"Imported {added} new feed(s) from {len(feeds)} in the OPML file.", "normal"
        )

    def cmd_export_opml(self) -> None:
        """Export all subscriptions as nested OPML."""
        subs = subs_svc.list_subscriptions(self.store)
        if not subs:
            self.announcer.error("No feeds to export.")
            return
        folders = {f.folder_id: f for f in self.store.list_folders(kind="manual")}

        def path_for(folder_id: str) -> list[str]:
            parts: list[str] = []
            fid = folder_id
            seen: set[str] = set()
            while fid and fid in folders and fid not in seen:
                seen.add(fid)
                parts.append(folders[fid].name)
                fid = folders[fid].parent_id
            return list(reversed(parts))

        entries = [
            opml_io.OpmlFeedEntry(
                title=s.title,
                feed_url=s.feed_url,
                site_url=s.site_url,
                folder_path=path_for(s.folder_id),
                categories=list(s.tags),
            )
            for s in subs
        ]
        xml = opml_io.export_opml(entries)
        with wx.FileDialog(
            self,
            "Export OPML",
            defaultFile="quill-social-feeds.opml",
            wildcard="OPML files (*.opml)|*.opml",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as fd:
            if show_modal_dialog(fd, fd.GetTitle()) != wx.ID_OK:
                return
            target = fd.GetPath()
        self._write_opml(target, xml, len(entries))

    def _write_opml(self, target: str, xml: str, count: int) -> bool:
        """Write the OPML; say how many feeds went to which file in which folder (FUX-04)."""
        from quill.core.action_feedback import written_result

        try:
            Path(target).write_text(xml, encoding="utf-8")
        except OSError as exc:
            self.announcer.error(f"Could not write OPML: {exc}")
            return False
        noun = "feed" if count == 1 else "feeds"
        self.announcer.say(written_result(f"Exported {count} {noun}", target), "normal")
        return True

    def cmd_configure_feed(self) -> None:
        """Open per-feed settings (cadence, retention, toggles, keyword rules)."""
        from quill.apps.social.ui.feeds import FeedConfigDialog

        scope = self.current_scope
        if not scope.startswith("feed:"):
            self.announcer.error("Select a feed in the navigation tree to configure it.")
            return
        account_id = scope.split(":", 1)[1]
        sub = subs_svc.get_subscription(self.store, account_id)
        if sub is None:
            self.announcer.error("That feed is no longer subscribed.")
            return
        dlg = FeedConfigDialog(self, sub)
        try:
            if (
                show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK
                and dlg.result_subscription is not None
            ):
                subs_svc.save_subscription(self.store, dlg.result_subscription)
                # A renamed feed also renames its account label in the tree.
                acct = self.store.get_account(account_id)
                if acct is not None and dlg.result_subscription.title:
                    acct.local_alias = dlg.result_subscription.title
                    self.store.put_account(acct)
                self._populate_nav()
                self.announcer.say(f"Saved settings for {dlg.result_subscription.title}.", "normal")
        finally:
            dlg.Destroy()

    def cmd_unsubscribe(self) -> None:
        """Unsubscribe from the currently selected feed."""
        scope = self.current_scope
        if not scope.startswith("feed:"):
            self.announcer.error("Select a feed in the navigation tree to unsubscribe.")
            return
        account_id = scope.split(":", 1)[1]
        sub = subs_svc.get_subscription(self.store, account_id)
        name = sub.title if sub else "this feed"
        if (
            show_message_box(
                f"Unsubscribe from {name}? Its cached items will be removed.",
                "Unsubscribe",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                self,
            )
            != wx.YES
        ):
            return
        subs_svc.unsubscribe(self.store, account_id)
        self._populate_nav()
        self.announcer.say(f"Unsubscribed from {name}.", "normal")

    # -- listen to my queue (in-app article TTS) ------------------------------

    def _ensure_queue_reader(self):
        """Lazily build the listen-queue reader with the best available voice.

        Returns None when no speech engine is present, so the commands can say so
        rather than fail. The content voice is a separate audio path from the
        screen reader (plan xxx.md 3.21), and completion is marshalled to the UI
        thread with wx.CallAfter so auto-advance is thread-safe.
        """
        from quill.apps.social.services import listen as listen_svc

        if getattr(self, "_queue_reader", None) is not None:
            return self._queue_reader
        try:
            from quill.apps.social.services.tts_player import Sapi5Player

            if not Sapi5Player.available():
                return None
            player = Sapi5Player(call_soon=wx.CallAfter)
        except Exception:  # noqa: BLE001 - any engine failure means unavailable
            return None
        self._queue_reader = listen_svc.QueueReader(
            player=player,
            announce=lambda text: self.announcer.say(text, "normal", interrupt=True),
        )
        return self._queue_reader

    def cmd_listen_start(self) -> None:
        """Build a listen queue from the current view's unread items and play."""
        from quill.apps.social.services import listen as listen_svc

        reader = self._ensure_queue_reader()
        if reader is None:
            self.announcer.error("Read-aloud is not available on this system.")
            return
        unread = [it for it in self._items if not getattr(it, "read", True)]
        source = unread or self._items
        names = {a.account_id: a.label for a in self.store.list_accounts()}
        queue = listen_svc.queue_from_items(source, feed_names=names)
        if not queue:
            self.announcer.say("Nothing to listen to in this view.", "normal")
            return
        reader.load(queue)
        reader.play()
        self.announcer.say(f"Listening to {len(queue)} article(s).", "normal", interrupt=True)

    def cmd_listen_toggle(self) -> None:
        reader = getattr(self, "_queue_reader", None)
        if reader is None:
            self.cmd_listen_start()
            return
        reader.toggle()

    def cmd_listen_next(self) -> None:
        reader = getattr(self, "_queue_reader", None)
        if reader is not None:
            reader.next_article()

    def cmd_listen_prev(self) -> None:
        reader = getattr(self, "_queue_reader", None)
        if reader is not None:
            reader.prev_article()

    def cmd_listen_stop(self) -> None:
        reader = getattr(self, "_queue_reader", None)
        if reader is not None:
            reader.stop()
