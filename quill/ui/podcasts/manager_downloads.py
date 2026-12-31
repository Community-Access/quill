"""The Podcast Manager's download controls.

Split out of ``manager_dialog.py`` under GATE-11: enqueue, pause/resume,
remove, the two whole-show bulk actions, and the two callbacks the download
queue fires from its worker thread.

Both queue callbacks arrive **off the UI thread** and marshal through
``wx.CallAfter`` before touching a control -- the reason they are methods on
the dialog at all rather than closures at the call site.
"""

from __future__ import annotations

from quill.core.podcasts.download_queue import DownloadItem
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.ui.podcasts.manager_lookups import active_download, download_id


class ManagerDownloadsMixin:
    """Download actions and queue callbacks for the Podcast Manager."""

    def _download_item_id(self, episode: PodcastEpisode) -> str:
        # The selected row can belong to any subscription in a virtual view.
        if self._verb_selected_episode() is not episode:
            return ""
        return download_id(self._row_show(self._episodes.GetFirstSelected()), episode)

    def _on_download(self, _event: object) -> None:
        episode = self._verb_selected_episode()
        if episode is None:
            return
        show = self._row_show(self._episodes.GetFirstSelected())
        if show is None:
            self._announce(f"Could not download {episode.title}: its podcast was not found")
            return
        if not episode.audio_url:
            self._announce(f"Could not download {episode.title}: it has no audio file")
            return
        from quill.ui.podcasts.show_actions import enqueue_episode_download

        item_id = download_id(show, episode)
        if active_download(self._download_queue, item_id):
            # Nothing was queued: an existing transfer is joined, not restarted.
            self._announce(f"{episode.title} is already in the download queue")
            self._refresh_selected_episode_row()
            return
        try:
            enqueue_episode_download(
                self._download_queue,
                self._download_root,
                show,
                episode,
                item_id=item_id,
            )
        except Exception:  # noqa: BLE001 - say it plainly, never silently
            self._announce(f"Could not start downloading {episode.title}")
            return
        self._announce(f"Downloading {episode.title}")
        self._refresh_selected_episode_row()

    def _on_pause_resume_download(self, _event: object) -> None:
        episode = self._verb_selected_episode()
        if episode is None:
            return
        item_id = self._download_item_id(episode)
        item = self._download_queue.get(item_id)
        if item is None:
            return
        if item.status == "paused":
            self._download_queue.resume_item(item_id)
            self._announce(f"Resuming download of {episode.title}")
        else:
            self._download_queue.pause_item(item_id)
            self._announce(f"Paused download of {episode.title}")
        self._refresh_selected_episode_row()

    def _on_remove_download(self, _event: object) -> None:
        from quill.core.podcasts.retention import remove_downloaded_copy

        episode = self._verb_selected_episode()
        if episode is None:
            return
        if not remove_downloaded_copy(episode, recoverable=True):
            self._announce("Could not move this download to Trash; its file was kept.")
            return
        self._on_library_changed()
        self._announce(f"Moved the downloaded copy of {episode.title} to Trash.")
        self._refresh_selected_episode_row()

    def _on_download_all_episodes(self, show: PodcastShow) -> None:
        from quill.ui.podcasts.show_actions import download_all_episodes

        queued = download_all_episodes(
            self._download_queue,
            self._download_root,
            show,
            announce=self._announce,
            host=getattr(self, "_transport_host", None) or self,
        )
        if queued and show is self._current_show:
            self._fill_episodes(show)

    def _on_remove_all_episodes(self, show: PodcastShow) -> None:
        from quill.ui.podcasts.show_actions import remove_all_episodes_prompt

        def _changed() -> None:
            self._on_library_changed()
            if show is self._current_show:
                self._fill_episodes(show)

        # _changed runs after the removal *and* after Ctrl+Z, so the list
        # matches the library either way (11.3).
        remove_all_episodes_prompt(
            self.dialog,
            self._download_queue,
            show,
            announce=self._announce,
            on_change=_changed,
        )

    def on_download_status_changed(self, item: DownloadItem) -> None:
        """Called (off the UI thread) by the mixin's queue callback."""

        def apply() -> None:
            if getattr(self, "_podcast_manager_closed", False):
                return
            self._refresh_episode_row_for_item(item)

        self._wx.CallAfter(apply)

    def on_download_completed(self, item: DownloadItem) -> None:
        # The owning frame (_apply_podcast_download_completed) has already
        # recorded the path, applied retention and saved the library before it
        # calls here. The Manager only repaints; a queued second write would
        # replay that save after the window is gone (#4534).
        self.on_download_status_changed(item)

    def _refresh_episode_row_for_item(self, item: DownloadItem) -> None:
        # Progress arrives up to twice a second per transfer. Find the row
        # through an index built once per fill, not a scan of every row, and
        # rewrite only that row: set_row leaves selection and focus alone.
        row = self._episode_row_for(item.show_id, item.episode_guid)
        if row is not None:
            self._rewrite_episode_row(row, self._current_episodes[row])

    def _episode_row_for(self, show_id: str, guid: str) -> int | None:
        """The row showing *guid* of *show_id*, or None.

        The index is rebuilt only when the list itself was replaced (every fill
        assigns a new ``_current_episodes``), and a hit is re-checked against the
        row, so an in-place change can cost a rebuild but never a wrong row.
        """
        episodes = self._current_episodes
        pair_shows = getattr(self, "_pair_shows", None)
        current = getattr(self, "_current_show", None)
        cached = getattr(self, "_episode_row_index", None)
        if (
            cached is not None
            and cached[0] is episodes
            and cached[1] is pair_shows
            and cached[2] is current
        ):
            row = cached[3].get((show_id, guid))
            if row is None or self._row_matches(row, show_id, guid):
                return row
        index: dict[tuple[str, str], int] = {}
        for row, episode in enumerate(episodes):
            show = self._row_show(row)
            if show is not None and episode.guid:
                index.setdefault((show.id, episode.guid), row)
        self._episode_row_index = (episodes, pair_shows, current, index)
        return index.get((show_id, guid))

    def _row_matches(self, row: int, show_id: str, guid: str) -> bool:
        if not 0 <= row < len(self._current_episodes):
            return False
        show = self._row_show(row)
        return show is not None and show.id == show_id and self._current_episodes[row].guid == guid

    def _refresh_selected_episode_row(self) -> None:
        episode = self._verb_selected_episode()
        if episode is None:
            return
        index = self._episodes.GetFirstSelected()
        if index >= 0:
            self._rewrite_episode_row(index, episode)
        self._on_episode_selected(None)
