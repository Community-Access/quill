"""Preferences > Fetching: Refresh all podcasts automatically, and after an import.

Split from ``apps/podcasts_preferences.py`` (GATE-11's 600-line cap). The
first row is a view over the schedule settings (:mod:`quill.core.podcasts.auto_refresh`);
the second is ``PodcastHistory.refresh_after_import``, which
``new_feed_check.start_new_feed_check(after_import=True)`` reads.
"""

from __future__ import annotations

from typing import Any

from quill.ui.podcasts.preferences_window import AppRow

__all__ = ["AUTO_REFRESH_ROW", "apply_auto_refresh", "refresh_rows"]

#: The derived row's key: popped from the changes, never stored on the history.
AUTO_REFRESH_ROW = "auto_refresh"


def refresh_rows(host: Any) -> list[AppRow]:
    """Refresh all podcasts automatically, and after an import (Fetching, first).

    The first row is a view over the schedule settings below it
    (:mod:`quill.core.podcasts.auto_refresh`), not a setting of its own; its
    value is read now and written by :func:`apply_auto_refresh`.
    """
    from quill.core.podcasts import auto_refresh

    library = getattr(host, "_podcast_library", None)
    history = getattr(host, "_podcast_history", None)
    try:
        now = auto_refresh.current(
            library, checks_enabled=bool(getattr(history, "podcast_check_enabled", False))
        )
    except Exception:  # noqa: BLE001 - a row that cannot read the schedule offers Off
        now = auto_refresh.OFF
    return [
        AppRow(
            AUTO_REFRESH_ROW,
            "Refresh all podcasts &automatically:",
            "Keeps every podcast you follow up to date without pressing Refresh All: "
            "when Cast opens, or every 1, 2, 4, 6, 12 or 24 hours while it runs, two "
            "feeds at a time in the background. Checking reads episode lists; it never "
            "downloads audio on its own. A podcast or folder with its own schedule "
            "keeps it. This sets the rows below, which shape the schedule further.",
            "fetching",
            kind="choice",
            options=auto_refresh.options(now),
            value=now,
        ),
        AppRow(
            "refresh_after_import",
            "Refresh new podcasts right after an &import",
            "After an OPML import, or Add Podcast's import, refresh every podcast it "
            "followed in the background, two at a time, and say once when all of them "
            "are done -- how many have new episodes and how many could not be reached. "
            "Off, their episodes arrive at the next refresh.",
            "fetching",
        ),
    ]


def apply_auto_refresh(host: Any, app_changes: dict[str, object]) -> str:
    """Write the Refresh all podcasts automatically choice, if it changed.

    Its library half (the shared schedule, Check when Cast opens) is written
    here; its app half (the switch and the heartbeat) joins *app_changes*,
    so it is saved and the monitor retuned with the rest. Returns the
    sentence that says what it now does, or "".
    """
    if AUTO_REFRESH_ROW not in app_changes:
        return ""
    from quill.core.podcasts import auto_refresh

    choice = str(app_changes.pop(AUTO_REFRESH_ROW))
    history = host._podcast_history
    heartbeat = app_changes.get(
        "podcast_check_interval_minutes", history.podcast_check_interval_minutes
    )
    applied = auto_refresh.apply(
        host._podcast_library,
        choice,
        heartbeat_minutes=int(str(heartbeat or 0)),
    )
    if applied is None:
        return ""
    app_changes["podcast_check_enabled"] = applied.checks_enabled
    app_changes["podcast_check_interval_minutes"] = applied.heartbeat_minutes
    return applied.sentence
