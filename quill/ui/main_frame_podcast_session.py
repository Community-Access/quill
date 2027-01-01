"""QUILL Cast 1.1.0: session controls, statistics, storage, and maintenance.

``main_frame_podcasts.py`` owns the player, the download queue, and the
subscribe/refresh path. This mixin sits underneath it (``PodcastsMixin``
inherits it, so QUILL and QUILL Cast both get every command here) and owns
the things 1.1.0 added around that core:

- **Session control.** Stop after this episode; the continue-after-queue /
  continue-after-group pair that decides whether anything follows at all;
  playback speed on the family scale (0.25x up to the Fastest speed) with
  Speed Up / Speed Down / Reset commands instead of a six-item dropdown.
- **Statistics.** A once-a-second accumulator on the player's existing poll,
  flushed only at the points a position is already being saved, so a
  listening log costs one JSON write per stopping point rather than one per
  second.
- **Storage.** Total usage, a per-show breakdown, an age limit, and a cap --
  plus the one rule that makes an automatic cap safe to ship: a queued or
  in-progress episode is never evicted.
- **Maintenance.** The scheduled pass that expires stale queue items, sweeps
  Recently Expired, trims the Inbox to its caps, and applies the storage
  rules -- announcing everything it did, because a queue that quietly
  shortened itself is precisely the unannounced state change A-4 forbids.

Every announcement here is coalesced into one sentence per pass. Twelve
episodes expiring must not be twelve interruptions.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.podcasts import quick_actions, stats
from quill.ui.podcasts.feature_rows import feature_on


class PodcastSessionMixin:
    """1.1.0 session, statistics, storage, and maintenance commands."""

    # -- setup ----------------------------------------------------------

    def _init_podcast_session(self) -> None:
        """Called from ``_init_podcasts`` once the library and player exist."""
        self._podcast_quick_actions = quick_actions.load_quick_actions(app_data_dir())
        #: "Stop after this episode": one-off, cleared the moment it fires and
        #: never persisted, so a restart is always a clean slate.
        self._podcast_stop_after_episode = False
        self._podcast_show_run = None  # Play in This Order (show_run_host)
        #: Statistics accumulator: (show, episode) -> seconds at the speed in
        #: force. Buffered in memory; see _podcast_flush_stats.
        self._podcast_stats_key: tuple[str, str] | None = None
        self._podcast_stats_seconds = 0.0
        self._podcast_stats_speed = 1.0
        #: Chapter auto-skip marks for the playing episode. In memory only --
        #: a chapter you skipped in yesterday's episode says nothing about
        #: today's, and it resets when the episode (or the app) changes.
        from quill.core.podcasts.chapter_skip import ChapterSkipState

        self._podcast_chapter_skip = ChapterSkipState()

    def _podcast_stats_retention_days(self) -> int:
        """How long the listening log is kept -- the listener's own choice.

        Was hardcoded to 90 days, which meant a stated privacy setting the app
        offered no way to change. ``0`` means keep forever and ``-1`` means keep
        nothing at all, which ``_podcast_flush_stats`` short-circuits on rather
        than writing and pruning.
        """
        settings = getattr(self._podcast_library, "settings", None)
        return int(getattr(settings, "history_retention_days", stats.DEFAULT_RETENTION_DAYS))

    def open_podcast_directory_credentials(self) -> None:
        """Podcast Index Credentials... -- see ui/podcasts/directory_credentials_dialog."""
        from quill.ui.podcasts.directory_credentials_dialog import open_directory_credentials

        open_directory_credentials(self)

    def audio_output_binding(self) -> object | None:
        """Which engine and which saved device are Cast's -- see
        :mod:`quill.ui.media.output_device_apps`, where every app's answer
        lives beside the picker that asks for it."""
        from quill.ui.media.output_device_apps import cast_binding

        return cast_binding(self)

    def podcast_choose_output_device(self) -> None:
        """Audio Output Device...: route this app's sound. See ui/media/output_device."""
        from quill.ui.media.output_device import choose_output_device

        choose_output_device(self)

    # -- statistics -----------------------------------------------------

    def _podcast_second_tick(self) -> None:
        """One second of the player's existing poll.

        Deliberately does no I/O: it adds to a float. The log is written at
        the pause/stop/switch/close points that already write a position.
        """
        from quill.ui.podcasts.player_controller import PodcastPlayerState

        controller = getattr(self, "_podcast_controller", None)
        if controller is None:
            return
        state = controller.state
        if state.state is not PodcastPlayerState.PLAYING:
            return
        if not state.show_id or not state.episode_guid:
            return
        key = (state.show_id, state.episode_guid)
        if key != self._podcast_stats_key:
            self._podcast_flush_stats()
            self._podcast_stats_key = key
            self._podcast_stats_seconds = 0.0
        if feature_on(self, "statistics"):  # switched off is not counted at all
            self._podcast_stats_seconds += 1.0
        self._podcast_stats_speed = float(controller.rate or 1.0)
        self._podcast_apply_chapter_skip(state.show_id, state.episode_guid)

    def _podcast_apply_chapter_skip(self, show_id: str, episode_guid: str) -> None:
        """Jump past a chapter marked to be skipped, and say so.

        Costs a set-emptiness check when nothing is marked, which is almost
        always -- this rides the same once-a-second poll as the statistics
        accumulator and must not become work the player does for nothing.
        """
        if getattr(self._podcast_controller, "_checked_plan", None) is not None:
            return  # checked playback has its own interval policy
        state = self._podcast_chapter_skip
        state.retarget(show_id, episode_guid)
        if not state.skipped:
            return
        chapters = list(getattr(self, "_podcast_current_chapters", []) or [])
        if not chapters:
            return
        controller = self._podcast_controller
        decision = state.evaluate(chapters, controller.position_ms())
        if decision.kind == "seek":
            controller.seek(decision.target_start_ms)
            self._announce(f"Skipping chapter: {decision.skipped_title}")
        elif decision.kind == "end":
            # Everything from here on is skipped, so the episode is over.
            # Stopping would strand auto-advance and delete-after-play, so
            # this seeks to the very end and lets the natural finish path run.
            self._announce(f"Skipping chapter: {decision.skipped_title}")
            length = controller.length_ms()
            if length > 0:
                controller.seek(max(0, length - 1000))

    def podcast_chapter_skip_state(self):
        """The marking state for whatever is playing (for the Chapters dialog)."""
        controller = getattr(self, "_podcast_controller", None)
        if controller is None or controller.state.show_id is None:
            return None
        self._podcast_chapter_skip.retarget(
            controller.state.show_id, controller.state.episode_guid or ""
        )
        return self._podcast_chapter_skip

    def _podcast_flush_stats(self, *, completed: bool = False) -> None:
        """Write the buffered listening time out as one session.

        ``smart_speed_saved_seconds`` stays 0. The relay reports its own
        output time, not how much source silence it dropped, so there is no
        honest number to record -- and a fabricated "time saved" figure is
        worse than an absent one, which is why the report omits the line
        entirely rather than showing a confident zero.
        """
        key = self._podcast_stats_key
        seconds = self._podcast_stats_seconds
        self._podcast_stats_key = None
        self._podcast_stats_seconds = 0.0
        if key is None or seconds < 1.0:
            return
        # "Do not keep a history" is short-circuited here rather than pruned
        # afterwards: writing a session and deleting it a moment later would
        # still have put it on the disk, which is precisely what somebody who
        # chose that option asked not to happen.
        if self._podcast_stats_retention_days() < 0 or not feature_on(self, "statistics"):
            return
        session = stats.ListeningSession(
            show_id=key[0],
            episode_guid=key[1],
            seconds=seconds,
            speed=self._podcast_stats_speed,
            completed=completed,
        )
        if getattr(self, "_cast_ui_lifetime", None) is not None:
            from quill.ui.podcasts import record_tasks

            data_dir = app_data_dir()
            days = self._podcast_stats_retention_days()
            record_tasks.submit(
                self,
                "listening_stats",
                lambda: stats.append_session(data_dir, session, retention_days=days),
            )
            return
        try:
            stats.append_session(
                app_data_dir(), session, retention_days=self._podcast_stats_retention_days()
            )
        except OSError:
            # A statistics write is never worth interrupting playback for.
            pass

    def open_podcast_statistics(self) -> None:
        """Episode > Statistics...: how much you listened, and to what.

        A peer window (qc.md Phase 4): asked for again, it is raised and read
        afresh rather than opened twice.
        """
        from quill.ui.podcasts.stats_dialog import open_statistics_window

        self._podcast_flush_stats()
        open_statistics_window(self)

    def _podcast_clear_statistics(self) -> int:
        cleared = stats.clear_sessions(app_data_dir())
        self._announce(f"Cleared {cleared} listening session(s)")
        return cleared

    # -- session control ------------------------------------------------

    def podcast_toggle_stop_after_episode(self) -> None:
        """One-off: stop instead of auto-advancing when this episode ends."""
        controller = getattr(self, "_podcast_controller", None)
        if controller is None or controller.state.show_id is None:
            self._announce("Nothing is playing to stop after.")
            return
        self._podcast_stop_after_episode = not self._podcast_stop_after_episode
        self._announce(
            "Will stop after this episode."
            if self._podcast_stop_after_episode
            else "Will keep playing after this episode."
        )

    @property
    def podcast_stop_after_episode(self) -> bool:
        return bool(getattr(self, "_podcast_stop_after_episode", False))

    def podcast_toggle_skip_silence(self) -> None:
        """Skip Silence on or off for what is playing (Ctrl+Shift+9)."""
        from quill.ui.podcasts.skip_silence import toggle_skip_silence

        toggle_skip_silence(self)

    # Speed and Skip Silence share one scope rule (the playing show, else the
    # shared default), so they live together in quill/ui/podcasts/speed.py.
    def _podcast_speed_context(self):
        from quill.ui.podcasts import speed

        return speed.speed_context(self)

    def podcast_speed_up(self) -> None:
        from quill.ui.podcasts import speed

        speed.speed_up(self)

    def podcast_speed_down(self) -> None:
        from quill.ui.podcasts import speed

        speed.speed_down(self)

    def podcast_speed_reset(self) -> None:
        from quill.ui.podcasts import speed

        speed.speed_reset(self)

    def podcast_set_speed(self) -> None:
        """Set Speed...: a typed speed or a formula (x2, /2, +0.5, +20%)."""
        from quill.ui.podcasts import speed

        speed.set_speed(self)

    def podcast_go_to_position(self) -> None:
        """Type a position and land there -- 1:02:03, 62:03, or 3723 (11.8)."""
        from quill.ui.podcasts.go_to_position import go_to_position

        go_to_position(self)

    def podcast_back_to_where_i_was(self) -> None:
        """Return to the place before the last jump in this episode (FUX-01)."""
        from quill.ui.podcasts.jump_back_wiring import back_to_where_i_was

        back_to_where_i_was(self)

    def podcast_current_show_unheard(self) -> int:
        """Unplayed count of the playing show; in-memory (EVT_UPDATE_UI-safe)."""
        controller = getattr(self, "_podcast_controller", None)
        show = self._podcast_library.find_show(controller.state.show_id) if controller else None
        return sum(1 for e in show.episodes if e.unheard) if show is not None else 0

    def podcast_mark_all_played(self, show: object | None = None) -> None:
        """Mark every episode of one show played, confirmed by name and count
        until Don't ask me again is checked. Dismisses them from the Inbox as
        a side effect, because the Inbox is unplayed episodes and these are
        no longer that."""
        if show is None:
            controller = getattr(self, "_podcast_controller", None)
            show_id = controller.state.show_id if controller is not None else None
            show = self._podcast_library.find_show(show_id) if show_id else None
        if show is None:
            self._announce("Select a podcast first.")
            return
        unplayed = [e for e in show.episodes if e.unheard]
        if not unplayed:
            self._announce(f"Every episode of {show.title} is already played.")
            return
        from quill.ui.podcasts.mark_played_confirm_dialog import confirm_cast_played

        if not confirm_cast_played(
            self.frame,
            library=self._podcast_library,
            show=show,
            unplayed=unplayed,
            announce=self._announce,
        ):
            return
        from quill.core.podcasts import retention
        from quill.core.podcasts.position_sync import mark_played

        library = self._podcast_library
        for episode in unplayed:
            mark_played(episode)
            # Same rule as finishing one by ear: marking it played is saying
            # you are done with it, however you say it.
            retention.on_episode_played(library, show, episode)
        self._save_podcast_library()
        manager = getattr(self, "_podcast_manager_dialog", None)
        if manager is not None:
            manager.refresh_tree()
        self._announce(f"Marked {len(unplayed)} episode(s) of {show.title} as played")

    # -- quick actions --------------------------------------------------

    def open_podcast_quick_actions(self) -> None:
        """Subscriptions > Quick Actions...: reorder the menus themselves."""
        from quill.ui.podcasts.quick_actions_dialog import QuickActionsDialog

        dialog = QuickActionsDialog(
            self.frame, orders=self._podcast_quick_actions, announce_cb=self._announce
        )
        updated = dialog.show()
        if updated is None:
            return
        self._podcast_quick_actions = updated
        quick_actions.save_quick_actions(app_data_dir(), updated)
        self._announce("Quick Actions saved")

    def podcast_quick_actions(self) -> quick_actions.QuickActionOrders:
        """The live order, for the dialogs that build menus from it."""
        orders = getattr(self, "_podcast_quick_actions", None)
        if orders is None:
            orders = quick_actions.QuickActionOrders()
            self._podcast_quick_actions = orders
        return orders

    # -- storage --------------------------------------------------------

    def open_podcast_downloads(self) -> None:
        """Downloads > Downloads...: what is on disk, and how to free it."""
        from quill.ui.podcasts.downloads_dialog import DownloadsDialog
        from quill.ui.podcasts.storage_tasks import for_host

        dialog = DownloadsDialog(
            self.frame,
            library=self._podcast_library,
            announce_cb=self._announce,
            on_library_changed=self._save_podcast_library,
            on_free_space=self.podcast_free_up_space,
            storage_jobs=for_host(self),
        )
        dialog.show()

    def podcast_free_up_space(self, *, completed: Callable[[int], None] | None = None) -> None:
        """Apply storage rules asynchronously; report actual reclaimed bytes."""
        from quill.ui.podcasts.storage_reconcile import StorageOutcome
        from quill.ui.podcasts.storage_tasks import for_host

        def finished(outcome: StorageOutcome) -> None:
            self._announce(outcome.freed())
            if completed is not None:
                completed(outcome.reclaimed)

        self._announce("Checking download storage...")
        for_host(self).run("free", finished)

    # -- maintenance ----------------------------------------------------

    def podcast_run_maintenance(
        self, *, announce: bool = True, completed: Callable[[str], None] | None = None
    ) -> None:
        """Expire, sweep, trim, and enforce without blocking the UI.

        The completed summary describes reconciled outcomes, never proposals.
        Repeated refresh requests share the in-flight maintenance pass.
        """
        from quill.ui.podcasts.storage_reconcile import StorageOutcome
        from quill.ui.podcasts.storage_tasks import for_host

        def finished(outcome: StorageOutcome) -> None:
            summary = outcome.housekeeping()
            if (
                summary
                and (announce or outcome.error or outcome.failed or outcome.unreadable)
                and getattr(self, "_podcast_maintenance_announced", None) is not outcome
            ):
                self._podcast_maintenance_announced = outcome
                self._announce(f"Podcast housekeeping: {summary}.")
            if completed is not None:
                completed(summary)

        for_host(self).run("maintenance", finished)

    # -- data export / reset (Cast's answer to "it is my data") ----------

    def podcast_export_data(self) -> None:
        """Export subscriptions, queue, playlists, notes, and stats as JSON.

        OPML covers subscriptions and nothing else. This is everything the
        app knows about your listening, in one readable file, because
        "export my data" should not mean "export the part that fits a 2005
        interchange format".
        """
        wx = self._wx
        with wx.FileDialog(  # dialog_button_contract: exempt
            self.frame,
            "Export Podcast Data",
            defaultFile="quill-cast-data.json",
            wildcard="JSON files (*.json)|*.json|All files (*.*)|*.*",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        import json

        from quill.core.podcasts.episode_notes import load_episode_notes

        library = self._podcast_library
        try:
            notes = load_episode_notes()
        except Exception:  # noqa: BLE001 - a missing notes file exports as none
            notes = {}
        payload = {
            "app": "QUILL Cast",
            "exported_at": stats.now_iso(),
            "shows": [show.to_dict() for show in library.shows],
            "folders": [
                {"id": f.id, "name": f.name, "parent_folder_id": f.parent_folder_id}
                for f in library.folders
            ],
            "settings": library.settings.to_dict(),
            "queue": [item.to_dict() for item in library.queue],
            "playlists": [p.to_dict() for p in library.playlists],
            "recently_expired": [e.to_dict() for e in library.recently_expired],
            "episode_notes": notes if isinstance(notes, dict) else {},
            "listening_sessions": [s.to_dict() for s in stats.load_sessions(app_data_dir())],
            "history": [e.to_dict() for e in self._podcast_history.episodes],
        }
        try:
            target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except (OSError, TypeError, ValueError) as error:
            self._announce(f"Could not export your data: {error}")
            return
        from quill.ui.outcome_report import report_outcome

        report_outcome(
            self, "Export My Data", f"Exported your podcast data to {target.name}.", path=target
        )

    def podcast_delete_all_data(self) -> None:
        """Unsubscribe from everything and clear every local record.

        Confirmed twice, and the second confirmation names exactly what goes.
        Downloaded files are a separate question, asked separately, because
        "start over" and "reclaim the disk" are not the same wish.
        """
        wx = self._wx
        from quill.ui.dialog_contract import show_message_box

        library = self._podcast_library
        show_count = len(library.shows)
        if not show_count and not library.playlists:
            self._announce("There is nothing to delete: your library is already empty.")
            return
        first = show_message_box(
            f"Clear everything from this computer? This unfollows all {show_count} "
            "podcast(s) here and clears your queue, playlists, episode notes, Inbox filing, "
            "listening statistics, recently played list and playback cache on this computer "
            "only. Your phone, your "
            "other computers and the shared folder you carry your place through are not "
            "touched.",
            "Clear This Computer",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            self.frame,
            announce=self._announce,
        )
        if first != wx.YES:
            return
        downloaded = [
            episode
            for show in library.shows
            for episode in show.episodes
            if episode.downloaded_path
        ]
        delete_files = False
        if downloaded:
            delete_files = (
                show_message_box(
                    f"Also delete the {len(downloaded)} downloaded episode file(s) from disk?",
                    "Delete Downloaded Files",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                    self.frame,
                    announce=self._announce,
                )
                == wx.YES
            )
        confirm = show_message_box(
            "Last chance: this cannot be undone. Clear all podcast data from this computer now?",
            "Clear This Computer",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
            self.frame,
            announce=self._announce,
        )
        if confirm != wx.YES:
            self._announce("Nothing was cleared.")
            return
        controller = getattr(self, "_podcast_controller", None)
        if controller is not None:
            controller.stop()
        if delete_files:
            for episode in downloaded:
                try:
                    Path(episode.downloaded_path).unlink(missing_ok=True)
                except OSError:
                    continue
        from quill.core.podcasts import feed_auth

        for show in library.shows:
            feed_auth.delete_feed_password(show.id)
        library.shows = []
        library.folders = []
        library.queue = []
        library.playlists = []
        library.inbox_folders = []
        library.inbox_assignments = {}
        library.recently_expired = []
        self._podcast_history.episodes = []
        try:
            stats.clear_sessions(app_data_dir())
        except OSError:
            history_kept = True
        else:
            history_kept = False
        # Notes and the playback cache are podcast data too, and the prompt
        # says all of it goes (#3835).
        from quill.core.podcasts import playback_cache
        from quill.core.podcasts.episode_notes import save_episode_notes

        try:
            save_episode_notes([])
        except OSError:
            notes_kept = True
        else:
            notes_kept = False
        try:
            playback_cache.clear()
        except OSError:
            pass  # a cache: whatever is left evicts itself under the size cap
        self._save_podcast_library()
        from quill.core.podcasts import history as podcast_history

        podcast_history.save_history(app_data_dir(), self._podcast_history)
        manager = getattr(self, "_podcast_manager_dialog", None)
        if manager is not None:
            manager.refresh_tree()
        if history_kept:
            self._announce("Listening statistics could not be cleared. Try Clear Statistics again.")
            return
        if notes_kept:
            self._announce("Everything else was cleared, but your episode notes could not be.")
            return
        self._announce(
            "Cleared all podcast data from this computer"
            + (", and removed the downloaded files" if delete_files else "")
            + ". Nothing anywhere else was touched."
        )

    # -- command registration -------------------------------------------

    def _register_podcast_session_commands(self) -> None:
        """Palette wiring lives in quill/ui/podcasts/palette_commands.py (GATE-11)."""
        from quill.ui.podcasts.palette_commands import register_podcast_commands

        register_podcast_commands(self)
