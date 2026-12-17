"""Off-thread discovery for Radio's chapter keys and list."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Media:
    """Take the player snapshot on the UI thread. Workers never query playback."""

    player: int
    play_token: int | None
    feed: str
    url: str
    local: Path | None

    @property
    def searchable(self) -> bool:
        return self.local is not None or bool(self.feed and self.url)


def snapshot(controller: Any) -> Media:
    station = getattr(getattr(controller, "state", None), "station", None)
    try:
        url = str(controller.current_playback_url() or "")
    except Exception:  # noqa: BLE001 - a player with no file may still have a cached episode
        url = ""
    if url.lower().startswith("file:///"):
        from urllib.request import url2pathname

        url = url2pathname(url[7:])
    return Media(
        id(controller),
        getattr(controller, "play_token", None),
        str(getattr(station, "homepage", "") or ""),
        str(getattr(station, "stream_url", "") or ""),
        Path(url) if url and "://" not in url else None,
    )


def find(media: Media) -> tuple[list[Any], str]:
    """Read local tags or a Cast cache entry. An unidentifiable stream needs no I/O."""
    if not media.searchable:
        return [], ""

    from quill.core.paths import app_data_dir
    from quill.core.radio.chapter_lookup import chapters_for_media, identify_episode

    show_id, guid = "", ""
    if media.feed and media.url:
        show_id, guid = identify_episode(app_data_dir(), media.feed, media.url)
    path = media.local
    if path is not None and not path.is_file():
        path = None
    return chapters_for_media(path, show_id=show_id, episode_guid=guid, media_url=media.url)


@dataclass
class Request:
    """One entry per surface. Keep misses too, so songs need only one tag read."""

    media: Media
    direction: int
    result: tuple[list[Any], str] | None = None
    task: Any = None


def submit(host: Any, work: Callable, ready: Callable, failed: Callable) -> Any:
    """Modeless windows can lack both an owner and the app's task manager."""
    from quill.ui.radio.local_media_ui import app_of

    manager = getattr(host, "_task_manager", None) or getattr(app_of(host), "_task_manager", None)
    if manager is None:
        from quill.stability.task_manager import TaskManager

        manager = TaskManager(max_workers=1)

        def finish(callback: Callable) -> Callable:
            def deliver(operation: str, payload: Any) -> None:
                manager.shutdown(wait=False)
                callback(operation, payload)

            return deliver

        ready, failed = finish(ready), finish(failed)
    try:
        return manager.submit("radio-chapters", work, on_success=ready, on_failure=failed)
    except RuntimeError as exc:
        failed("", exc)
        return None
