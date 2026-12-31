"""Auto-download: the acquisition policy (1.1.0).

Through 1.0.x Cast had a retention policy and no acquisition policy. It knew
what to throw away and nothing about what to fetch, so an episode arrived on
disk only because somebody asked for it -- or, with Always Sync, because
*everything* did. There was no "keep the newest three ready".

That gap sits under several others. An auto-queued show wants its episodes
downloaded; a queue-expiration limit is only meaningful if things arrive
without being asked for; "subscribe and press play" is the difference between
a podcast app and a feed reader.

This module decides *which* episodes should be on disk. It never downloads
anything itself -- it returns the episodes a caller should enqueue, so the
policy is testable without a network, a thread, or a file.

wx-free, strict-typed.
"""

from __future__ import annotations

import heapq

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.published_date import published_key
from quill.core.podcasts.subscriptions import PodcastLibrary


def _newest(episodes: list[PodcastEpisode], count: int) -> list[PodcastEpisode]:
    """The *count* newest episodes (``count < 0`` = all of them), newest first.

    ``published`` is the feed's own string, RFC 2822 or ISO 8601, read as a
    date (#3224): ordered as text, RSS dates sorted by weekday name.

    ``nlargest`` rather than a full sort for the usual "newest three" case:
    this runs for every show on every refresh, and over a very large library
    that is the difference between a linear pass and sorting a few hundred
    thousand episodes to look at nine of them. (Earshot hit exactly this --
    resolving every episode of every imported show just to pick the few most
    recent ones was one of the memory spikes that made large OPML imports
    unusable there.)
    """
    key = lambda episode: (published_key(episode.published), episode.title)  # noqa: E731
    if count < 0 or count >= len(episodes):
        return sorted(episodes, key=key, reverse=True)
    return heapq.nlargest(count, episodes, key=key)


def episodes_to_auto_download(
    library: PodcastLibrary,
    show: PodcastShow,
    *,
    queued_guids: frozenset[str] = frozenset(),
    inbox_guids: frozenset[str] = frozenset(),
) -> list[PodcastEpisode]:
    """Which of *show*'s episodes the auto-download policy wants on disk.

    Newest ``auto_download_count`` episodes (``-1`` = the whole catalog,
    ``0`` = none), plus -- whatever that count is -- anything queued or in the
    Inbox when the matching toggle is on. Already-downloaded episodes and
    stream-only overrides are excluded, so this is safe to call on every
    refresh: it returns work, not intentions.

    Callers pass the guids already in the Play Queue / Inbox rather than
    having this module recompute them, because the caller usually just built
    those sets for its own reasons.
    """
    if getattr(show, "public_collection_only", False):
        return []
    settings = library.effective_settings(show)
    # A metered connection holds automatic downloads, and only automatic ones:
    # this function *is* the automatic policy, so the guard belongs here rather
    # than at the download call site, where a download somebody pressed would
    # be caught by it too. Unknown counts as unmetered -- refusing to download
    # on a guess is worse than downloading (core/net_metered).
    #
    # The off-peak window rides the same guard, and for the same reason: both
    # answer "may automatic work start right now?", and a caller that had to
    # ask them separately would eventually ask only one.
    from quill.core.podcasts.show_policy import download_allowed_now

    if not download_allowed_now(library, show):
        return []
    # A stream-by-default show downloads nothing *on its own*: the listener
    # asked for streaming, and filling their disk anyway would be a surprise.
    # But it still fetches what the listener chose by name -- a per-episode
    # "download" override, and, with Download Queued Episodes on, whatever is
    # in the Play Queue. Until 2026-11-18 this returned [] here, before either
    # was asked, so both silently did nothing for a streaming show (Chris Nova:
    # "I thought I set whatever I put in the queue to download").
    streaming = settings.playback_mode != "download" and not show.is_local
    count = 0 if streaming else settings.effective_auto_download_count
    # Episode Filters are an *acquisition* decision too, not only a triage
    # one: an episode this podcast's rules rejected must not then be fetched
    # automatically, or the filter would have saved the triage and none of the
    # disk. Excluded before the newest-N slice rather than after it, so a
    # filtered segment can never consume a wanted episode's slot -- which is
    # the same guarantee Earshot bought with a separate insertion budget, got
    # here for free because Cast stores the whole feed either way.
    #
    # Only when the podcast's filter is given the download scope: somebody who
    # wants the segment kept out of their Inbox but still on disk has said
    # something perfectly sensible, and this is where it is honoured.
    from quill.core.podcasts.episode_filter_maintenance import visible
    from quill.core.podcasts.models_filters import SCOPE_DOWNLOAD

    eligible = visible(library, show, show.episodes, SCOPE_DOWNLOAD)
    wanted: list[PodcastEpisode] = []
    if count != 0:
        wanted.extend(_newest(eligible, count))
    # An episode marked "download" by hand is one somebody asked for by name,
    # whatever the automatic count says -- and it is how a backfill on subscribe
    # (7.2) turns into actual bytes: the subscribe path marks the episodes it
    # was told to collect, and the next acquisition pass fetches them. A
    # stream-only override is honoured in the other direction below.
    wanted.extend(e for e in eligible if e.mode_override == "download")
    if settings.auto_download_queued and queued_guids:
        wanted.extend(e for e in show.episodes if e.guid in queued_guids)
    # Inbox membership is a mode, not a flag: under opt-out, an unmarked show
    # *is* in the Inbox. Asked of one helper so auto-download can never
    # disagree with what the Inbox itself shows.
    from quill.core.podcasts.inbox import in_inbox

    if not streaming and settings.auto_download_inbox and inbox_guids and in_inbox(library, show):
        wanted.extend(e for e in show.episodes if e.guid in inbox_guids)
    seen: set[str] = set()
    result: list[PodcastEpisode] = []
    for episode in wanted:
        if episode.guid in seen:
            continue
        seen.add(episode.guid)
        if episode.downloaded_path or episode.mode_override == "stream":
            continue
        if not episode.audio_url:
            continue
        result.append(episode)
    return result


