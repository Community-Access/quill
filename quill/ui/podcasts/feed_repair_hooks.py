"""Feed Repair, wired into Cast: when to search, and what is said about it.

The engine (:mod:`quill.core.podcasts.feed_repair`) and its bookkeeping
(:mod:`quill.core.podcasts.feed_repair_store`) are wx-free; this is the thin
part that knows about the window: a refresh reports each failure and success
here, a search runs on the task manager, and a find is said once.

Three ways a search starts:

* **By itself**, after a feed has failed a permanent way three checks in a row
  over a week (``feed_repair_store.needs_search``), when "Look for a new
  address when a feed stops working" is on (it is, unless turned off) and
  Cast is not in Safe Mode.
* **Find New Address** on one show (Feed Check, the show's menu).
* **Look Again** in Review Feed Repairs.

A search that finds nothing still puts the show in Needs Review: knowing that
a show has probably ended is worth a line too.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from typing import Any

from quill.core.podcasts import check_state, feed_repair_store
from quill.core.podcasts.feed_repair import RepairFindings, find_repair
from quill.core.podcasts.feed_repair_report import summary

logger = logging.getLogger(__name__)

__all__ = [
    "SETTING",
    "after_failure",
    "after_success",
    "search_enabled",
    "start_search",
]

#: The library setting that lets a refresh start a search by itself.
SETTING = "feed_repair_search"

#: Show ids with a search in flight, so a second trigger never doubles one.
_RUNNING: set[str] = set()


def search_enabled(host: Any) -> bool:
    """Whether a search may start by itself (never in Safe Mode)."""
    if getattr(host, "_safe_mode", False):
        return False
    from quill.core.podcasts.show_policy import setting

    return bool(setting(host._podcast_library, None, SETTING))


def after_success(host: Any, show: Any) -> None:
    """A refresh read *show*: any failure run is over."""
    feed_repair_store.note_success(host._podcast_library, show)


def after_failure(host: Any, show: Any, kind: str, sentence: str = "") -> None:
    """A refresh failed: remember it, and search when the failure is for good."""
    library = host._podcast_library
    feed_repair_store.note_failure(library, show, kind)
    if not search_enabled(host):
        return
    run = check_state.failure_run(library, show)
    if feed_repair_store.needs_search(library, show, kind=kind, failure_run=run):
        start_search(host, show, kind=kind, sentence=sentence, quiet=True)


def start_search(
    host: Any,
    show: Any,
    *,
    kind: str = "",
    sentence: str = "",
    quiet: bool = False,
    extra_urls: Sequence[str] = (),
    on_done: Callable[[RepairFindings | None], None] | None = None,
) -> bool:
    """Search for *show*'s new address on the task manager. Returns whether a
    search started (one is already running for this show, or Safe Mode)."""
    if getattr(host, "_safe_mode", False):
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
        listed = feed_repair_store.put_in_review(host._podcast_library, current, findings)
        host._save_podcast_library()
        _changed(host)
        if quiet and listed:
            # The one sentence a search that ran by itself earns: what it
            # found, and where to act on it. Said once, when it is new.
            host._announce(f"{summary(findings)} In Needs Review.", force=True)
        if on_done is not None:
            on_done(findings)

    def failed(_op: str, error: BaseException) -> None:
        _RUNNING.discard(show_id)
        logger.warning("Feed Repair could not finish looking for %s: %s", show_id, error)
        if not quiet:
            host._announce("Cast could not finish looking for this show's new address.")
        if on_done is not None:
            on_done(None)

    host._task_manager.submit("podcast-feed-repair", work, on_success=done, on_failure=failed)
    return True


def _changed(host: Any) -> None:
    """Let what shows Needs Review know its contents changed."""
    window = host.__dict__.get("_feed_repair_window")
    hooks = [getattr(host, "_refresh_needs_review", None), getattr(window, "refresh", None)]
    for hook in hooks:
        if callable(hook):
            try:
                hook()
            except Exception:  # noqa: BLE001 - a view refresh never breaks a search
                logger.debug("Needs Review refresh failed", exc_info=True)
