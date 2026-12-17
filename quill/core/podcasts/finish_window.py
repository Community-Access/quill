"""How close to the end counts as finishing an episode.

An episode only became *played* when the player reached its true last
millisecond. Stop during the closing credits, move on to the next one, or
close Cast with half a minute left, and it kept a place at 99 percent -- so it
sat in Continue Listening as something "half-heard" that was, to the person
who heard it, finished. A listener asked for exactly this (2026-11): a finished
episode should leave Continue Listening.

``PodcastSettings.finished_within_seconds`` is the window, set globally and
per podcast. Two places read it, through this one function so they cannot
disagree:

* **leaving an episode** (stop, switch, shutdown) inside the window marks it
  played instead of saving a place; pausing never does, because a pause is a
  promise to come back;
* **Continue Listening** hides an episode whose saved place is already inside
  it, which is what clears the ones saved before the setting existed.

**In progress** is defined here too, once (:func:`is_in_progress`): a saved
place, not played, not hidden, and not inside the window. The In progress
filter, Continue Listening, the Status cell ("Downloaded, in progress, 23 min
left"), a podcast's "1 in progress" count and a smart playlist's "in progress"
rule all ask it, so none of them can call an episode half-heard that another
calls finished.

**Never for a short clip.** The window is only honoured past the halfway
point, so a 90-second trailer with a 60-second window is not "finished" the
moment it starts.

wx-free, strict-typed, pure.
"""

from __future__ import annotations

from typing import Any

__all__ = ["in_progress_count", "is_in_progress", "window_for", "within_finish_window"]


def within_finish_window(position_ms: int, length_ms: int, window_seconds: int) -> bool:
    """True when *position_ms* is close enough to the end to count as finished.

    False whenever the answer is not knowable: no length, no window, or a
    position that is not yet past the middle.
    """
    window_ms = max(0, int(window_seconds)) * 1000
    length = int(length_ms)
    position = int(position_ms)
    if window_ms <= 0 or length <= 0 or position <= 0:
        return False
    if position * 2 < length:
        return False
    return position >= length - window_ms


def window_for(library: Any, show: Any) -> int:
    """The finish window, in seconds, for *show* (0 when it cannot be known)."""
    if library is None or show is None:
        return 0
    try:
        return int(library.effective_settings(show).finished_within_seconds or 0)
    except (AttributeError, TypeError, ValueError):
        return 0


def is_in_progress(episode: Any, window_seconds: int = 0) -> bool:
    """Started and not finished: the one meaning of "in progress".

    A saved place (``position_ms`` above 0), not marked played, not hidden
    (Hide Episode), and not already inside the finish window -- a place in
    the closing credits is finished in every way that matters.
    """
    position = int(getattr(episode, "position_ms", 0) or 0)
    if position <= 0 or getattr(episode, "played", False) or getattr(episode, "hidden", False):
        return False
    length_ms = int(getattr(episode, "duration_seconds", 0) or 0) * 1000
    return not within_finish_window(position, length_ms, window_seconds)


def in_progress_count(library: Any, show: Any) -> int:
    """How many of *show*'s episodes are in progress."""
    window = window_for(library, show)
    return sum(1 for episode in show.episodes if is_in_progress(episode, window))
