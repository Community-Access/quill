"""Look up an exact Cast episode for a local draft. No download or account access."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from quill.core.media.player_catalogue import public_source
from quill.core.media.player_tools import short_text

SHARE = "ext.com.quill.playershare.share"


@dataclass(frozen=True, slots=True)
class EpisodeDraft:
    show: str
    title: str
    where: str
    link: str = ""
    feed: str = ""


def _shareable(feed: str, guid: str) -> bool:
    if not public_source(feed) or "?" in feed or len(feed) > 512:
        return False
    path = unquote(urlsplit(feed).path).lower()
    if any(word in path for word in ("token", "private", "auth", "premium", "secret", "key=")):
        return False
    if not guid or len(guid) > 256 or not guid.isprintable() or any(c in guid for c in "?#@\\"):
        return False
    if "://" in guid:
        return public_source(guid)
    return "/" not in guid and ":" not in guid


def episode_draft(path: str, position_ms: int, data_dir: Path) -> EpisodeDraft | None:
    """Match the exact audio URL or saved file. Never guess a feed from a title."""
    from quill.core.podcasts import share_links
    from quill.core.podcasts.subscriptions import load_library

    if not path:
        return None
    web = "://" in path
    match = None
    for show in load_library(data_dir).shows:
        if show.is_local:
            continue
        for episode in show.episodes:
            if web:
                if path != episode.audio_url:
                    continue
            elif not episode.downloaded_path or os.path.normcase(
                os.path.normpath(episode.downloaded_path)
            ) != os.path.normcase(os.path.normpath(path)):
                continue
            if match is not None:
                return None
            show_name = short_text(show.feed_title) or short_text(show.title)
            title = short_text(episode.title)
            if not title:
                return None
            feed = show.feed_url
            link = ""
            if not show.feed_username and _shareable(feed, episode.guid):
                link = share_links.build_link(feed, episode.guid, position_ms)
            match = EpisodeDraft(
                show_name,
                title,
                share_links.spoken_position(position_ms),
                link,
                feed if link else "",
            )
    return match
