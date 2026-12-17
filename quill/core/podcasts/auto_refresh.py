"""Refresh all podcasts automatically: one choice over the Fetching settings.

Cast can already check on a schedule of almost any shape (``refresh_schedule``,
per podcast and per folder), check when it opens (``check_on_launch``) and
wake to look on a heartbeat (``podcast_check_enabled`` and
``podcast_check_interval_minutes``). What it could not do was answer the
question most listeners actually have -- "keep my podcasts up to date, about
this often" -- in one place: turning hourly checking on took a checkbox, a
heartbeat and a schedule editor, in two sections.

So this is **not a new setting**. It is one choice that *reads* those settings
and *writes* them -- Off, When Cast opens, or every 1, 2, 4, 6, 12 or 24 hours
-- so there is still one schedule underneath, and the Fetching section still
shows and edits it in full. A combination the choice cannot name (set times,
around when it publishes) reads as "Your own schedule", and leaving the choice
alone leaves it alone. A podcast or folder with a schedule of its own keeps it.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass

from quill.core.podcasts import refresh_schedule
from quill.core.podcasts.subscriptions import PodcastLibrary

__all__ = [
    "CUSTOM",
    "LAUNCH",
    "OFF",
    "Applied",
    "apply",
    "current",
    "options",
]

OFF = "off"
LAUNCH = "launch"
CUSTOM = "custom"

#: Every so many hours: the minutes each choice stands for.
_HOURS: tuple[int, ...] = (1, 2, 4, 6, 12, 24)

_LABELS: dict[str, str] = {
    OFF: "Off: only when I press Refresh",
    LAUNCH: "When Cast opens",
    **{
        str(hours * 60): ("Every hour" if hours == 1 else f"Every {hours} hours")
        for hours in _HOURS
    },
    CUSTOM: "Your own schedule (see Check for new episodes, under Fetching)",
}


def options(current_value: str) -> tuple[tuple[str, str], ...]:
    """The rows of the choice; "Your own schedule" only when that is the state."""
    keys = [OFF, LAUNCH, *(str(hours * 60) for hours in _HOURS)]
    if current_value == CUSTOM:
        keys.append(CUSTOM)
    return tuple((key, _LABELS[key]) for key in keys)


def _on_launch(library: PodcastLibrary) -> bool:
    from quill.core.podcasts import settings_catalog
    from quill.core.podcasts.settings_resolver import value_of

    definition = settings_catalog.definition("check_on_launch")
    return bool(value_of(library, definition)) if definition is not None else False


def current(library: PodcastLibrary, *, checks_enabled: bool) -> str:
    """Which choice the settings amount to now."""
    from quill.core.podcasts.schedule_policy import schedule_for

    schedule = schedule_for(library, None)
    scheduled = checks_enabled and schedule.kind != refresh_schedule.MANUAL
    if not scheduled:
        return LAUNCH if _on_launch(library) else OFF
    if schedule.kind == refresh_schedule.INTERVAL and schedule.minutes in {
        hours * 60 for hours in _HOURS
    }:
        return str(schedule.minutes)
    return CUSTOM


@dataclass(frozen=True, slots=True)
class Applied:
    """What a choice wrote: the app's own switch and heartbeat, and a sentence."""

    checks_enabled: bool
    heartbeat_minutes: int
    sentence: str


def apply(library: PodcastLibrary, choice: str, *, heartbeat_minutes: int) -> Applied | None:
    """Write *choice* into the shared defaults; the caller saves the app's two.

    Returns None for a choice that changes nothing (``CUSTOM``, or unknown).
    The heartbeat -- how often Cast wakes to see what is due -- is kept when it
    is already often enough, and made 15 minutes for checks every hour or two,
    so "every hour" is not an hour and a heartbeat late.
    """
    from quill.core.podcasts import settings_catalog
    from quill.core.podcasts.schedule_policy import set_schedule
    from quill.core.podcasts.settings_resolver import set_value
    from quill.core.podcasts.settings_types import LEVEL_GLOBAL

    launch = settings_catalog.definition("check_on_launch")
    if choice == OFF:
        set_schedule(library, None, refresh_schedule.Schedule(kind=refresh_schedule.MANUAL))
        if launch is not None:
            set_value(library, launch, False, level=LEVEL_GLOBAL)
        return Applied(False, heartbeat_minutes, "Podcasts are refreshed only when you ask.")
    if choice == LAUNCH:
        set_schedule(library, None, refresh_schedule.Schedule(kind=refresh_schedule.MANUAL))
        if launch is not None:
            set_value(library, launch, True, level=LEVEL_GLOBAL)
        return Applied(False, heartbeat_minutes, "Every podcast is refreshed each time Cast opens.")
    try:
        minutes = int(choice)
    except ValueError:
        return None
    if minutes not in {hours * 60 for hours in _HOURS}:
        return None
    set_schedule(
        library, None, refresh_schedule.Schedule(kind=refresh_schedule.INTERVAL, minutes=minutes)
    )
    if launch is not None:
        # A check missed while Cast was closed is caught up at the next launch
        # (check_burst_after_miss, on by default), so this needs no launch check.
        set_value(library, launch, False, level=LEVEL_GLOBAL)
    wanted = 15 if minutes <= 120 else 60
    heartbeat = heartbeat_minutes if 0 < heartbeat_minutes <= wanted else wanted
    words = _LABELS[str(minutes)].lower()
    return Applied(True, heartbeat, f"Every podcast is refreshed {words}, in the background.")
