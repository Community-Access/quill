"""Resolve Apple's chart episode identity to a publisher RSS episode, not a title."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit

from quill.core.podcasts import apple_podcasts as apple
from quill.core.podcasts.cast_discovery import feed_identity
from quill.core.podcasts.feed_reader import fetch_and_parse_feed
from quill.core.podcasts.models import PodcastEpisode


@dataclass(frozen=True, slots=True)
class ChartEpisode:
    episode_id: str
    show_id: str
    label: str
    page_url: str


def episode_row(row: apple.AppleShow) -> ChartEpisode | None:
    try:
        url = urlsplit(row.page_url)
    except ValueError:
        return None
    matched = re.fullmatch(r"/[a-z]{2}/podcast/(?:[^/]+/)?id([0-9]+)", url.path)
    if (
        url.scheme != "https"
        or url.netloc != "podcasts.apple.com"
        or not matched
        or not re.fullmatch(r"[0-9]+", row.collection_id)
        or parse_qs(url.query).get("i") != [row.collection_id]
    ):
        return None
    return ChartEpisode(row.collection_id, matched[1], row.display_name, row.page_url)


def chart_episodes(country: str, *, safe_mode: bool = False) -> list[ChartEpisode]:
    rows = apple.fetch_charts(country, kind=apple.CHART_EPISODES, count=25, safe_mode=safe_mode)
    return [entry for row in rows if (entry := episode_row(row)) is not None]


def lookup_identity(row: ChartEpisode, payload: object) -> tuple[str, str] | None:
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        return None
    matches = [
        r
        for r in results
        if isinstance(r, dict)
        and r.get("kind") == "podcast-episode"
        and str(r.get("trackId")) == row.episode_id
        and str(r.get("collectionId")) == row.show_id
    ]
    shows = [
        r
        for r in results
        if isinstance(r, dict)
        and r.get("kind") == "podcast"
        and str(r.get("collectionId")) == row.show_id
    ]
    if len(matches) != 1 or len(shows) != 1:
        return None
    feed, guid = shows[0].get("feedUrl"), matches[0].get("episodeGuid")
    if not isinstance(feed, str) or not isinstance(guid, str) or not guid.strip():
        return None
    episode_feed = matches[0].get("feedUrl")
    if (
        not isinstance(episode_feed, str)
        or not feed_identity(feed)
        or feed_identity(feed) != feed_identity(episode_feed)
    ):
        return None
    return feed, guid


def resolve_episode(
    row: ChartEpisode,
    country: str,
    *,
    safe_mode: bool = False,
) -> tuple[str, str, PodcastEpisode] | None:
    apple.refuse_in_safe_mode(safe_mode)
    query = urlencode({
        "id": row.show_id,
        "entity": "podcastEpisode",
        "limit": 50,
        "country": country,
    })
    identity = lookup_identity(
        row, json.loads(apple._fetch(f"https://itunes.apple.com/lookup?{query}"))
    )
    if identity is None:
        return None
    feed, guid = identity
    parsed = fetch_and_parse_feed(feed, safe_mode=safe_mode)
    matches = [episode for episode in parsed.episodes if episode.guid == guid]
    return (feed, parsed.title, matches[0]) if len(matches) == 1 else None
