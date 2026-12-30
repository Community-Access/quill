"""Feed Repair, wired into Cast: when to search, and what is said about it.

The engine (:mod:`quill.core.podcasts.feed_repair`) and its bookkeeping
(:mod:`quill.core.podcasts.feed_repair_store`) are wx-free; this is the thin
part that knows about the window: a refresh reports each failure and success
here, a search runs on the task manager, and a find is said once.

Three ways a search starts:

* **By itself**, after a feed has failed a permanent way three checks in a row
  over a week (``feed_repair_store.needs_search``), or when a feed that loads
  has had its newest episodes gone for a day (podcastfix.md item 5,
  ``needs_episode_search``), when "Look for a new address when a feed stops
  working" is on (it is, unless turned off) and Cast is not in Safe Mode.
* **Find New Address** on one show (:func:`find_new_address`: the show's own
  menu in the tree and in Favorites, and Feed Check -- one command, one name,
  one sentence).
* **Look Again** in Review Feed Repairs.

A search after a failing feed that finds nothing still puts the show in Needs
Review: knowing that a show has probably ended is worth a line too. A search
for a feed that still loads, or one asked for by hand, lists the show only
when it found somewhere to go -- a show in review is not refreshed, and a feed
that loads must not stop being read on a guess.

**The episode check** (podcastfix.md item 5): after a refresh reads a feed, at
most once a day, its newest episode is opened with the same 1 KB read Feed
Repair uses, and the second only when the first does not start. Both gone is
recorded ("Episodes gone" in Feed Check), said once, and a day later -- if
still so -- starts a search. A private feed is never checked this way: its
episodes may need the sign-in, which this read never carries.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from typing import Any

from quill.core.podcasts import check_state, feed_problems, feed_repair_store
from quill.core.podcasts.feed_repair import RepairFindings, find_repair
from quill.core.podcasts.feed_repair_report import summary

logger = logging.getLogger(__name__)

__all__ = [
    "SETTING",
    "after_failure",
    "after_success",
    "check_episodes",
    "find_new_address",
    "queue_dead_imports",
    "search_enabled",
    "start_search",
]

#: The library setting that lets a refresh start a search by itself.
SETTING = "feed_repair_search"

#: Show ids with a search in flight, so a second trigger never doubles one.
_RUNNING: set[str] = set()
#: Show ids whose newest episodes are being opened (the episode check).
_EPISODES_RUNNING: set[str] = set()


def search_enabled(host: Any) -> bool:
    """Whether a search may start by itself (never in Safe Mode)."""
    if getattr(host, "_safe_mode", False):
        return False
    from quill.core.podcasts.show_policy import setting

    return bool(setting(host._podcast_library, None, SETTING))


def after_success(host: Any, show: Any) -> None:
    """A refresh read *show*: any failure run is over. Once a day, also see
    whether its newest episodes still start (podcastfix.md item 5)."""
    feed_repair_store.note_success(host._podcast_library, show)
    check_episodes(host, show)


def _newest_audio(show: Any, count: int = 2) -> list[str]:
    from quill.core.podcasts.sorting import sort_episodes

    ordered = sort_episodes(list(show.episodes), "date_newest")
    return [e.audio_url for e in ordered if e.audio_url][:count]


def _episode_pool(host: Any) -> Any:
    """The feed checks' own small pool, so a daily episode check over a large
    library never queues in front of a download or a search."""
    from quill.ui.podcasts.feed_refresh import feed_check_pool

    return feed_check_pool(host)


def check_episodes(host: Any, show: Any) -> bool:
    """Open *show*'s newest episodes, at most once a day. Returns whether a
    check started."""
    if getattr(host, "_safe_mode", False):
        return False
    if (
        getattr(show, "public_collection_only", False)
        or show.is_local
        or not show.feed_url
        or show.feed_username
    ):
        return False
    library = host._podcast_library
    show_id = str(show.id)
    if show_id in _EPISODES_RUNNING or not check_state.episode_check_due(library, show):
        return False
    urls = _newest_audio(show)
    if len(urls) < 2:
        return False
    # Stamped now, not when it answers: a second refresh within the hour must
    # not open the same two files again while the first check is still out.
    check_state.record_episode_check(library, show, None)
    _EPISODES_RUNNING.add(show_id)

    def work() -> bool | None:
        from quill.core.podcasts.feed_repair_sources import newest_episodes_gone

        return newest_episodes_gone(urls)

    def done(_op: str, gone: bool | None) -> None:
        _EPISODES_RUNNING.discard(show_id)
        current = host._podcast_library.find_show(show_id)
        if current is None:
            return
        newly = check_state.record_episode_check(host._podcast_library, current, gone)
        host._save_podcast_library()
        if newly:
            host._announce(
                f"{current.title}'s feed loads, but its newest episodes no longer "
                "download. Feed Check lists it, and Find New Address can look for "
                "where the show went."
            )
        since = check_state.episodes_gone_since(host._podcast_library, current)
        if search_enabled(host) and feed_repair_store.needs_episode_search(
            host._podcast_library, current, since
        ):
            start_search(
                host,
                current,
                kind=feed_repair_store.EPISODES_GONE,
                sentence=feed_repair_store.EPISODES_GONE_SENTENCE,
                quiet=True,
                list_not_found=False,
            )

    def failed(_op: str, error: BaseException) -> None:
        _EPISODES_RUNNING.discard(show_id)
        logger.debug("Episode check for %s did not finish: %s", show_id, error)

    _episode_pool(host).submit("podcast-episode-check", work, on_success=done, on_failure=failed)
    return True


def find_new_address(host: Any, show: Any) -> bool:
    """**Find New Address**: Feed Repair's search for this one show, now.

    The one command behind every place it is offered -- the show's menu in the
    tree and in Favorites, and Feed Check -- so it has one name and one
    sentence. Said before it starts ("Looking for where ... went...") and once
    when it ends: what it found and that the show is in Needs Review, or that
    nothing was found. Found or not, the listener asked, so a show they once
    told Cast to keep is listed again when something turns up.
    """
    if getattr(host, "_safe_mode", False):
        host._announce("Finding podcasts is disabled in Safe Mode.")
        return False
    if getattr(show, "public_collection_only", False):
        host._announce(
            "Find New Address is off for collection podcasts. Follow a replacement instead."
        )
        return False
    if show.is_local or not show.feed_url:
        host._announce(f"{show.title} has no feed address, so there is nothing to look for.")
        return False
    title = str(show.title)

    def done(findings: RepairFindings | None) -> None:
        if findings is None:
            return  # start_search already said it could not finish
        current = host._podcast_library.find_show(str(show.id))
        listed = current is not None and feed_repair_store.in_review(host._podcast_library, current)
        if findings.best is not None and listed:
            host._announce(f"{summary(findings)} In Needs Review.", force=True)
            return
        said = f"No new address was found for {title}. The show may have ended."
        if findings.old.private:
            said += (
                " Its feed is private, so its address was not sent to any podcast "
                "directory; Add Podcast can find the show by name."
            )
        host._announce(said, force=True)

    if str(show.id) in _RUNNING:
        host._announce(f"Cast is already looking for {title}.")
        return False
    # Said before, not after: the search reads several directories and feeds.
    host._announce(f"Looking for where {title} went...")
    return start_search(host, show, list_not_found=False, deliberate=True, on_done=done)


def after_failure(host: Any, show: Any, kind: str, sentence: str = "") -> None:
    """A refresh failed: remember it, and search when the failure is for good."""
    library = host._podcast_library
    feed_repair_store.note_failure(library, show, kind)
    if not search_enabled(host):
        return
    run = check_state.failure_run(library, show)
    if feed_repair_store.needs_search(library, show, kind=kind, failure_run=run):
        start_search(host, show, kind=kind, sentence=sentence, quiet=True)


#: What an OPML import's check can say that means a feed is not coming back at
#: its address: gone (404), removed (410), and an address that answers with no
#: feed or a web page. A host that does not resolve, a timeout or a busy server
#: may be a moment's trouble, and is left to the refreshes (podcastfix.md item 6).
IMPORT_DEAD: frozenset[str] = frozenset({
    feed_problems.GONE,
    feed_problems.REMOVED,
    feed_problems.NOT_A_FEED,
    feed_problems.WEB_PAGE,
})


def queue_dead_imports(host: Any, results: Sequence[Any]) -> int:
    """Send every feed an OPML import found dead for good to Feed Repair now,
    so it waits in Needs Review rather than until three refreshes over a week
    have failed. Returns how many searches started; says nothing itself."""
    if not search_enabled(host):
        return 0
    library = host._podcast_library
    started = 0
    for result in results:
        if result.ok or result.kind not in IMPORT_DEAD:
            continue
        show = library.find_show_by_feed_url(result.feed_url)
        if show is None or show.is_local:
            continue
        feed_repair_store.note_failure(library, show, result.kind)
        if start_search(
            host, show, kind=result.kind, sentence=result.error, quiet=True, silent=True
        ):
            started += 1
    return started


def start_search(
    host: Any,
    show: Any,
    *,
    kind: str = "",
    sentence: str = "",
    quiet: bool = False,
    extra_urls: Sequence[str] = (),
    on_done: Callable[[RepairFindings | None], None] | None = None,
    list_not_found: bool = True,
    deliberate: bool = False,
    silent: bool = False,
) -> bool:
    """Search for *show*'s new address on the task manager. Returns whether a
    search started (one is already running for this show, or Safe Mode).

    *list_not_found* off: a search that finds nothing only records that it
    ran. *deliberate*: the listener asked, so a show they kept is listed again.
    *silent*: say nothing at all, because the caller says one sentence for many.
    """
    if getattr(host, "_safe_mode", False) or getattr(show, "public_collection_only", False):
        return False
    show_id = str(show.id)
    if show_id in _RUNNING:
        return False
    library = host._podcast_library
    old = feed_repair_store.old_show(show)
    run = check_state.failure_run(library, show)
    since = feed_repair_store.failing_since(library, show)
    kind = kind or check_state.failure_kind(library, show)
    sentence = sentence or check_state.failure_reason(library, show)
    _RUNNING.add(show_id)

    def work() -> RepairFindings:
        from quill.core.podcasts.feed_repair_sources import live_sources

        return find_repair(
            old,
            live_sources(),
            failure_kind=kind,
            failure_sentence=sentence,
            failure_run=run,
            failing_since=since,
            extra_urls=extra_urls,
        )

    def done(_op: str, findings: RepairFindings) -> None:
        _RUNNING.discard(show_id)
        current = host._podcast_library.find_show(show_id)
        if current is None:
            return
        listed = False
        if findings.best is not None or list_not_found:
            listed = feed_repair_store.put_in_review(
                host._podcast_library, current, findings, deliberate=deliberate
            )
        else:
            feed_repair_store.note_searched(host._podcast_library, current, findings)
        host._save_podcast_library()
        _changed(host)
        if quiet and listed and not silent:
            # The one sentence a search that ran by itself earns: what it
            # found, and where to act on it. Said once, when it is new.
            host._announce(f"{summary(findings)} In Needs Review.", force=True)
        if on_done is not None:
            on_done(findings)

    def failed(_op: str, error: BaseException) -> None:
        _RUNNING.discard(show_id)
        logger.warning("Feed Repair could not finish looking for %s: %s", show_id, error)
        if not quiet and not silent:
            host._announce("Cast could not finish looking for this show's new address.")
        if on_done is not None:
            on_done(None)

    host._task_manager.submit("podcast-feed-repair", work, on_success=done, on_failure=failed)
    return True


def _changed(host: Any) -> None:
    """Let what shows Needs Review know its contents changed: the tree's Needs
    Review row, the review window and Feed Check."""
    window = host.__dict__.get("_feed_repair_window")
    check = host.__dict__.get("_feed_check_window")
    hooks = [
        getattr(host, "_reload_library_tree", None),
        getattr(window, "refresh", None),
        getattr(check, "refresh", None),
    ]
    for hook in hooks:
        if callable(hook):
            try:
                hook()
            except Exception:  # noqa: BLE001 - a view refresh never breaks a search
                logger.debug("Needs Review refresh failed", exc_info=True)
