"""Private, explicit local playback/download session for one guarded podcast.

Never construct a shared PodcastLibrary record, queue item, history entry,
shared playback descriptor, or sync position. Only a verified local MP3 path
passes to this session's separately owned native player.
"""

from __future__ import annotations

import threading
import time
from typing import Any

from quill.core.paths import app_data_dir
from quill.core.podcasts.public_collection_feed import verified_audio
from quill.ui import collection_surface as life
from quill.ui.podcasts.collection_membership import enabled


class StopToken:
    """Duck-typed Event: local Stop/Close and Task Manager cancellation agree."""

    def __init__(self, event: threading.Event, token: Any) -> None:
        self.event, self.token = event, token

    def is_set(self) -> bool:
        return self.event.is_set() or bool(self.token and self.token.is_cancelled())


class CollectionEpisodeSession:
    def __init__(self, host: Any, show_id: str, update: Any, changed: Any) -> None:
        self.host, self.show_id, self.update, self.changed = host, show_id, update, changed
        self.active = True
        self.generation = 0
        self.cancel_event: threading.Event | None = None
        self.player: Any = None
        self.playing: Any = None
        self.position_snapshot: Any = None
        self._position_warning = False
        self._last_progress_notice = 0.0
        self.play_token: object | None = None
        self.queued_entry: Any = None
        self.queue_snapshot: Any = None

    def alive(self) -> bool:
        return self.active and enabled() and life.alive(self.host)

    def fetch_show(self) -> tuple[Any, Any]:
        from quill.core.podcasts import public_collection_library as store

        snapshot = store.load(app_data_dir())
        return snapshot, snapshot.find_show(self.show_id)

    def _current_episode(self, guid: str) -> tuple[Any, Any, Any]:
        snapshot, show = self.fetch_show()
        return snapshot, show, show.find_episode(guid) if show is not None else None

    def _new(self) -> int:
        self.stop()
        self.generation += 1
        return self.generation

    def _current(self, generation: int) -> bool:
        return self.alive() and self.generation == generation

    def say(self, text: str) -> None:
        if self.alive():
            self.update(text)
            self.host._announce(text)

    def stop(self) -> None:
        self.generation += 1
        if self.cancel_event is not None:
            self.cancel_event.set()
            self.cancel_event = None
        try:
            if self.player is not None:
                self.player.shutdown()  # checkpoint while its token still owns the session
        except (OSError, RuntimeError):
            self.say("Could not close the local player cleanly.")
        finally:
            self.player = self.play_token = None
            self.playing = self.position_snapshot = None
            self.queued_entry = self.queue_snapshot = None

    def close(self) -> None:
        if not self.active:
            return
        try:
            self.stop()
        finally:
            self.active = False

    def _submit(self, label: str, generation: int, work: Any, done: Any) -> bool:
        def failed(_op: str, _error: BaseException) -> None:
            if self._current(generation):
                self.cancel_event = None
                self.say(
                    "The collection request could not finish. "
                    "Your previous information is unchanged."
                )

        self._last_progress_notice = time.monotonic()

        def progress(_op: str, sentence: str) -> None:
            if self._current(generation):
                self.update(sentence)
                now = time.monotonic()
                if now - self._last_progress_notice >= 5.0:
                    self._last_progress_notice = now
                    self.host._announce(sentence)

        try:
            self.host._task_manager.submit(
                label,
                work,
                on_success=lambda _op, result: done(result) if self._current(generation) else None,
                on_failure=failed,
                on_progress=progress,
            )
        except RuntimeError:
            failed("", RuntimeError())
            return False
        return True

    def refresh(self) -> None:
        if not self.alive() or self.host._safe_mode:
            self.say("Feed refresh is unavailable in Safe Mode.")
            return
        from quill.core.podcasts import public_collection_library as store
        from quill.core.podcasts.public_collection_feed import read_public_collection_feed

        generation = self._new()
        try:
            expected, show = self.fetch_show()
        except (OSError, store.GuardedLibraryError):
            self.say("Could not read your collection podcasts. Nothing changed.")
            return
        if show is None:
            self.say("This collection podcast is no longer followed.")
            return
        if getattr(show, "pending", False):
            from quill.ui.podcasts.collection_tree_actions import _confirm

            if not _confirm(
                self.host,
                "Refresh Synced Collection Podcast",
                f"This membership came from a shared folder. Check the public publisher list "
                f"at {show.public_collection_source_url} and then {show.title}'s public feed "
                f"at {show.feed_url} if still listed? No episodes are downloaded.",
            ) or not self._current(generation):
                return
        cancelled = self.cancel_event = threading.Event()
        self.say(f"Checking {show.title} for new episodes.")

        def work(cancellation_token: Any = None, **_kwargs: Any) -> Any:
            stop = StopToken(cancelled, cancellation_token)
            if stop.is_set() or self.host._safe_mode:
                return None, stop, ""
            if store.load(app_data_dir()).find_show(show.id) != show:
                return None, stop, ""
            if getattr(show, "pending", False):
                from quill.core.podcasts import followed_collections

                source = followed_collections.refresh(
                    app_data_dir(),
                    show.public_collection_source_url,
                    safe_mode=self.host._safe_mode,
                )
                if not source.fresh or not any(feed.url == show.feed_url for feed in source.feeds):
                    return (
                        None,
                        stop,
                        "Publisher list could not verify this feed; membership remains pending.",
                    )
                if stop.is_set() or store.load(app_data_dir()).find_show(show.id) != show:
                    return None, stop, ""
            info = read_public_collection_feed(show.feed_url, safe_mode=self.host._safe_mode)
            if StopToken(cancelled, cancellation_token).is_set():
                return None, stop, ""
            return (
                store.prepare(
                    show.feed_url,
                    show.title,
                    info,
                    collection_url=show.public_collection_source_url,
                ),
                stop,
                "",
            )

        def done(result: Any) -> None:
            replacement, stop, reason = result
            self.cancel_event = None
            if replacement is None or stop.is_set() or self.host._safe_mode:
                self.say(reason or "Feed check cancelled.")
                return
            try:
                updated = store.refresh(app_data_dir(), expected, replacement)
            except (OSError, store.GuardedLibraryError):
                self.say("Could not safely apply the refresh. The last episode list is unchanged.")
                return
            current = updated.find_show(show.id)
            self.changed(current)
            self.say(f"Refreshed {show.title}. {len(current.episodes)} episodes available.")

        self._submit("guarded-collection-refresh", generation, work, done)

    def download_or_play(self, guid: str, *, play: bool, create_player: Any) -> None:
        if not self.alive():
            return
        if self.host._safe_mode:
            self.say("Collection playback and downloading are disabled in Safe Mode.")
            return
        from quill.core.file_lock import serialized_write
        from quill.core.podcasts import public_collection_library as store
        from quill.core.podcasts.public_collection_download import download_public_mp3
        from quill.core.public_collection import lockable_path

        generation = self._new()
        try:
            _expected, show, episode = self._current_episode(guid)
            if show is None or episode is None:
                self.say("That collection episode is no longer available.")
                return
            destination = store.download_path(app_data_dir(), show, episode)
        except (OSError, store.GuardedLibraryError):
            self.say("Could not read this collection episode safely.")
            return
        if verified_audio(destination):
            if play:
                self._play_local(guid, episode.audio_url, create_player)
            else:
                self.say("This episode already has a verified local download.")
            return
        if self.host._safe_mode:
            self.say("Downloading collection episodes is unavailable in Safe Mode.")
            return
        cancelled = self.cancel_event = threading.Event()
        self.say(
            f"Downloading {episode.title} before local playback."
            if play
            else f"Downloading {episode.title}."
        )

        def work(
            cancellation_token: Any = None, progress_callback: Any = None, **_kwargs: Any
        ) -> Any:
            stop = StopToken(cancelled, cancellation_token)
            last = float("-inf")

            def progress(written: int, total: int) -> None:
                nonlocal last
                now = time.monotonic()
                if (
                    progress_callback
                    and not stop.is_set()
                    and (now - last >= 0.5 or written == total)
                ):
                    last = now
                    progress_callback(
                        f"Downloaded {written // 1024} KiB"
                        + (f" of {total // 1024} KiB" if total else "")
                    )

            if stop.is_set() or self.host._safe_mode:
                return "cancelled", stop
            # Stable per-file lock protects two Cast instances. The worker alone
            # can block for a local writer; the decoder sees only a finished file.
            latest = store.load(app_data_dir()).find_show(show.id)
            live = latest.find_episode(episode.guid) if latest is not None else None
            if live is None or live.audio_url != episode.audio_url:
                return "cancelled", stop
            target = store.download_path(app_data_dir(), show, episode)
            with serialized_write(lockable_path(app_data_dir(), target), timeout_s=0.2):
                if stop.is_set() or self.host._safe_mode:
                    return "cancelled", stop
                latest = store.load(app_data_dir()).find_show(show.id)
                live = latest.find_episode(episode.guid) if latest is not None else None
                if live is None or live.audio_url != episode.audio_url:
                    return "cancelled", stop
                target = store.download_path(app_data_dir(), show, episode)
                if verified_audio(target):
                    return "completed", stop
                return download_public_mp3(
                    episode.audio_url,
                    target,
                    pause_event=threading.Event(),
                    cancel_event=stop,
                    on_progress=progress,
                ), stop

        def done(payload: Any) -> None:
            result, stop = payload
            self.cancel_event = None
            if result != "completed" or stop.is_set() or self.host._safe_mode:
                self.say("Download cancelled. Nothing played.")
                return
            if play:
                self._play_local(guid, episode.audio_url, create_player)
            else:
                try:
                    _snapshot, current, current_episode = self._current_episode(guid)
                    valid = (
                        current is not None
                        and current_episode is not None
                        and current_episode.audio_url == episode.audio_url
                        and verified_audio(
                            store.download_path(app_data_dir(), current, current_episode)
                        )
                    )
                except (OSError, store.GuardedLibraryError):
                    valid = False
                self.say(
                    "Collection episode downloaded. The local copy is ready to play."
                    if valid
                    else "The collection episode changed or its local file is unavailable."
                )

        self._submit("guarded-collection-download", generation, work, done)

    def play_queue_entry(self, entry: Any, create_player: Any) -> None:
        """Manual queue action, local media only. Never invoke download_or_play."""
        if not self.alive() or entry.show_id != self.show_id:
            return
        if self.host._safe_mode:
            self.say("Local collection playback is off in Safe Mode.")
            return
        from quill.core.podcasts import public_collection_queue as queue
        from quill.core.podcasts.public_collection_library import GuardedLibraryError

        self._new()
        try:
            current = queue.load(app_data_dir())
            if not any(row.key == entry.key for row in current.entries):
                self.say("That collection queue row was removed. Nothing played.")
                return
            resolved = queue.resolve(app_data_dir(), entry)
        except (OSError, ValueError, queue.GuardedQueueError, GuardedLibraryError):
            resolved = None
        if resolved is None:
            self.say("The local queue episode is unavailable. Nothing downloaded or played.")
            return
        _show, episode, _path = resolved
        self.queued_entry, self.queue_snapshot = entry, current
        self._play_local(episode.guid, episode.audio_url, create_player)

    def _play_local(self, guid: str, address: str, create_player: Any) -> None:
        from quill.core.podcasts import public_collection_library as store

        if not self.alive() or self.host._safe_mode:
            return
        try:
            snapshot, show, episode = self._current_episode(guid)
            if show is None or episode is None or episode.audio_url != address:
                self.say("The collection episode changed. Nothing played.")
                return
            path = store.download_path(app_data_dir(), show, episode)
            if not verified_audio(path):
                self.say("The local MP3 is not verified. Nothing played.")
                return
            self.position_snapshot, self.playing = snapshot, episode
            self._position_warning = False
            self.play_token = object()
            self.player = create_player(self.play_token)
            self.say(f"Opening verified local audio for {episode.title}.")
            self.player.play_episode(
                show_id=show.id,
                episode_guid=episode.guid,
                title=episode.title,
                source=str(path),
                resume_ms=episode.position_ms,
            )
        except Exception:  # noqa: BLE001 - native setup/refusal must not leave an active player
            self.playing = self.position_snapshot = None
            self.stop()
            self.say("Could not open this local collection episode.")

    def checkpoint(
        self, show_id: str, guid: str, position_ms: int, *, finished: bool = False
    ) -> None:
        """Local position only, with exact sidecar CAS and original enclosure."""
        from quill.core.podcasts import public_collection_library as store

        if (
            not self.active
            or show_id != self.show_id
            or self.playing is None
            or self.playing.guid != guid
            or self.position_snapshot is None
        ):
            return
        try:
            self.position_snapshot = store.set_position(
                app_data_dir(),
                self.position_snapshot,
                show_id,
                guid,
                audio_url=self.playing.audio_url,
                position_ms=0 if finished else max(0, position_ms),
                played=finished or self.playing.played,
            )
        except (OSError, store.GuardedLibraryError):
            self.position_snapshot = None  # do not silently overwrite another window
            if not self._position_warning:
                self._position_warning = True
                self.say(
                    "Could not save the collection playback position; another edit may have won."
                )

    def player_failed(self, token: object) -> None:
        """An error can never consume the queue, even if a late EOF follows it."""
        if self.play_token is token:
            self.queued_entry = self.queue_snapshot = None
            self.playing = self.position_snapshot = None

    def finished(self, show_id: str, guid: str) -> None:
        from quill.core.podcasts.public_collection_library import GuardedLibraryError

        if self.playing is None or self.playing.guid != guid or show_id != self.show_id:
            return
        self.checkpoint(show_id, guid, 0, finished=True)
        self.playing = self.position_snapshot = None
        entry, expected = self.queued_entry, self.queue_snapshot
        self.queued_entry = self.queue_snapshot = None
        removed = False
        if (
            entry is not None
            and expected is not None
            and entry.show_id == show_id
            and entry.guid == guid
        ):
            from quill.core.podcasts import public_collection_queue as queue

            try:
                queue.remove(app_data_dir(), expected, entry.key)
                removed = True
            except (OSError, ValueError, queue.GuardedQueueError):
                self.say("The local queue changed; the finished entry stays in the queue.")
        if self.alive():
            try:
                _snapshot, show = self.fetch_show()
                self.changed(show)
            except (OSError, GuardedLibraryError):
                pass
            self.say(
                (
                    "Collection episode finished and removed from the local queue. "
                    "Nothing starts automatically."
                )
                if removed
                else "Collection episode finished. No next episode started automatically."
            )
