"""Check only the feeds an import has just subscribed.

Split from main_frame_podcasts under GATE-11. ``PodcastsMixin`` keeps
``_start_new_podcast_feed_check`` as a one-line method because the OPML import
window and the Feed Check monitor reach it by name on whatever host they were
handed, and tests replace it there; the work itself lives here.
"""

from __future__ import annotations

from typing import Any


def check_settings(host: Any) -> Any:
    """The store the automatic new-episode check reads its switch and cadence from.

    QUILL's own Preferences write ``Settings.podcast_check_*``; QUILL Cast's
    write the same field names on ``PodcastHistory``. Cast's frame has a
    ``settings`` too (``AppShellFrame`` loads one), so "settings, else
    history" read the editor's default -- off -- in Cast forever, and choosing
    every 15 minutes there was answered with "only checked when you ask". A
    host whose Preferences write the history says so with
    ``_podcast_check_reads_history``.
    """
    if getattr(host, "_podcast_check_reads_history", False):
        return getattr(host, "_podcast_history", None)
    return getattr(host, "settings", None) or getattr(host, "_podcast_history", None)


def refreshes_after_import(host: Any) -> bool:
    """Preferences > Fetching > Refresh new podcasts right after an import (on)."""
    history = getattr(host, "_podcast_history", None)
    return bool(getattr(history, "refresh_after_import", True))


def start_new_feed_check(
    host: Any,
    show_ids: list[str],
    *,
    action: str,
    after_import: bool = False,
    quiet: bool = False,
) -> int:
    """Refresh just *show_ids* as one run: paced, then one sentence at the end.

    *after_import* is an OPML import (or Add Podcast's) finishing: it runs
    unless the listener turned "Refresh new podcasts right after an import"
    off -- whether or not the automatic schedule is on, which is a different
    question. The feeds go through the check monitor, so two are read at a
    time (``check_monitor.MAX_REFRESHES_IN_FLIGHT``), and through
    ``check_run``, so nothing is said per feed: one sentence when the last
    one answers, such as "Checked 125 feeds: 40 new episodes from 12
    podcasts. 3 could not be read; Recent Problems has them."

    *quiet* (the check when Cast opens) leaves out the progress window and
    the "25 percent" milestones; the closing sentence is still said.

    A check already running does not lose these feeds: they wait, and start
    as one run of their own when it finishes (:func:`start_waiting`).
    Returns how many feeds this started (0 when they wait or none can).
    """
    if after_import and not refreshes_after_import(host):
        return 0
    monitor = getattr(host, "_podcast_check_monitor", None)
    if monitor is None or not show_ids:
        return 0
    if monitor.is_checking:
        waiting = host.__dict__.setdefault("_cast_waiting_feed_runs", [])
        waiting.append((list(show_ids), action, quiet))
        if not quiet:
            host._announce(
                f"{action}: another feed check is running; these feeds are checked when it ends."
            )
        return 0
    started = monitor.check_now(
        force=True,
        defer_start=True,
        show_ids={str(show_id) for show_id in show_ids},
    )
    if not started:
        return 0
    from quill.ui.podcasts import check_run

    ids = list(getattr(monitor, "last_started_ids", []))
    if not quiet:
        host._announce(f"{action}: checking {started:,} feed{'' if started == 1 else 's'}...")
    check_run.start(host, ids, action=action, quiet=quiet)
    monitor.start_queued()
    return int(started)


def start_waiting(host: Any) -> None:
    """Start the next run that waited for a check to end (check_run calls this)."""
    waiting = host.__dict__.get("_cast_waiting_feed_runs") or []
    if not waiting:
        return
    show_ids, action, quiet = waiting.pop(0)
    start_new_feed_check(host, show_ids, action=action, quiet=quiet)


def check_start_failed(host: Any, show_id: str) -> None:
    """Count a feed whose worker could not be submitted as a failed check."""
    from quill.ui.podcasts import check_run

    show = host._podcast_library.find_show(show_id)
    check_run.step(
        host,
        show_id,
        failed_title=str(getattr(show, "title", "") or show_id),
    )
