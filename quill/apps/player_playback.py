"""Keep playback identity, chapters, queue state and resume in step in Player."""

from __future__ import annotations

from dataclasses import replace

from quill.core.media.listening_item import ListeningItem
from quill.core.media.player_playlist import item_path
from quill.core.media.up_next_entry import UpNextEntry


class PlayerPlaybackMixin:
    _pending_queue: UpNextEntry | None = None
    _pending_heard: tuple | None = None
    _requested_point: int | None = None

    def _prepare_item(
        self,
        path: str,
        title: str,
        *,
        whole_book: bool = False,
        scanned: bool = False,
        point: int | None = None,
    ) -> None:
        self._pending_queue = None
        self._pending_heard = None
        prepare = getattr(self._player, "prepare_item", None)
        if callable(prepare):
            prepare(
                ListeningItem(
                    path,
                    title,
                    whole_book=whole_book,
                    queued=self._starting_from_up_next,
                    cue=path in getattr(self, "_cue_chapters", {}),
                    scanned=scanned,
                    explicit_ms=self._requested_point if point is None else point,
                )
            )

    def _part_of_book(self, path: str) -> bool:
        return bool(getattr(self, "_whole_book", False)) and any(
            item_path(row) == path for row in self._playlist
        )

    def _listening_ready(self, item: ListeningItem, book: bool, start_ms: int) -> None:
        """The asynchronous load has succeeded. Now a short item can leave Up Next."""
        if item is not self._player.item:
            return
        self._lengths[item.path] = self._player.length_ms()
        if self._pending_queue is not None and self._pending_queue.path == item.path:
            self._confirm_queue_start(self._pending_queue, book=book, position=start_ms)
        if self._pending_heard is not None:
            self._commit_heard(self._pending_heard)
            self._pending_heard = None
        if item.cue:
            self._book_key = item.path
            self._show_cue_chapters(item.path)
            self._refresh_bookmarks()
        elif not item.whole_book:
            self._cue_source = ""
            self._book_key = item.path
            self._chapters = list(self._player._chapters)
            self._chapter_nodes = [(c.title, ("seek", int(c.start_ms)), 1) for c in self._chapters]
            self._refresh_chapters()
            self._refresh_bookmarks()
        if getattr(self, "_pending_tags", None):
            self._check_pending_tags()
        self._sync_skip_controls()
        self._now_playing.SetValue(item.title)
        self._library_heard(item.title, ("load", item.path))
        if self._magical and start_ms > 0 and item.explicit_ms is None:
            self._announce(self._welcome_back(start_ms))

    def _listening_failed(self, item: ListeningItem | None) -> None:
        if item is not self._player.item:
            return
        self._pending_heard = None
        if item is not None and self._pending_queue and self._pending_queue.path == item.path:
            self._pending_queue = None
            self._up_next_playing = None
            self._refresh_up_next()
            self._refresh_playlist()

    def _confirm_queue_start(self, entry: UpNextEntry, *, book: bool, position: int) -> None:
        self._pending_queue = None
        actual = replace(entry, in_progress=book, position_ms=position if book else 0)
        self._up_next_playing = self._up_next.started(actual, book=book)
        self._remember_playback(entry.path, self._up_next_playing if book else None)
        self._up_next_changed()

    def _wait_or_consume(self, entry: UpNextEntry, *, book: bool) -> None:
        """A fired load request is not evidence that a file decoded."""
        if getattr(self._player, "awaiting_audio", False) is True:
            # Let B skip this pending row without deleting it or saving a new position.
            self._pending_queue = entry
            self._up_next_playing = replace(entry, in_progress=True)
            self._refresh_up_next()
            return
        # A synchronous transport, including a load that finished inside load().
        item = getattr(self._player, "item", None)
        if isinstance(item, ListeningItem) and self._player.has_media():
            book = self._playing_a_book()
        self._confirm_queue_start(entry, book=book, position=entry.position_ms)
