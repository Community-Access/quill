"""Bulk and per-show actions for the Podcast Manager (1.1.0).

Two groups of handlers that grew out of ``manager_dialog.py`` and are better
read on their own:

**Bulk actions.** The episode list has always allowed a multiple selection --
it is a plain report-mode ``wx.ListCtrl`` -- but nothing ever read past the
first row, so selecting forty episodes and choosing Add to Queue queued
exactly one. :meth:`_selected_rows` is what the bulk actions read, and they
appear in the context menu only when more than one row is selected, so an
ordinary right-click is not padded with "1 episode" variants.

**Per-show actions.** Play next unplayed, the Auto-Queue and announcement
toggles, Mark All as Played, feed credentials, and the per-podcast settings
dialog. These are the actions the Quick Actions table
(``manager_menus.show_actions``) dispatches to; keeping them beside each other
means the table and its handlers can be read together.

Mixed into ``PodcastManagerDialog``; touches only attributes that class owns.
"""

from __future__ import annotations

from quill.core.podcasts.inbox import in_inbox
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.sorting import sort_episodes


class ManagerActionsMixin:
    """Multi-selection bulk actions and the 1.1.0 per-show actions."""

    def _selected_rows(self) -> list[tuple[int, PodcastShow, PodcastEpisode]]:
        """Every selected row as ``(index, show, episode)``, in list order.

        The episode list has always allowed a multiple selection -- it is a
        plain report-mode ListCtrl -- but nothing ever read more than the
        first row, so selecting forty episodes and choosing Add to Queue
        queued exactly one. This is what the bulk actions read.
        """
        rows: list[tuple[int, PodcastShow, PodcastEpisode]] = []
        index = self._episodes.GetFirstSelected()
        while index != -1:
            if 0 <= index < len(self._current_episodes):
                show = self._show_for_selected_episode(index)
                if show is not None:
                    rows.append((index, show, self._current_episodes[index]))
            index = self._episodes.GetNextSelected(index)
        return rows

    def _append_bulk_episode_items(self, menu: object, count: int) -> None:
        """Actions that act on the whole selection, above the single-episode
        ones. Only present when more than one row is selected, so a normal
        right-click menu is not padded with "1 episode" variants."""
        from quill.ui.podcasts.feature_rows import area_on

        wx = self._wx
        if area_on(self, "queue"):
            queue_item = menu.Append(wx.ID_ANY, f"Add {count} Episodes to &Queue")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_queue(), queue_item)
        if area_on(self, "downloads"):
            download_item = menu.Append(wx.ID_ANY, f"&Download {count} Episodes")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_download(), download_item)
        played_item = menu.Append(wx.ID_ANY, f"Mark {count} Episodes as &Played")
        menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_mark_played(), played_item)
        rows = self._selected_rows()
        if any(episode.played for _index, _show, episode in rows):
            # The undo for a bulk Mark as Played, and the "keep these" half of
            # select all, deselect, invert (earshot.md E5).
            unplayed = menu.Append(wx.ID_ANY, f"Mark {count} Episodes as &Unplayed")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_mark_unplayed(), unplayed)
        # Filing is the Inbox's whole job, and triage happens a handful of
        # episodes at a time -- so this is the one bulk action the Inbox
        # actually needed, and the one it did not have. Offered only when
        # something in the selection is routed there, since filing an episode
        # of a show that never reaches the Inbox files it nowhere.
        if area_on(self, "inbox") and any(
            in_inbox(self._library, show) for _index, show, _episode in rows
        ):
            file_item = menu.Append(wx.ID_ANY, f"F&ile {count} Episodes to Inbox Folder...")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_file_to_inbox(), file_item)
        if area_on(self, "playlists"):
            playlist_item = menu.Append(wx.ID_ANY, f"Add {count} Episodes to Play&list...")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_add_to_playlist(), playlist_item)
        if any(episode.downloaded_path for _index, _show, episode in rows):
            remove_item = menu.Append(wx.ID_ANY, f"&Remove {count} Downloaded Copies")
            menu.Bind(wx.EVT_MENU, lambda _e: self._on_bulk_remove_download(), remove_item)
        menu.AppendSeparator()

    def _on_bulk_queue(self) -> None:
        from quill.core.podcasts import queue as queue_ops
        from quill.ui.podcasts.queue_from_inbox import listener_adds, show_result

        rows = self._selected_rows()
        with listener_adds(self, self._library) as from_inbox:
            added = sum(
                1
                for _index, show, episode in rows
                if queue_ops.add_to_queue(self._library, show.id, episode.guid)
            )
        self._on_library_changed()
        show_result(self, from_inbox)
        skipped = len(rows) - added
        message = f"Added {added} episode(s) to the Play Queue"
        if skipped:
            message += f"; {skipped} already queued"
        self._announce(message)

    def _on_bulk_download(self) -> None:
        from quill.ui.podcasts.manager_lookups import download_id
        from quill.ui.podcasts.show_actions import enqueue_episode_download

        queued = 0
        for _index, show, episode in self._selected_rows():
            if episode.downloaded_path:
                continue
            item_id = download_id(show, episode)
            if self._download_queue.get(item_id) is not None:
                continue
            enqueue_episode_download(
                self._download_queue, self._download_root, show, episode, item_id=item_id
            )
            queued += 1
        self._announce(
            f"Downloading {queued} episode(s)"
            if queued
            else "Nothing to download: all of those are already downloaded or in progress"
        )
        self._refresh_episode_list()

    def _on_bulk_mark_played(self) -> None:
        from quill.core.podcasts import retention
        from quill.core.podcasts.position_sync import mark_played

        rows = self._selected_rows()
        changed = 0
        for _index, show, episode in rows:
            if not episode.played:
                mark_played(episode)
                retention.on_episode_played(self._library, show, episode)
                changed += 1
        if not changed:
            self._announce("Those episodes were already played.")
            return
        self._on_library_changed()
        self._refresh_episode_list()
        self._announce(f"Marked {changed} episode(s) as played")

    def _on_bulk_mark_unplayed(self) -> None:
        """Mark every selected played episode unplayed, stamped so it travels.

        It does not put anything back into the Inbox: clearing the Inbox was a
        decision of its own, and marking unplayed is not a request to undo it.
        """
        from quill.core.podcasts.position_sync import mark_played

        changed = 0
        for _index, _show, episode in self._selected_rows():
            if episode.played:
                mark_played(episode, False)
                changed += 1
        if not changed:
            self._announce("Those episodes were already unplayed.")
            return
        self._on_library_changed()
        self._refresh_episode_list()
        self._announce(f"Marked {changed} episode(s) as unplayed")

    def _on_bulk_file_to_inbox(self) -> None:
        """File the whole selection into one Inbox folder, chosen once.

        One picker for the selection rather than one per episode: being asked
        the same question forty times is how a bulk action stops being one.
        """
        from quill.core.podcasts import inbox as inbox_ops
        from quill.ui.podcasts.folder_picker_dialog import FolderPickerDialog

        rows = [
            (show, episode)
            for _index, show, episode in self._selected_rows()
            if in_inbox(self._library, show)
        ]
        if not rows:
            self._announce("None of those podcasts route to the Inbox.")
            return
        picker = FolderPickerDialog(
            self.dialog,
            title=f"File {len(rows)} Episodes to Inbox Folder",
            scope="inbox",
            folders_provider=lambda: list(self._library.inbox_folders),
            create_folder=lambda name, parent_id: inbox_ops.add_inbox_folder(
                self._library, name, parent_folder_id=parent_id
            ),
            rename_folder=lambda folder_id, name: inbox_ops.rename_inbox_folder(
                self._library, folder_id, name
            ),
            delete_folder=lambda folder_id: inbox_ops.delete_inbox_folder(self._library, folder_id),
            top_level_label="Inbox (top level)",
            announce_cb=self._announce,
        )
        result = picker.show()
        if not result.confirmed:
            return
        filed, remembered = inbox_ops.file_episodes(self._library, rows, result.folder_id)
        self._on_library_changed()
        self.refresh_tree()
        message = f"Filed {filed} episode(s)"
        if remembered:
            # Said once per show that gained a default, not once per episode.
            names = ", ".join(sorted(set(remembered)))
            message += f". Future episodes of {names} will file here automatically"
        self._announce(message)

    def _pick_manual_playlist(self, count: int) -> object | None:
        """Ask once which manual playlist the selection goes to.

        Manual playlists only: a Smart Playlist re-asks its own question every
        time it is opened, so adding episodes to one by hand would be putting
        them somewhere the next refresh takes them straight back out of.
        """
        wx = self._wx
        manual = sorted(
            (p for p in self._library.playlists if p.kind == "manual"),
            key=lambda p: p.name.casefold(),
        )
        choices = [p.name for p in manual] + ["New Playlist..."]
        with wx.SingleChoiceDialog(  # dialog_button_contract: exempt
            self.dialog,
            f"Add {count} episodes to which playlist?",
            "Add to Playlist",
            choices,
        ) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return None
            index = dialog.GetSelection()
        if index == len(manual):
            from quill.core.podcasts.models import Playlist
            from quill.core.podcasts.playlists import new_playlist_id

            name = self._prompt_playlist_name("New Playlist")
            if not name:
                return None
            return Playlist(id=new_playlist_id(), name=name, kind="manual")
        if 0 <= index < len(manual):
            return next((p for p in self._library.playlists if p.id == manual[index].id), None)
        return None

    def _on_bulk_add_to_playlist(self) -> None:
        """Add the selection to one manual playlist, chosen once."""
        from quill.core.podcasts.models import QueueItem

        rows = self._selected_rows()
        if not rows:
            return
        playlist = self._pick_manual_playlist(len(rows))
        if playlist is None:
            return
        current = self._selected_rows()
        if [(s.id, e.guid) for _, s, e in current] != [(s.id, e.guid) for _, s, e in rows]:
            self._announce("The selection changed. No playlist was modified.")
            return
        rows = current
        new = not any(p.id == playlist.id for p in self._library.playlists)
        if new:
            self._library.add_playlist(playlist)
        existing = {(item.show_id, item.episode_guid) for item in playlist.items}
        added = 0
        for _index, show, episode in rows:
            if (show.id, episode.guid) in existing:
                continue
            playlist.items.append(QueueItem(show_id=show.id, episode_guid=episode.guid))
            existing.add((show.id, episode.guid))
            added += 1
        self._on_library_changed()
        skipped = len(rows) - added
        if new:
            self.refresh_tree()
        message = f"Added {added} episode(s) to {playlist.name}"
        if skipped:
            message += f"; {skipped} already there"
        self._announce(message)

    def _on_bulk_remove_download(self) -> None:
        """Delete the downloaded copies in the selection, keeping the episodes.

        Never touches an episode that is not downloaded, and never removes the
        episode itself -- freeing space and unsubscribing are very different
        things to want.
        """
        from quill.core.podcasts.retention import remove_downloaded_copy

        removed = sum(
            1 for _index, _show, episode in self._selected_rows() if remove_downloaded_copy(episode)
        )
        if not removed:
            self._announce("None of those had a downloaded copy.")
            return
        self._on_library_changed()
        self._refresh_episode_list()
        self._announce(
            f"Removed {removed} downloaded copy(ies). The episodes are still in your library."
        )

    # -- per-show actions ------------------------------------------------

    def _play_next_unplayed(self, show: PodcastShow) -> None:
        """The show's next unplayed episode, or its most recent if all played."""
        ordered = sort_episodes([e for e in show.episodes if not e.hidden], "unplayed_first")
        if not ordered:
            self._announce(f"{show.title} has no episodes yet.")
            return
        episode = ordered[0]
        self._play_episode(show, episode, resume_ms=episode.position_ms)

    def _on_toggle_auto_queue(self, show: PodcastShow) -> None:
        show.auto_queue = not show.auto_queue
        self._on_library_changed()
        self._announce(
            f"New {show.title} episodes will go straight to the Play Queue"
            if show.auto_queue
            else f"{show.title} no longer auto-queues"
        )

    def _on_toggle_notify(self, show: PodcastShow) -> None:
        show.notify_new_episodes = not show.notify_new_episodes
        self._on_library_changed()
        self._announce(
            f"QUILL Cast will announce new {show.title} episodes by name"
            if show.notify_new_episodes
            else f"{show.title} new episodes will not be announced separately"
        )

    def _on_mark_all_played(self, show: PodcastShow) -> None:
        unplayed = [e for e in show.episodes if e.unheard]
        if not unplayed:
            self._announce(f"Every episode of {show.title} is already played.")
            return
        from quill.ui.podcasts.mark_played_confirm_dialog import confirm_cast_played

        if not confirm_cast_played(
            self.dialog,
            library=self._library,
            show=show,
            unplayed=unplayed,
            cancel_default=True,
            announce=self._announce,
        ):
            return
        from quill.core.podcasts import retention
        from quill.core.podcasts.position_sync import mark_played
        from quill.ui import undo_last_ui

        library = self._library
        # What each episode was before, so Ctrl+Z restores the marks *and* the
        # positions -- "unplayed" alone would lose where you had got to.
        before = [(e, e.played, e.position_ms, e.downloaded_path) for e in unplayed]
        with undo_last_ui.capturing_deletes() as held:
            for episode in unplayed:
                mark_played(episode)
                # Same rule as finishing one by ear: marking it played is saying
                # you are done with it, however you say it.
                retention.on_episode_played(library, show, episode)

        def _undo() -> None:
            for episode, played, position, path in before:
                episode.played = played
                episode.position_ms = position
                episode.downloaded_path = path
            undo_last_ui.restore(held)
            self._on_library_changed()
            self.refresh_tree()
            self._refresh_episode_list()

        undo_last_ui.remember(
            "Mark All as Played",
            show.title,
            f"{len(unplayed)} unplayed episode(s)"
            + (f" and {len(held)} downloaded file(s)" if held else ""),
            _undo,
            dispose=lambda: undo_last_ui.discard(held),
            files=held,
        )
        self._on_library_changed()
        self.refresh_tree()
        self._refresh_episode_list()
        self._announce(
            undo_last_ui.offer(f"Marked {len(unplayed)} episode(s) of {show.title} as played")
        )

    def _on_feed_credentials(self, show: PodcastShow) -> None:
        from quill.ui.podcasts.show_actions import feed_credentials_prompt

        if feed_credentials_prompt(self.dialog, self._library, show, announce=self._announce):
            self._on_library_changed()

    def _on_show_settings(self, show: PodcastShow) -> None:
        """Per-show overrides: auto-download, queue expiry, Inbox caps, and
        the rest -- the settings that only make sense one podcast at a time."""
        from quill.ui.podcasts.show_settings_dialog import open_show_settings

        open_show_settings(
            self,
            show,
            library=self._library,
            parent=self.dialog,
            on_saved=self._after_show_settings_saved,
        )

    def _after_show_settings_saved(self) -> None:
        """Settings for This Podcast saved (its window stays open): redraw."""
        self._on_library_changed()
        self.refresh_tree()

    def _on_episode_filters(self, show: PodcastShow) -> None:
        """Episode Filters: the rules that decide where new episodes go.

        Its own verb rather than a page inside Settings for This Podcast,
        because it is the only per-show setting that is a *rule set* -- with a
        list, a dry run and a gated save -- and folding it into a form of two
        dozen controls would put it behind a lot of arrowing for somebody who
        opened the menu already knowing what they wanted.
        """
        from quill.ui.podcasts.episode_filters_dialog import open_episode_filters

        open_episode_filters(
            self,
            show,
            library=self._library,
            parent=self.dialog,
            playing=self._currently_playing(),
            on_saved=self._after_filters_saved,
        )

    def _after_filters_saved(self) -> None:
        """Episode Filters saved (its window stays open): redraw what it changed."""
        self._on_library_changed()
        self.refresh_tree()
        self._refresh_episode_list()

    def _on_filter_like_this(self, show: PodcastShow, episode: PodcastEpisode) -> None:
        """Filter Episodes Like This: Episode Filters, opened on a drafted rule."""
        from quill.core.podcasts.episode_filters import newest_episodes
        from quill.core.podcasts.filter_suggestions import suggest_rule
        from quill.ui.podcasts.episode_filters_dialog import open_episode_filters

        suggestion = suggest_rule(episode, show.episodes, newest=newest_episodes)
        open_episode_filters(
            self,
            show,
            library=self._library,
            parent=self.dialog,
            playing=self._currently_playing(),
            suggestion=suggestion,
            on_saved=self._after_filters_saved,
        )

    def _on_toggle_filter_exempt(self, show: PodcastShow, episode: PodcastEpisode) -> None:
        """Exempt one episode from its podcast's Episode Filter, or put it back.

        The escape hatch that makes hiding safe to offer. A rule is a guess
        about a pattern; this is somebody being specific about one episode, and
        specific wins in every scope at once -- there is deliberately no
        per-surface exemption, because "I want this episode" is one statement
        and splitting it into eight would be a worse question than the one it
        answers.
        """
        from quill.core.podcasts.episode_filter_maintenance import is_exempt, set_exempt

        wanted = not is_exempt(self._library, show, episode)
        if not set_exempt(self._library, show, episode, wanted):
            return
        self._on_library_changed()
        self._refresh_episode_list()
        self._announce(
            f"{episode.title} is exempt from {show.title}'s Episode Filter, "
            "everywhere the filter applies."
            if wanted
            else f"{episode.title} follows {show.title}'s Episode Filter again."
        )

    def _currently_playing(self) -> tuple[str, str] | None:
        """``(show id, episode guid)`` of whatever is playing, or ``None``.

        Asked so applying a filter to episodes you already have can leave the
        episode under the playhead alone. Read defensively through the
        transport host: the Podcast Manager can be opened in contexts (tests,
        a standalone shell) where there is no controller at all, and "no
        player" must read as "nothing playing", never as an error.
        """
        controller = getattr(self._transport_host, "_podcast_controller", None)
        state = getattr(controller, "state", None)
        show_id = str(getattr(state, "show_id", "") or "")
        guid = str(getattr(state, "episode_guid", "") or "")
        return (show_id, guid) if show_id and guid else None

    def _on_toggle_show_paused(self, show: PodcastShow) -> None:
        show.paused = not show.paused
        self._on_library_changed()
        self._announce(
            # Says what pausing does *not* do, because "paused" reads as
            # "downloads only" and it is both halves: no feed check either.
            f"Paused updates for {show.title} -- no feed checks and no automatic "
            "downloads; Refresh Feed on this show still works"
            if show.paused
            else f"Resumed updates for {show.title} -- feed checks and automatic "
            "downloads are back on"
        )

    def _on_check_all_feeds(self) -> None:
        """Check every subscribed feed now, paused shows included.

        Refresh Feed on a *show* answers "anything new in this one?". This is
        the other question -- "anything new anywhere?" -- which otherwise had
        no answer short of walking the tree, and which the automatic check
        only answers on a cadence somebody has to have turned on first.

        Forced, so it ignores both the pause on a show and the shared "the
        other app just checked" stamp: a key somebody pressed is not a timer
        firing, and "Quill Radio did that a moment ago" is not an answer.
        """
        # One implementation, shared with the palette's Check All Feeds Now:
        # the count up front, a check already running answered rather than
        # doubled, the feeds paced by the monitor and followed in Feed Check.
        from quill.ui.podcasts.feed_refresh import check_all_feeds

        check_all_feeds(
            getattr(self, "_transport_host", None) or self,
            announce=self._announce,
            safe_mode=self._safe_mode,
        )
