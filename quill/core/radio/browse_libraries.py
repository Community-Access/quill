"""The four *libraries* in the browse tree, as opposed to the radio directories.

Apple Podcasts, the Internet Archive, LibriVox and Project Gutenberg answer a
different question from a station directory -- they hold *works* with beginnings
and endings rather than streams that are simply on -- and they behave
differently for it: their rows resume, they can be downloaded, and they are
grouped apart in federated search.

Extracted from ``browse_sources`` under GATE-11 (extract, never rebaseline) when
the empty-versus-broken reporting arrived. The dispatch table still lives there;
these are just the handlers it calls, and keeping the family together makes the
shared shape visible -- every one of them is "walk a catalogue, return
``BrowseNode``s, never raise".

wx-free, strict-typed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from quill.core.radio.browse_nodes import BrowseNode, action, folder, leaf, make_id
from quill.core.radio.models import RadioStation

if TYPE_CHECKING:
    from quill.core.podcasts.feed_reader import FeedInfo
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

# --- Apple Podcasts -----------------------------------------------------------

#: Said once per country row, so nobody reads "Germany" as "German-language".
STOREFRONT_NOTE = "Apple chart for this country, any language"


def _browse_apple(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    from quill.core.podcasts import apple_podcasts as apple

    if not (args and args[0]):
        # Subscriptions first: the shows already followed are the ones a
        # listener comes back for, and before this folder existed a
        # subscription vanished into Quill Cast with no way to find it from
        # the app that made it ("how do I find those that are subscribed?").
        # The badge is the follow count; the old explanatory note read as a
        # sentence glued to the name on every visit ("Subscriptions (shows
        # you follow, shared with Quill Cast) Closed") and is gone.
        from quill.core.paths import app_data_dir
        from quill.core.podcasts.subscriptions import load_library

        followed = sum(1 for s in load_library(app_data_dir()).shows if s.feed_url)
        return [
            folder(
                make_id("mypodcasts"),
                f"Subscriptions ({followed})" if followed else "Subscriptions",
            ),
            # A storefront is a *country's* chart, not a language filter: an
            # English show charting in Germany is in Germany's (item 43).
            *(
                folder(make_id("apple", code), name, note=STOREFRONT_NOTE)
                for code, name in apple.DEFAULT_STOREFRONTS
            ),
        ]
    storefront = args[0]
    # Both chart kinds Apple publishes: the top shows, and the top individual
    # episodes, which answers "what is everyone listening to right now" rather
    # than "which shows are big".
    nodes = [
        folder(make_id("applechart", storefront, kind), label) for kind, label in apple.CHART_KINDS
    ]
    nodes += [
        folder(make_id("applegenre", storefront, genre.genre_id), genre.name)
        for genre in apple.fetch_genres(safe_mode=safe_mode)
    ]
    return nodes


def _browse_apple_chart(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """One of Apple's storefront charts, whole and unfiltered."""
    from quill.core.podcasts import apple_podcasts as apple

    storefront = args[0] if args else "us"
    kind = args[1] if len(args) > 1 else apple.CHART_SHOWS
    return [
        folder(
            make_id("appleshow", show.collection_id),
            show.display_name,
            note="explicit" if show.explicit else "",
        )
        for show in apple.fetch_charts(storefront, kind=kind, safe_mode=safe_mode)
    ]


