"""Mark requested back-catalogue episodes for download when following a show."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


def _apply_backfill(
    library: Any, show: Any, on_failure: Callable[[str], None] | None = None
) -> int:
    """Collect this podcast's back catalogue once, if it was asked for (7.2).

    Separate from the automatic download count, which only ever looks forward:
    "fetch the newest 3 from now on" and "when I subscribe, also get the last
    ten" are different questions, and until now only Always Sync -- meaning
    *everything* -- answered the second.

    A one-off, at the one moment it can be: subscribing. It marks episodes for
    download and never plays, queues or deletes anything, and a podcast whose
    setting says "nothing" (the default, and every existing subscription) does
    exactly what it did before.
    """
    try:
        from quill.core.podcasts.show_policy import backfill_episodes

        wanted = backfill_episodes(library, show, show.episodes)
        for episode in wanted:
            if not episode.downloaded_path and episode.mode_override != "stream":
                episode.mode_override = "download"
        return len(wanted)
    except Exception as error:  # noqa: BLE001 - a backfill must never break following
        logger.warning("Cast episode backfill failed (%s)", type(error).__name__)
        if on_failure is not None:
            on_failure(
                "Cast could not finish queuing older episodes. "
                "Select an episode and choose Download Episode to get it."
            )
        return 0