def download_when_queued(
    library: PodcastLibrary, show: PodcastShow, episode: PodcastEpisode
) -> bool:
    """Should an episode be fetched *now*, because it was just queued?

    Download Queued Episodes, applied the moment the episode joins the queue
    rather than at the show's next refresh, whatever the show's playback mode
    (Chris Nova, 2026-11-18). Not when it is already here, marked stream-only,
    the show is paused, or a metered connection or off-peak window holds
    automatic downloads.
    """
    from quill.core.podcasts.show_policy import download_allowed_now

    settings = library.effective_settings(show)
    if getattr(show, "public_collection_only", False):
        return False
    if not settings.auto_download_queued or show.paused or show.is_local:
        return False
    if episode.downloaded_path or episode.mode_override == "stream":
        return False
    return bool(episode.audio_url) and download_allowed_now(library, show)


def route_new_episodes(
    library: PodcastLibrary, show: PodcastShow, new_episodes: list[PodcastEpisode]
) -> int:
    """Auto-Queue: put a show's brand-new episodes into the Play Queue.

    Returns how many were queued. Called with exactly the episodes a refresh
    reported as new, so a show that has been auto-queueing for a year never
    re-queues its back catalog. An episode already queued (or already played)
    is skipped.
    """
    if not show.auto_queue:
        return 0
    from quill.core.podcasts.episode_filter_maintenance import hide_predicate
    from quill.core.podcasts.models_filters import SCOPE_QUEUE
    from quill.core.podcasts.show_policy import queue_candidates

    # Which end of the catalogue to work from. Newest-first is the news-show
    # assumption Cast shipped with; oldest-unplayed is how somebody starts a
    # series at the beginning, and it has to look at the whole catalogue rather
    # than at what just arrived -- for a finished series nothing ever arrives.
    new_episodes = queue_candidates(library, show, new_episodes)

    # Belt and braces: the refresh already hands this function only the
    # episodes the filter allows under the queue scope. Asked again because
    # Auto-Queue is the one route that puts an episode straight in front of
    # the listener, and a filter that leaks there is worse than one that does
    # not exist.
    hidden = hide_predicate(library, show, SCOPE_QUEUE)
    queued = 0
    for episode in new_episodes:
        if episode.played:
            continue
        if hidden is not None and hidden(episode):
            continue
        if library.queue_episode(show.id, episode.guid, "Auto-Queue"):
            queued += 1
    return queued


__all__ = ["download_when_queued", "episodes_to_auto_download", "route_new_episodes"]
