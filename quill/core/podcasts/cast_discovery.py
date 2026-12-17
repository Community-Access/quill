"""Source-labelled Cast discovery, separate from ranked provider charts."""

from __future__ import annotations

from dataclasses import dataclass, replace
from urllib.parse import urlsplit, urlunsplit

from quill.core.podcasts import apple_podcasts as apple
from quill.core.podcasts.itunes_search import PodcastSearchResult

APPLE = "Apple Podcasts"
INDEX = "Podcast Index"
# Keep network work bounded in the combined shelf, not in the provider charts.
COMBINED_LIMIT = 25


@dataclass(frozen=True, slots=True)
class DiscoveryShow:
    result: PodcastSearchResult
    source: str


def feed_identity(url: str) -> str:
    """Normalize only URL components whose case is not significant."""
    try:
        parts = urlsplit(url.strip())
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username:
            return ""
        return urlunsplit((parts.scheme, parts.netloc.lower(), parts.path or "/", parts.query, ""))
    except ValueError:
        return ""


def combine_shows(
    apple_rows: list[DiscoveryShow], index_rows: list[DiscoveryShow]
) -> list[DiscoveryShow]:
    """One row per verified feed, never one row per display title."""
    merged: list[DiscoveryShow] = []
    seen: dict[str, int] = {}
    for row in [*apple_rows, *index_rows]:
        key = feed_identity(row.result.feed_url)
        if not key:  # An unknown Apple feed is not evidence of a duplicate.
            merged.append(row)
            continue
        index = seen.get(key)
        if index is None:
            seen[key] = len(merged)
            merged.append(row)
        elif merged[index].source != row.source and merged[index].source != "Both":
            merged[index] = replace(merged[index], source="Both")
    return sorted(merged, key=lambda row: row.result.title.casefold())


def apple_show(show: apple.AppleShow) -> DiscoveryShow:
    return DiscoveryShow(
        PodcastSearchResult(
            title=show.name,
            artist=show.artist,
            feed_url=show.feed_url,
            artwork_url=show.artwork_url,
            homepage=show.page_url,
            collection_id=show.collection_id,
        ),
        APPLE,
    )


def resolve_show(row: DiscoveryShow, *, safe_mode: bool) -> PodcastSearchResult:
    apple.refuse_in_safe_mode(safe_mode)
    result = row.result
    if feed_identity(result.feed_url):
        return result
    details = apple.resolve_show_details(result.collection_id, safe_mode=safe_mode)
    if not feed_identity(details.feed_url):
        raise apple.ApplePodcastsError("The directory did not supply a usable publisher feed.")
    return replace(
        result,
        feed_url=details.feed_url,
        artwork_url=details.artwork_url or result.artwork_url,
        homepage=details.homepage or result.homepage,
    )


def index_shows(category: str = "", *, safe_mode: bool) -> list[DiscoveryShow]:
    from quill.core.podcasts import podcast_index_catalog

    return [
        DiscoveryShow(
            PodcastSearchResult(row.title, row.feed_url, row.author, row.artwork_url),
            INDEX,
        )
        for row in podcast_index_catalog.trending(
            limit=COMBINED_LIMIT, category=category, safe_mode=safe_mode
        )
        if feed_identity(row.feed_url)
    ]


def combined_category(
    country: str, genre_id: str, category: str, *, safe_mode: bool
) -> tuple[list[DiscoveryShow], list[str]]:
    """A finite sample from the two sources, with honest partial results."""
    apple.refuse_in_safe_mode(safe_mode)
    from quill.core.podcasts import podcast_index_catalog
    from quill.core.podcasts.podcast_index import PodcastIndexError

    problems: list[str] = []
    apple_rows: list[DiscoveryShow] = []
    index_rows: list[DiscoveryShow] = []
    try:
        chart = apple.fetch_charts(country, genre_id=genre_id, safe_mode=safe_mode)
        apple_rows = [apple_show(show) for show in chart[:COMBINED_LIMIT]]
        ids = [row.result.collection_id for row in apple_rows if not row.result.feed_url]
        lookup = apple.resolve_show_feeds(ids, storefront=country, safe_mode=safe_mode)
        apple_rows = [
            replace(row, result=replace(row.result, feed_url=lookup[row.result.collection_id]))
            if row.result.collection_id in lookup
            else row
            for row in apple_rows
        ]
        if any(not row.result.feed_url for row in apple_rows):
            problems.append("Some Apple feeds could not be matched across directories.")
    except apple.ApplePodcastsError:
        problems.append("Apple could not complete this category lookup.")
    try:
        index_categories = podcast_index_catalog.categories(safe_mode=safe_mode)
        if any(row.name.casefold() == category.casefold() for row in index_categories):
            index_rows = index_shows(category, safe_mode=safe_mode)
        else:
            problems.append("Podcast Index has no matching category.")
    except PodcastIndexError as exc:
        problems.append(str(exc))
    return combine_shows(apple_rows, index_rows), problems


def feed_feature_names(episode: object) -> tuple[str, ...]:
    """What the publisher declares, without downloading an episode or its extras."""
    tags = getattr(episode, "tags", None)
    flags: list[str] = []
    if getattr(episode, "transcript_url", ""):
        flags.append("transcript")
    if getattr(episode, "chapters_url", "") or getattr(tags, "psc_chapters", ()):
        flags.append("chapters")
    if any(
        str(getattr(entry, "mime_type", "")).lower().startswith("audio/")
        for entry in getattr(tags, "alternates", ())
    ):
        flags.append("alternate audio")
    return tuple(flags)


def feed_feature_summary(episodes: list[object]) -> str:
    if not episodes:
        return ""
    flags = [feed_feature_names(episode) for episode in episodes]
    names = (
        ("transcript", "Transcripts"),
        ("chapters", "Chapters"),
        ("alternate audio", "Alternate audio"),
    )
    found = [
        f"{label}: {count} of {len(episodes)}"
        for key, label in names
        if (count := sum(key in row for row in flags))
    ]
    if not found:
        return "No transcripts, chapters, or alternate audio listed for these episodes."
    return "In the recent episodes shown: " + "; ".join(found) + "."