def _browse_apple_genre(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    from quill.core.podcasts import apple_podcasts as apple

    storefront = args[0] if args else "us"
    genre_id = args[1] if len(args) > 1 else ""
    nodes: list[BrowseNode] = []
    if genre_id:
        node = apple.genres_in(apple.fetch_genres(safe_mode=safe_mode), genre_id)
        for child in node.subgenres if node is not None else ():
            nodes.append(folder(make_id("applegenre", storefront, child.genre_id), child.name))
    for show in apple.fetch_charts(storefront, genre_id=genre_id, safe_mode=safe_mode):
        nodes.append(
            folder(
                make_id("appleshow", show.collection_id),
                show.display_name,
                note="explicit" if show.explicit else "",
            )
        )
    return nodes


def _feed_episode_leaves(feed_url: str, *, safe_mode: bool, source: str) -> list[BrowseNode]:
    """A show's episodes, straight from its own RSS feed."""
    from quill.core.podcasts.feed_reader import fetch_and_parse_feed

    info = fetch_and_parse_feed(feed_url, safe_mode=safe_mode)
    return _episode_leaves(info, feed_url, source=source)


def _episode_leaves(
    info: FeedInfo, feed_url: str, *, source: str, private: bool = False
) -> list[BrowseNode]:
    """Render an already-fetched feed's episodes as playable rows.

    Split from the fetch so the Subscriptions path can fold the same fetch
    into the shared library (:func:`_sync_subscribed_episodes`) without
    asking the publisher twice.
    """
    from quill.core.podcasts.artwork import artwork_for
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.show_notes import html_to_plain_text

    show = PodcastShow(
        id="browse",
        title=getattr(info, "title", "Podcast"),
        feed_url=feed_url,
        artwork_url=getattr(info, "artwork_url", ""),
        artwork_alt=getattr(info, "artwork_alt", ""),
    )
    nodes: list[BrowseNode] = []
    for episode in info.episodes:
        if not episode.audio_url:
            continue
        # An episode with a transcript gets a node id that carries the
        # transcript's address and type, so View Transcript on the row can
        # fetch it without playing anything (see browse_tree_menu).
        node_id = (
            make_id("podepisode", episode.transcript_url, episode.transcript_type or "")
            if episode.transcript_url
            else ""
        )
        description = str(getattr(episode, "description", "") or "")
        nodes.append(
            leaf(
                RadioStation(
                    name=episode.title,
                    stream_url=episode.audio_url,
                    homepage=feed_url,
                    source=source,
                    is_recording=True,
                    # The publisher's own description, de-HTML-ed, so Station
                    # Details answers "what is this episode about?" instead of
                    # showing two addresses and nothing else.
                    # getattr: a feed parser that carried no description at
                    # all is a feed with no show notes, not a crash.
                    notes=html_to_plain_text(description),
                    notes_html=description,
                    artwork=None if private else artwork_for(show, episode),
                ),
                node_id=node_id,
                note="transcript available" if episode.transcript_url else "",
            )
        )
    return nodes


def _browse_apple_show(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """A show's episodes, straight from its own RSS feed.

    This is where Apple stops being involved: the collection id resolves to a
    ``feedUrl`` and the publisher's feed supplies everything after it. No key at
    any step, and nothing in the playback path depends on Apple.
    """
    from quill.core.podcasts import apple_podcasts as apple

    if not args or not args[0]:
        return []
    feed_url = apple.resolve_feed_url(args[0], safe_mode=safe_mode)
    if not feed_url:
        return []
    return _feed_episode_leaves(feed_url, safe_mode=safe_mode, source="Apple Podcasts")


def _my_podcast_level(library: PodcastLibrary, folder_id: str | None) -> list[BrowseNode]:
    """One level of the shared library: subfolders first, then the shows filed
    there -- the same shape Quill Cast's manager tree shows, because it is the
    same library. Folder badges count the whole subtree, show badges the show;
    both use the shared counters, so the two apps can never disagree.
    """
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.radio_listens import finished_audio_urls
    from quill.core.podcasts.sorting import unheard_count, unheard_count_for_folder

    if folder_id is None and not library.shows and not library.folders:
        # An empty Subscriptions branch offers the three ways in instead of
        # nothing -- rows that act (browse_actions), and that stop appearing
        # the moment the library holds anything.
        return [
            action("addpodcasturl", "Add a Podcast by URL..."),
            action("importpodcastsopml", "Import Podcasts from OPML..."),
            action("searchpodcasts", "Search for a Podcast..."),
        ]

    # Radio's own finished listens, subtracted from every badge on this level:
    # an episode heard to the end HERE is finished now, even though the shared
    # library only learns it at Cast's next merge (the clobber-safe handoff).
    # Without this, finishing an episode left its show counting it unheard.
    heard_here = finished_audio_urls(app_data_dir())

    def show_label(show: PodcastShow) -> str:
        # The unheard badge reads from the shared library's own episode
        # state -- the same count Quill Cast shows. Browsing a show's episodes
        # here syncs that state (see _browse_my_podcast_show), so the badge
        # appears without ever opening Cast.
        name = show.title or show.feed_url
        unheard = unheard_count(show, exclude_audio=heard_here)
        return f"{name} ({unheard} unplayed)" if unheard else name

    nodes: list[BrowseNode] = []
    subfolders = sorted(
        (f for f in library.folders if f.parent_folder_id == folder_id),
        key=lambda f: f.name.casefold(),
    )
    for child in subfolders:
        unheard = unheard_count_for_folder(library, child.id, exclude_audio=heard_here)
        nodes.append(
            folder(
                make_id("mypodcastfolder", child.id),
                f"{child.name} ({unheard} unplayed)" if unheard else child.name,
            )
        )
    shows = sorted(
        (s for s in library.shows if s.feed_url and s.folder_id == folder_id),
        key=lambda s: (s.title or s.feed_url).casefold(),
    )
    nodes.extend(
        folder(
            make_id("mypodcastshow", show.feed_url),
            show_label(show)
            + (
                " (open and download in QUILL Cast)"
                if getattr(show, "public_collection_only", False)
                else ""
            ),
        )
        for show in shows
    )
    return nodes


def _browse_my_podcasts(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """The shows in the shared podcast library -- the ones Quill Cast has.

    A purely local read: listing what you follow costs no network. Folders
    created in Quill Cast (or arriving inside an imported OPML file) appear
    here as folders; each show's node carries the feed URL itself, so opening
    it goes straight to the publisher's feed with no directory in between.
    """
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.subscriptions import load_library

    return _my_podcast_level(load_library(app_data_dir()), None)


def _browse_my_podcast_folder(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """A library folder's own subfolders and shows; the node id is the folder id."""
    if not args or not args[0]:
        return []
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.subscriptions import load_library

    return _my_podcast_level(load_library(app_data_dir()), args[0])


def _merge_for_inbox(
    library: PodcastLibrary, show: PodcastShow, fetched: list[PodcastEpisode]
) -> int:
    """Merge a feed; on its first read, only the newest episode is Inbox news."""
    from quill.core.podcasts.inbox_everything import start_at_newest
    from quill.core.podcasts.subscriptions import merge_episodes

    first_read = not show.episodes
    gained = merge_episodes(show, fetched)
    if first_read:
        start_at_newest(library, show)
    return gained


def _sync_subscribed_episodes(feed_url: str, fetched: list[PodcastEpisode]) -> None:
    """Fold a just-fetched episode list into the shared library, and save.

    This is what makes the unheard badges real from Radio's side: a show
    followed here (or imported from OPML) has an empty episode list in the
    store until someone syncs it, and before this only Quill Cast's refresh
    did. Browsing the show already fetched the feed -- folding the result in
    costs no extra network. ``merge_episodes`` keeps local state (played,
    position) untouched, and the save happens only when episodes were
    actually gained, so an ordinary re-browse never churns the store.
    """
    if not fetched:
        return
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.subscriptions import (
        PodcastLibraryReadError,
        load_library,
        save_library,
    )

    data_dir = app_data_dir()
    library = load_library(data_dir, strict=True)
    show = next((s for s in library.shows if s.feed_url == feed_url), None)
    if (
        show is None
        or getattr(show, "public_collection_only", False)
        or not _merge_for_inbox(library, show, fetched)
    ):
        return
    try:
        save_library(data_dir, library)
    except PodcastLibraryReadError:
        # A Cast save won the race. Reapply only this feed's new episodes
        # to the latest version, once. An unfollow or replacement wins.
        latest = load_library(data_dir, strict=True)
        current = latest.find_show(show.id)
        if (
            current is None
            or current.feed_url != feed_url
            or getattr(current, "public_collection_only", False)
        ):
            return
        if _merge_for_inbox(latest, current, fetched):
            save_library(data_dir, latest)


def _browse_my_podcast_show(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """A subscribed show's episodes; the node id *is* the feed address.

    Capped at the newest ``subscription_episode_limit`` (Preferences; 0 = all).
    Feeds publish newest-first, so the slice is the recent ones -- deliberately
    Radio's one podcast setting, with the full archive living in Quill Cast.
    """
    if not args or not args[0]:
        return []
    from quill.core.paths import app_data_dir
    from quill.core.podcasts.feed_reader import fetch_and_parse_feed
    from quill.core.podcasts.radio_listens import feed_credentials
    from quill.core.podcasts.subscriptions import load_library
    from quill.core.radio.history import load_history

    saved = load_library(app_data_dir(), strict=True).find_show_by_feed_url(args[0])
    if saved is not None and getattr(saved, "public_collection_only", False):
        return []  # Radio cannot stream these guarded-download podcasts.
    limit = load_history(app_data_dir()).subscription_episode_limit
    # The same same-host credentials Quill Cast attaches: a private feed that
    # works there must list its episodes here, not read as broken.
    username, password = feed_credentials(app_data_dir(), args[0])
    info = fetch_and_parse_feed(args[0], username=username, password=password, safe_mode=safe_mode)
    _sync_subscribed_episodes(args[0], info.episodes)
    leaves = _episode_leaves(
        info, args[0], source="Subscribed Podcasts", private=bool(username or password)
    )
    return leaves[:limit] if limit > 0 else leaves


# --- AudioPub (community audio) ----------------------------------------------
# v1 is Discover only: the one JSON endpoint AudioPub's own source implements
# for clients. Newest/popular/search/live exist server-side but have no public
# API; the plan of record is to ask the developer for one, not to scrape.


def _browse_audiopub(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    return [
        folder(
            make_id("audiopubdiscover", "1"),
            "Discover",
            note="a random fifty, different every time",
        )
    ]


def _browse_audiopub_discover(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    from quill.core.radio import audiopub

    page = int(args[0]) if args and args[0].isdigit() else 1
    nodes: list[BrowseNode] = [
        leaf(station, note=", ".join(station.tags))
        for station in audiopub.discover(page, safe_mode=safe_mode)
    ]
    if nodes:
        nodes.append(folder(make_id("audiopubdiscover", str(page + 1)), "More to discover"))
    return nodes


# --- Project Gutenberg audio --------------------------------------------------
# Served from the shelf Refresh Audiobook List downloads (core/radio/
# gutenberg_shelf.py), not from Gutendex page by page: on 2026-12-26 Gutendex's
# audio query answered 503 after 105 seconds, and a branch that depends on it
# reads as empty whenever it is down. A book's recordings are looked up when it
# is opened -- one small record per book, cached for a month.

#: The action row the branch offers while the shelf is not downloaded yet; it
#: runs the same download as Refresh Audiobook List (ui/radio/gutenberg_shelf_ui).
GUTENBERG_DOWNLOAD_ACTION = "gutenbergdownload"
GUTENBERG_DOWNLOAD_LABEL = "Download the Audiobook List"
GUTENBERG_NOT_DOWNLOADED = (
    "not downloaded yet; Refresh Audiobook List on the Station menu does the same"
)


def _browse_gutenberg(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    from quill.core.radio import gutenberg_shelf, gutendex

    shelf = gutenberg_shelf.load()
    if shelf is None:
        return [
            action(
                GUTENBERG_DOWNLOAD_ACTION, GUTENBERG_DOWNLOAD_LABEL, note=GUTENBERG_NOT_DOWNLOADED
            )
        ]
    nodes = [folder("gutenbergtopic", "All Audiobooks", child_count=len(shelf.books))]
    nodes += [
        folder(make_id("gutenbergtopic", slug), label) for slug, label in gutendex.BROWSE_TOPICS
    ]
    nodes += [
        folder(make_id("gutenberglang", code), f"In {label}")
        for code, label in gutendex.BROWSE_LANGUAGES
    ]
    return nodes


def _gutenberg_books(*, topic: str = "", language: str = "") -> list[BrowseNode]:
    """The downloaded shelf's books under a topic or language, as openable folders."""
    from quill.core.radio import gutenberg_shelf

    shelf = gutenberg_shelf.load()
    if shelf is None:
        return [
            action(
                GUTENBERG_DOWNLOAD_ACTION, GUTENBERG_DOWNLOAD_LABEL, note=GUTENBERG_NOT_DOWNLOADED
            )
        ]
    return [
        folder(make_id("gutenbergbook", book.book_id), book.title, note=book.authors)
        for book in gutenberg_shelf.matching(shelf, topic=topic, language=language)
    ]


def _browse_gutenberg_topic(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    return _gutenberg_books(topic=args[0] if args else "")


def _browse_gutenberg_lang(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    return _gutenberg_books(language=args[0] if args else "")


def _browse_gutenberg_book(args: list[str], *, safe_mode: bool) -> list[BrowseNode]:
    """One book's recordings, playable. Raises in Safe Mode or an outage with
    nothing cached, so the tree says it could not be reached, not "empty"."""
    from quill.core.radio import gutenberg_shelf

    book = gutenberg_shelf.find(args[0]) if args else None
    if book is None:
        return []
    return [leaf(station) for station in gutenberg_shelf.recordings(book, safe_mode=safe_mode)]
