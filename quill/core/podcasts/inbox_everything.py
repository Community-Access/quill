"""Sending every podcast to the Inbox, without flooding it.

The Inbox setting "Every podcast except the ones I leave out" (``inbox_mode``
``"exclude"``) is what the Simple profile starts with. Two rules keep that kind
to the person it happens to:

* **It never overrules a choice.** Simple turns it on only when the listener has
  never set it themselves and no podcast is marked. A mark means "send here" in
  one mode and "leave out" in the other, so turning the mode over underneath
  existing marks would reverse every one of them.
* **An old catalogue is not news.** The Inbox lists every unplayed episode, so a
  podcast with four hundred of them would bury everything else. Only its newest
  episode goes in; the rest carry the marker an Inbox limit uses, which neither
  deletes anything nor marks it played.

wx-free, strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable

from quill.core.podcasts.inbox import TRIMMED_MARKER, inbox_key
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.published_date import published_key
from quill.core.podcasts.subscriptions import PodcastLibrary

EXCLUDE = "exclude"

#: Set once the listener has changed the Inbox setting themselves.
CHOSEN_KEY = "inbox_mode_chosen"

#: Said after the profile message when choosing Simple turned this on.
SWITCHED_ON = (
    "New episodes from every podcast now go to the Inbox. "
    "To change this, open Preferences, The Inbox."
)


def everything_goes_in(library: PodcastLibrary) -> bool:
    """Whether every podcast goes to the Inbox unless it is left out."""
    return str(getattr(library.settings, "inbox_mode", "") or "").lower() == EXCLUDE


def remember_choice(library: PodcastLibrary) -> None:
    """Record that the listener set the Inbox setting themselves."""
    library.extra_settings[CHOSEN_KEY] = True


def start_at_newest(
    library: PodcastLibrary, show: PodcastShow, episodes: Iterable[PodcastEpisode] | None = None
) -> int:
    """Keep *show*'s back catalogue out of the Inbox, except its newest episode.

    *episodes* limits what may be kept out, for a feed that moved: only what
    just arrived is old news. Does nothing when podcasts go in by being marked.
    Anything the listener filed or removed by hand is left alone. Returns how
    many were kept out.
    """
    if not everything_goes_in(library) or not show.episodes:
        return 0
    # max() keeps the first of equals, and feeds list their newest first.
    newest = max(show.episodes, key=lambda episode: published_key(episode.published))
    kept_out = 0
    for episode in show.episodes if episodes is None else episodes:
        key = inbox_key(show.id, episode.guid)
        if episode is newest or key in library.inbox_assignments:
            continue
        library.inbox_assignments[key] = TRIMMED_MARKER
        kept_out += 1
    return kept_out


def turn_on_for_simple(library: PodcastLibrary) -> bool:
    """Send every podcast to the Inbox for Simple; False when it was left alone."""
    if (
        everything_goes_in(library)
        or library.extra_settings.get(CHOSEN_KEY)
        or any(show.route_to_inbox for show in library.shows)
    ):
        return False
    library.settings.inbox_mode = EXCLUDE
    for show in library.shows:
        start_at_newest(library, show)
    return True
