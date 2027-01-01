"""The Places list: what it holds, in what order, and what each row says (qc.md 4.3).

Pure. The list in the main window is built from :func:`visible`, the counts
from :func:`count`, the names from :func:`label`, and the sentence an empty
place says on arrival from :func:`empty_state` -- so every one of those is
testable without a window, and the window cannot answer any of them
differently from Go To, the View menu or the status bar.

**The list is fully the listener's** (Jeff, 2026-09-30). Order and the hidden
set are one string setting, ``PodcastSettings.places_layout``, stored with the
library so it travels with a synced data folder; names reuse ``view_names``,
the same store the renamed pinned views already used, so a name given to the
Inbox before this list existed is still its name. A place whose *feature* is
off in Customize Features (section 17) is not in the list at all, which is the
difference between hiding a place and not having one.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from quill.core.podcasts import saved_places
from quill.core.podcasts.subscriptions import PodcastLibrary

__all__ = [
    "KIND_EPISODES",
    "KIND_NOTICES",
    "KIND_PLAYLISTS",
    "KIND_PODCASTS",
    "KIND_TREE",
    "PLACES",
    "Place",
    "PlacesLayout",
    "count",
    "decode",
    "empty_state",
    "encode",
    "hide",
    "label",
    "layout_for",
    "move",
    "move_sentence",
    "place",
    "reset",
    "show",
    "visible",
]

#: What the content pane shows for a place.
KIND_EPISODES = "episodes"
KIND_PODCASTS = "podcasts"
KIND_TREE = "tree"
KIND_NOTICES = "notices"
KIND_PLAYLISTS = "playlists"


@dataclass(frozen=True, slots=True)
class Place:
    """One row of the Places list, as shipped."""

    id: str
    label: str
    kind: str
    #: The Customize Features area that owns it ("" means always present).
    area: str
    #: The sentence said once on arriving at it empty (qc.md 4.9).
    empty: str


PLACES: tuple[Place, ...] = (
    Place(
        "inbox",
        "Inbox",
        KIND_EPISODES,
        "inbox",
        "The Inbox is empty. Episodes arrive here from podcasts set to send new "
        "episodes to the Inbox, in Settings for This Podcast.",
    ),
    Place(
        "new_episodes",
        "New Episodes",
        KIND_EPISODES,
        "",
        "No unplayed episodes. Refresh All Now in the Podcasts menu looks for new ones.",
    ),
    Place(
        "continue_listening",
        "Continue Listening",
        KIND_EPISODES,
        "recently_played",
        "Nothing half-heard. Start any episode and stop part way, and it will be here.",
    ),
    Place(
        "favorites",
        "Favorites",
        KIND_PODCASTS,
        "",
        "No favorites yet. Use Add to Favorites or press Alt+Shift+G on a podcast or episode.",
    ),
    Place(
        "playlists",
        "Playlists",
        KIND_PLAYLISTS,
        "playlists",
        "No playlists yet. The Applications key here makes one, smart or by hand, "
        "or adds five worth having.",
    ),
    Place(
        "personal_audio",
        "Personal Audio",
        KIND_EPISODES,
        "personal_audio",
        "Add Personal Audio, under Add From in the Podcasts menu, imports your own "
        "recordings and audiobooks. The original file stays where it is.",
    ),
    Place(
        "queue",
        "Play Queue",
        KIND_EPISODES,
        "queue",
        "The queue is empty. Space on an episode adds it. In the Inbox, check episodes with "
        "Space, then choose Add Checked to Play Queue.",
    ),
    Place(
        "recently_expired",
        "Recently Expired",
        KIND_EPISODES,
        "queue",
        "Nothing has expired from the queue. A podcast with Expire from the queue "
        "set moves what waited too long here, and Restore puts it back.",
    ),
    Place(
        "downloads",
        "Downloads",
        KIND_EPISODES,
        "downloads",
        "Nothing downloaded. Download on any episode keeps it here.",
    ),
    Place(
        "notifications",
        "Notifications",
        KIND_NOTICES,
        "notifications",
        "Nothing to tell you yet. New episodes, finished downloads and feeds that "
        "need attention are listed here as they happen.",
    ),
    Place(
        "podcasts",
        "Podcasts",
        KIND_TREE,
        "",
        # FUX-09: the action by its menu label and key, and what it needs.
        "No podcasts yet. Add Podcast (Ctrl+N), in the Podcasts menu, finds one by "
        "name or by its address, over the internet.",
    ),
)

_BY_ID: dict[str, Place] = {entry.id: entry for entry in PLACES}
DEFAULT_ORDER: tuple[str, ...] = tuple(entry.id for entry in PLACES)
#: Shipped hidden: rarely visited, one key away in View and Go To, and the
#: chooser shows it again (it was a Podcast Manager view until 2026-10-02).
DEFAULT_HIDDEN: frozenset[str] = frozenset({"recently_expired"})


def place(place_id: str, library: PodcastLibrary | None = None) -> Place | None:
    entry = _BY_ID.get(place_id)
    if library is None or entry:
        return entry
    target = saved_places.get(library, place_id)
    if target is None:
        return None
    kind = KIND_PODCASTS if target.kind in ("folder", "collection") else KIND_EPISODES
    return Place(place_id, target.label, kind, target.area, f"{target.label} is empty.")


# -- the layout ---------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class PlacesLayout:
    """The order, and which rows the listener hid."""

    order: tuple[str, ...] = DEFAULT_ORDER
    hidden: frozenset[str] = DEFAULT_HIDDEN

    @property
    def is_default(self) -> bool:
        return self.order == DEFAULT_ORDER and self.hidden == DEFAULT_HIDDEN


def layout_for(library: PodcastLibrary, *, reset_order: bool = False) -> PlacesLayout:
    """Keep shortcuts specific to this library through hide, move and reset."""
    shortcuts = tuple(t.key for t in saved_places.targets(library) if t.visible)
    return decode("" if reset_order else library.settings.places_layout, custom_ids=shortcuts)


def decode(text: str, *, custom_ids: tuple[str, ...] = ()) -> PlacesLayout:
    """The saved string, tolerant: anything unreadable is the shipped layout,
    an unknown id is dropped, and a place missing from a saved order (a build
    newer than the file) is appended where it ships."""
    default = DEFAULT_ORDER + custom_ids
    valid = set(default)
    try:
        raw = json.loads(text or "")
    except (TypeError, ValueError):
        return PlacesLayout(default)
    if not isinstance(raw, dict):
        return PlacesLayout(default)
    order_raw = raw.get("order")
    hidden_raw = raw.get("hidden")
    order: list[str] = []
    if isinstance(order_raw, list):
        order = list(dict.fromkeys(str(item) for item in order_raw if str(item) in valid))
    seen = set(order)
    order.extend(place_id for place_id in default if place_id not in seen)
    hidden = (
        frozenset(str(item) for item in hidden_raw if str(item) in valid)
        if isinstance(hidden_raw, list)
        else DEFAULT_HIDDEN
    )
    return PlacesLayout(tuple(order), hidden)


def encode(layout: PlacesLayout) -> str:
    """The string to save; empty for the shipped layout, so the file only
    ever stores a genuine customization."""
    if layout.is_default:
        return ""
    return json.dumps({"order": list(layout.order), "hidden": sorted(layout.hidden)})


def move(layout: PlacesLayout, place_id: str, delta: int) -> PlacesLayout:
    """*place_id* moved by *delta* rows among the places that are shown.

    Hidden rows are skipped over rather than counted, so Alt+Shift+Down moves
    to the row the listener hears next, not to one they cannot see.
    """
    if place_id not in layout.order or delta == 0:
        return layout
    from quill.core.arrange import arrange, replace_visible

    shown = [item for item in layout.order if item not in layout.hidden]
    if place_id not in shown:
        return layout
    position = max(1, min(len(shown), shown.index(place_id) + 1 + delta))
    result = arrange(shown, place_id, position)
    return PlacesLayout(replace_visible(layout.order, result.order), layout.hidden)


def move_sentence(layout: PlacesLayout, place_id: str, name: str) -> str:
    """ "Continue Listening moved to first." -- what a move says."""
    shown = [item for item in layout.order if item not in layout.hidden]
    if place_id not in shown:
        return f"{name} is hidden."
    position = shown.index(place_id)
    if position == 0:
        where = "first"
    elif position == len(shown) - 1:
        where = "last"
    else:
        where = _ordinal(position + 1)
    return f"{name} moved to {where}."


def _ordinal(number: int) -> str:
    suffix = "th"
    if number % 100 not in (11, 12, 13):
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{suffix}"


def hide(layout: PlacesLayout, place_id: str) -> PlacesLayout:
    if place_id not in layout.order:
        return layout
    return PlacesLayout(layout.order, layout.hidden | {place_id})


def show(layout: PlacesLayout, place_id: str) -> PlacesLayout:
    return PlacesLayout(layout.order, layout.hidden - {place_id})


def reset() -> PlacesLayout:
    return PlacesLayout()


def visible(
    layout: PlacesLayout,
    *,
    enabled: Callable[[str], bool] = lambda _area: True,
    include_hidden: bool = False,
    library: PodcastLibrary | None = None,
) -> list[Place]:
    """The rows the list shows, in order.

    *enabled* answers for a Customize Features area; a place whose area is
    off is absent even from the chooser, because the chooser is for hiding
    what you have, not for discovering what you turned off.
    """
    rows: list[Place] = []
    for place_id in layout.order:
        entry = place(place_id, library)
        if entry is None:
            continue
        if entry.area and not enabled(entry.area):
            continue
        if place_id in layout.hidden and not include_hidden:
            continue
        rows.append(entry)
    return rows


# -- names and counts ----------------------------------------------------------- #


def label(library: PodcastLibrary, place_id: str) -> str:
    """The row's name: the listener's own when they gave one, else as shipped."""
    entry = place(place_id, library)
    if entry is None:
        return place_id
    custom = str(library.settings.view_names.get(place_id, "") or "").strip()
    return custom or entry.label


def count(library: PodcastLibrary, place_id: str, *, unread_notices: int = 0) -> int:
    """The live count the row carries (qc.md 4.3, the Counts column)."""
    if place_id == "notifications":
        return int(unread_notices)
    if place_id == "podcasts":
        return len(library.shows)
    if place_id == "favorites":
        return saved_places.favorite_count(library)
    if place_id.startswith(saved_places.PREFIX):
        return saved_places.count(library, place_id)
    if place_id == "personal_audio":
        return sum(len(show_.episodes) for show_ in library.shows if show_.is_local)
    if place_id == "queue":
        return len(library.queue)
    if place_id == "playlists":
        return len(library.playlists)
    if place_id == "downloads":
        return sum(1 for show_ in library.shows for ep in show_.episodes if ep.downloaded_path)
    from quill.core.podcasts.archive_arrange import pairs as visible_pairs
    from quill.core.podcasts.virtual_views import iter_virtual_view_pairs

    return sum(
        1 for _pair in visible_pairs(library, place_id, iter_virtual_view_pairs(library, place_id))
    )


def empty_state(library: PodcastLibrary, place_id: str) -> str:
    """What an empty place says on arrival, once (qc.md 4.9)."""
    entry = place(place_id, library)
    if entry is None:
        return ""
    if place_id == "inbox":
        from quill.core.podcasts import inbox_scope

        scoped = inbox_scope.empty_state(library, library.settings.inbox_folder_scope)
        if scoped:
            return scoped
    return entry.empty
