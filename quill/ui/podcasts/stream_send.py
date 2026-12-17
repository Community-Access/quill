"""Translate Cast rows to the shared Stream sender."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.devices.vr_stream import SendItem, StreamError
from quill.core.podcasts import audio_export
from quill.core.podcasts.published_date import parse_published
from quill.ui.podcasts.copy_files import Pairs, selection_pairs
from quill.ui.podcasts.manager_lookups import download_id


class Episodes:
    def __init__(self, host: Any, pairs: Pairs):
        self.host = host
        self.pairs = pairs
        self.pending: dict[str, Any] = {}

    def start(self) -> None:
        from quill.ui.podcasts.show_actions import enqueue_episode_download

        for show, episode in self.pairs:
            if episode.downloaded_path and Path(episode.downloaded_path).is_file():
                continue
            if show is None:
                raise StreamError("Download the missing episode in Cast first.")
            key = download_id(show, episode)
            enqueue_episode_download(
                self.host._podcast_download_queue,
                self.host._podcast_download_root(),
                show,
                episode,
                item_id=key,
                library=self.host._podcast_library,
            )
            self.pending[key] = episode

    def ready(self, seconds: float) -> list[SendItem] | None:
        for key, episode in list(self.pending.items()):
            row = self.host._podcast_download_queue.get(key)
            state = audio_export.poll_state(row, seconds)
            if state == audio_export.WAITING:
                continue
            if state != audio_export.READY:
                raise StreamError(
                    audio_export.failed(episode.title, str(getattr(row, "error", "") or state))
                )
            episode.downloaded_path = str(row.destination)
            del self.pending[key]
        if self.pending:
            return None
        return [
            SendItem(
                Path(ep.downloaded_path),
                ep.title,
                show.title if show else "Podcasts",
                parse_published(ep.published),
            )
            for show, ep in self.pairs
        ]


def send(host: Any) -> None:
    from quill.ui.send_to_vr_stream import show_sender

    pairs, _, _ = selection_pairs(host)
    if not pairs:
        host._announce("Select episodes, a podcast or a playlist first.")
        return
    episodes = Episodes(host, pairs)
    show_sender(host, len(pairs), episodes.start, episodes.ready)
