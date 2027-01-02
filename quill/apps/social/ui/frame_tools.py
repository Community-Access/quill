"""Social frame tools."""

from __future__ import annotations

import wx

from quill.apps.social.ui.commands import Command
from quill.apps.social.ui.reader_dialogs import HelpDialog, TextReportDialog
from quill.ui.dialog_contract import show_modal_dialog


class SocialToolsMixin:
    # -- analytics, safety, AI, ecosystem (PRD 33, 27, 21, 20) ----------------

    def cmd_analytics(self) -> None:
        """Show measured metrics as accessible data tables (PRD 33.2)."""
        from quill.apps.social.services import analytics as analytics_svc

        all_items = self.store.list_items(limit=1000)
        own = [it for it in all_items if "you" in it.author_handle.lower()]
        report = analytics_svc.compute_metrics(own, all_items, plans=self.store.list_plans())
        blocks = [analytics_svc.to_markdown(t) for t in report.tables()]
        self._show_text("Insights", "\n\n".join(blocks))
        self.announcer.say(
            f"Insights. {report.posts_sent} posts sent, "
            f"{report.replies_received} replies received.",
            "normal",
        )

    def cmd_safety_center(self) -> None:
        """Open the unified Safety Center (PRD 27.1)."""
        from quill.apps.social.ui.manage import SafetyCenterDialog

        self._modal(SafetyCenterDialog(self, self.store))
        self.announcer.say("Safety Center closed.", "normal")

    def cmd_notification_policies(self) -> None:
        """Open the notification policy editor (PRD 25)."""
        from quill.apps.social.ui.manage import NotificationPoliciesDialog

        self._modal(NotificationPoliciesDialog(self, self.store))

    def cmd_plugins(self) -> None:
        """Open the plugin manager (PRD 34)."""
        from quill.apps.social.ui.manage import PluginManagerDialog

        self._modal(PluginManagerDialog(self, self.store))

    def cmd_outbox(self) -> None:
        """Open the offline outbox (PRD 32)."""
        from quill.apps.social.ui.manage import OutboxDialog

        self._modal(OutboxDialog(self, self.store))

    def cmd_drafts(self) -> None:
        """Manage drafts; open a chosen draft in the composer (PRD 15.2)."""
        from quill.apps.social.ui.studio import DraftsDialog

        dlg = DraftsDialog(self, self.store)
        show_modal_dialog(dlg, dlg.GetTitle())
        chosen = getattr(dlg, "chosen_draft_id", None)
        dlg.Destroy()
        if chosen:
            self._open_composer_for_draft(chosen)

    def cmd_agenda(self) -> None:
        """Open the accessible publishing calendar (PRD 18.5)."""
        from quill.apps.social.ui.studio import AgendaDialog

        self._modal(AgendaDialog(self, self.store))

    def cmd_queue_schedule(self) -> None:
        """Edit a posting queue schedule (PRD 18.4)."""
        from quill.apps.social.ui.studio import QueueScheduleDialog

        self._modal(QueueScheduleDialog(self, self.store))

    def cmd_approvals(self) -> None:
        """Open the approvals workflow (PRD 18.8)."""
        from quill.apps.social.ui.studio import ApprovalsDialog

        self._modal(ApprovalsDialog(self, self.store))

    def cmd_play_media(self) -> None:
        """Play the focused post's media in the accessible player (PRD 19)."""
        from quill.apps.social.ui.media_player import MediaPlayerDialog

        item = self._current_item()
        if item is None or not item.media:
            self.announcer.say("This post has no media to play.", "normal")
            return
        self._modal(MediaPlayerDialog(self, item.media))

    def _open_composer_for_draft(self, draft_id: str) -> None:
        from quill.apps.social.ui.composer import ComposerDialog

        draft = self.store.get_draft(draft_id)
        if draft is None:
            return
        accounts = self.store.list_accounts(include_paused=False)
        caps = {a.account_id: self.caps.get(a.account_id, a.network) for a in accounts}
        dlg = ComposerDialog(self, accounts, caps, store=self.store)
        try:
            dlg.editor.SetValue(draft.text)
            if draft.content_warning:
                dlg.cw.SetValue(draft.content_warning)
            dlg.thread_mode.SetValue(draft.thread_mode)
        except Exception:
            pass
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.result_draft:
            self.store.delete_draft(draft_id)
            self._handle_compose_result(
                dlg.result_action,
                dlg.result_draft,
                schedule_at=getattr(dlg, "result_schedule_at", None),
            )
        dlg.Destroy()

    def _modal(self, dlg) -> None:
        """Show a dialog modally and destroy it. Central so teardown is uniform."""
        try:
            show_modal_dialog(dlg, dlg.GetTitle())
        finally:
            dlg.Destroy()

    def cmd_summarize_feed(self) -> None:
        """AI summary of the visible feed that always lists its sources (PRD 12.6)."""
        from quill.apps.social.services.ai import understand as ai_understand

        if not self._items:
            self.announcer.error("Nothing to summarize here.")
            return
        summary = ai_understand.summarize(self._items[:25])
        text = (
            f"{summary.text}\n\nSources: {len(summary.sources)} posts. "
            "AI output is a draft; every source is listed and inspectable."
        )
        self._show_text("Summary", text)
        self.announcer.say(summary.text[:200], "normal", interrupt=True)

    def cmd_accessibility_check(self) -> None:
        """Run the accessibility assistant on the focused post (PRD 21.5)."""
        from quill.apps.social.services.ai import accessibility as ai_a11y

        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post first.")
            return
        issues = ai_a11y.check_item(item)
        if not issues:
            self.announcer.say("No accessibility issues found on this post.", "normal")
            self._show_text("Accessibility check", "No issues found.")
            return
        lines = [
            f"{i.severity.upper()}: {i.message}"
            + (f"\n  Suggestion: {i.suggestion}" if i.suggestion else "")
            for i in issues
        ]
        self._show_text("Accessibility check", "\n".join(lines))
        self.announcer.say(
            f"{len(issues)} accessibility issue(s). " + issues[0].message, "normal", interrupt=True
        )

    def cmd_send_to_quill(self) -> None:
        """Export the focused post or its conversation to QUILL markdown (PRD 20.1)."""
        from quill.apps.social.services import ecosystem as ecosystem_svc

        item = self._current_item()
        if item is None:
            self.announcer.error("Select a post first.")
            return
        thread = self.store.list_items(
            thread_root=item.thread_root or item.remote_id, limit=100
        ) or [item]
        thread = sorted(thread, key=lambda x: x.created_at)
        intent = ecosystem_svc.send_to_quill(thread, title=f"Thread by {item.author_display}")
        export_dir = self.data_dir / "exports"
        export_dir.mkdir(exist_ok=True)
        path = export_dir / f"{item.item_id}.md"
        try:
            path.write_text(intent.markdown, encoding="utf-8")
        except OSError as exc:
            self.announcer.error(f"Could not save the thread for QUILL: {exc.strerror or exc}.")
            return
        # Said once the file is written, by folder rather than a whole path read
        # aloud (FUX-04); the file's own name is an id, so the window that
        # follows carries it and the full path for anyone who needs them.
        self.announcer.say(f"Saved the thread for QUILL in {path.parent.name}.", "normal")
        self._show_text(
            "Send to QUILL", f"{intent.describe()}\n\nSaved to:\n{path}\n\n" + intent.markdown
        )

    def _show_text(self, title: str, text: str) -> None:
        with TextReportDialog(self, title, text) as dialog:
            show_modal_dialog(dialog, dialog.GetTitle())

    def cmd_command_center(self) -> None:
        from quill.apps.social.ui.commands import CommandPalette

        commands = self._build_commands()
        dlg = CommandPalette(self, commands)
        if show_modal_dialog(dlg, dlg.GetTitle()) == wx.ID_OK and dlg.chosen():
            dlg.Destroy()
            dlg.chosen().handler()
            return
        dlg.Destroy()

    def cmd_where_am_i(self) -> None:
        from quill.apps.social.whereami import WhereAmI

        item = self._current_item()
        idx = self.list.GetFirstSelected()
        acct = None
        if item:
            acct = self.store.get_account(item.account_id)
        w = WhereAmI(
            workspace="Personal",
            account=acct.label if acct else "",
            network=item.network if item else "",
            feed=self.current_scope_label,
            position=idx + 1 if idx >= 0 else 0,
            total=len(self._items),
            unread=sum(1 for it in self._items if not it.read),
            sort_state="newest first",
            post_type=(
                "reply"
                if item and item.is_reply
                else "boost"
                if item and item.is_repost
                else "post"
            )
            if item
            else "",
            visibility=item.visibility if item else "",
            media_state=(f"{len(item.media)} media" if item and item.media else ""),
            moderation_state=(
                ", ".join(item.moderation_labels) if item and item.moderation_labels else ""
            ),
        )
        text = w.announce()
        self.announcer.say(text, "normal", interrupt=True)
        self.SetStatusText(text)

    def cmd_help(self) -> None:
        with HelpDialog(self, self.keymap) as dialog:
            show_modal_dialog(dialog, dialog.GetTitle())

    def cmd_open_doc(self, stem: str) -> None:
        """Open one of the bundled documents in the browser, and say so.

        Announced either way: a document that opens in a *different* window is
        otherwise indistinguishable from a menu item that did nothing, which is
        exactly how the missing user guide went unnoticed for so long.
        """
        from quill.apps.social.ui.docs import DOC_TITLES, open_doc

        title = DOC_TITLES.get(stem, stem)
        if open_doc(stem) is None:
            message = f"{title} is not installed with this copy of QUILL Social."
            self.announcer.say(message, "normal", interrupt=True)
            self.SetStatusText(message)
            return
        message = f"Opening {title} in your browser."
        self.announcer.say(message, "normal", interrupt=True)
        self.SetStatusText(message)

    def _build_commands(self) -> list[Command]:
        has_item = self._current_item() is not None
        km = self.keymap
        back_up_family, restore_family = self._family_backup_handlers()
        commands = [
            Command(
                "compose",
                "New post",
                self.cmd_compose,
                synonyms=["write", "toot", "skeet"],
                shortcut=km.chord_for("compose"),
            ),
            Command(
                "reply",
                "Reply",
                self.cmd_reply,
                is_available=lambda: has_item,
                unavailable_reason="Select a post to reply to.",
                shortcut=km.chord_for("reply"),
            ),
            Command(
                "quote",
                "Quote post",
                self.cmd_quote,
                is_available=lambda: has_item,
                unavailable_reason="Select a post to quote.",
                shortcut=km.chord_for("quote"),
            ),
            Command(
                "repost",
                "Boost / repost",
                self.cmd_repost,
                is_available=lambda: has_item,
                shortcut=km.chord_for("repost"),
            ),
            Command(
                "favourite",
                "Favourite",
                self.cmd_favourite,
                is_available=lambda: has_item,
                shortcut=km.chord_for("favourite"),
            ),
            Command(
                "bookmark",
                "Bookmark",
                self.cmd_bookmark,
                is_available=lambda: has_item,
                shortcut=km.chord_for("bookmark"),
            ),
            Command(
                "open_conversation",
                "Open conversation",
                self.cmd_open_conversation,
                is_available=lambda: has_item,
                shortcut=km.chord_for("open_conversation"),
            ),
            Command("catchup", "Catch up", self.cmd_catchup, synonyms=["digest"]),
            Command(
                "accessibility_check",
                "Accessibility check",
                self.cmd_accessibility_check,
                is_available=lambda: has_item,
                synonyms=["a11y", "alt text", "audit"],
            ),
            Command(
                "send_to_quill",
                "Send to QUILL",
                self.cmd_send_to_quill,
                is_available=lambda: has_item,
                synonyms=["export", "document"],
            ),
            Command(
                "summarize_feed",
                "Summarize this feed",
                self.cmd_summarize_feed,
                synonyms=["ai", "summary", "digest"],
            ),
            Command(
                "analytics",
                "Insights and analytics",
                self.cmd_analytics,
                synonyms=["metrics", "stats"],
            ),
            Command(
                "safety_center",
                "Safety center",
                self.cmd_safety_center,
                synonyms=["moderation", "filters", "mute", "block"],
            ),
            Command(
                "notification_policies",
                "Notification policies",
                self.cmd_notification_policies,
                synonyms=["quiet hours", "digest"],
            ),
            Command("plugins", "Plugins", self.cmd_plugins, synonyms=["extensions", "add-ons"]),
            Command("outbox", "Outbox", self.cmd_outbox, synonyms=["offline", "pending"]),
            Command("drafts", "Drafts", self.cmd_drafts, synonyms=["saved posts"]),
            Command(
                "agenda",
                "Agenda / calendar",
                self.cmd_agenda,
                synonyms=["schedule", "calendar", "queue"],
            ),
            Command(
                "queue_schedule",
                "Queue schedule",
                self.cmd_queue_schedule,
                synonyms=["posting times", "slots"],
            ),
            Command("approvals", "Approvals", self.cmd_approvals, synonyms=["review", "workflow"]),
            Command(
                "play_media",
                "Play media",
                self.cmd_play_media,
                is_available=lambda: bool(
                    has_item and self._current_item() and self._current_item().media
                ),
                synonyms=["audio", "video", "player"],
            ),
            Command("refresh", "Refresh", self.cmd_refresh, shortcut=km.chord_for("refresh")),
            Command("search", "Search", self.cmd_focus_search, shortcut=km.chord_for("search")),
            Command(
                "where_am_i",
                "Where am I",
                self.cmd_where_am_i,
                synonyms=["context"],
                shortcut=km.chord_for("where_am_i"),
            ),
            Command("add_account", "Add account", lambda: self._on_add_account(None)),
            Command("family_backup", "Back Up Family Settings", back_up_family),
            Command("family_restore", "Restore Family Settings", restore_family),
            Command("preferences", "Preferences", lambda: self._on_preferences(None)),
            Command(
                "check_updates",
                "Check for Updates...",
                lambda: self.check_product_updates("social"),
            ),
            Command("help", "Help", self.cmd_help, shortcut=km.chord_for("help")),
        ]
        commands += self._scribe_commands(km, Command)
        # Every command the keymap binds shows its key here as on the menu.
        for command in commands:
            command.shortcut = command.shortcut or km.chord_for(command.command_id)
        for command_id, label, handler in self._AI_ROWS:
            if command_id:
                commands.append(
                    Command(
                        command_id,
                        label.replace("&", ""),
                        getattr(self, handler),
                        shortcut=km.chord_for(command_id),
                    )
                )
        return commands
