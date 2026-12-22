"""Display live Favorites, collections and folder shortcuts in the Cast report."""

from __future__ import annotations

from typing import Any

from quill.core.podcasts import arrangements, saved_places
from quill.core.podcasts.models import PodcastEpisode


def fill(
    host: Any,
    place_id: str,
    *,
    refs: tuple[str, ...] | None = None,
    pairs: list[tuple[Any, Any]] | None = None,
) -> None:
    """Keep a row slot per item, but expose only real episodes to player commands."""
    from quill.core.podcasts.archive_arrange import pairs as visible_pairs
    from quill.core.podcasts.archive_arrange import projection

    original = host._podcast_library
    library = projection(original, place_id)
    if refs is None:
        refs = saved_places.references(library, place_id)
    if pairs is None:
        pairs = saved_places.referenced_episodes(library, refs)
    shows = {s.id: s for s in library.shows}
    episodes = {
        arrangements.episode_key(s.id, e.guid): (s, e)
        for s, e in visible_pairs(original, place_id, pairs)
        if not e.hidden
    }
    if not episodes and not any(key.startswith("collection:") for key in refs):
        host._fill_podcast_rows([
            shows[k[5:]] for k in refs if k.startswith("show:") and k[5:] in shows
        ])
        return
    host._apply_list_columns("podcasts")
    rows = []
    items = []
    owners = []
    playable = []
    for key in refs:
        kind, _, ident = key.partition(":")
        owner = None
        if kind == "episode":
            pair = episodes.get(key)
            if pair is None:
                continue
            owner, item = pair
        elif kind == "show":
            item = shows.get(ident)
        elif kind == "collection" and place_id == "favorites":
            item = saved_places.get(library, ident)
            if not item or item.kind != "collection":
                continue
        else:
            continue
        if item is None:
            continue
        rows.append((kind, ident))
        items.append(item)
        owners.append(owner)
        playable.append(
            item if owner is not None else PodcastEpisode(guid="", title="", audio_url="")
        )
    host._current_show = None
    host._list_items = items
    host._list_rows = rows
    host._pair_shows = owners
    host._current_episodes = playable
    host._show_list_rows(place_id)


def cells(host: Any, row: int) -> dict[str, str]:
    from quill.core.podcasts.sorting import unheard_count

    kind = host._list_rows[row][0]
    item = host._list_items[row]
    if kind == "collection":
        return {"title": f"{item.label}, collection"}
    if kind == "episode":
        return {
            "title": f"{item.title}, episode, {host._pair_shows[row].title}",
            "last_new": item.published[:16],
        }
    folder = host._library.find_folder(item.folder_id) if item.folder_id else None
    return {
        "title": item.title,
        "unheard": str(unheard_count(item)),
        "last_new": max((ep.published for ep in item.episodes), default="")[:16],
        "folder": folder.name if folder else "",
    }


def leaving_search(host: Any, destination: str) -> bool:
    """Supersede a query without drawing or announcing the old place in between."""
    if not getattr(host, "_library_find_active", lambda: False)():
        return False
    target = saved_places.get(host._podcast_library, destination)
    if (
        target
        and target.kind == "search"
        and destination == host._current_place
        and target.ref == host._library_find_query()
    ):
        return False
    timer = getattr(host, "_find_timer", None)
    if timer is not None:
        timer.Stop()
    host._cancel_library_find()
    host._find_box.ChangeValue("")
    host._find_return_place = ""
    host._find_return_key = None
    status = getattr(host, "_find_status", None)
    if status is not None:
        from quill.ui.podcasts.say_status import say_status

        say_status(status, "", speak=False)
    return True


def go_back(host: Any) -> bool:
    target = saved_places.get(host._podcast_library, host._current_place)
    if not target:
        return False
    if target.kind == "show":
        return host.show_place("podcasts", keep=("show", target.ref))
    if target.kind == "playlist":
        return host.show_place("playlists", keep=("playlist", target.ref))
    if target.kind == "collection" and not host._place_opened_show_id:
        return host.show_place("favorites", keep=("collection", target.key))
    return False


def open_saved(host: Any, target: saved_places.Target, *, focus: bool) -> bool:
    """Set the same opened identity as Enter, before preparing a large view."""
    if target.kind == "show":
        host._place_opened_show_id = target.ref
    elif target.kind == "playlist":
        host._place_opened_playlist_id = target.ref
    elif target.kind == "search":
        host._find_box.ChangeValue(target.ref)
        host._find_return_key = ("", "")
        host._find_return_place = "podcasts"
        host._run_library_find()
        if focus:
            host._shows_tree.SetFocus()
        return True
    return False


def fill_episodes(host: Any, target: saved_places.Target) -> None:
    library = host._podcast_library
    if target.kind == "show":
        host._fill_episodes(library.find_show(target.ref))
    elif target.kind == "playlist":
        from quill.core.podcasts.playlists import resolve_playlist

        playlist = library.find_playlist(target.ref)
        host._fill_episodes_from_pairs(
            list(resolve_playlist(library, playlist)) if playlist else []
        )
    elif target.kind == "filter":
        rows = arrangements.pairs_for_place(
            library, "", saved_places.filtered_pairs(library, target), limit=None
        )
        host._fill_episodes_from_pairs(rows, prepared=True)


def remove_member(host: Any, selected: tuple[str, str]) -> bool:
    """Delete removes the reference. A stale row must never toggle a favorite back on."""
    library = host._podcast_library
    place_id = host._current_place
    target = saved_places.get(library, place_id)
    member = ":".join(selected)
    try:
        if target and target.kind == "collection":
            saved_places.update_collection(library, place_id, member, add=False)
            spoken = f"Removed from {target.label}. Still in the library."
        elif place_id == "favorites" and selected[0] == "episode":
            if member not in saved_places.favorite_episodes(library):
                raise ValueError("That episode is no longer a favorite.")
            saved_places.toggle_favorite(library, member)
            spoken = "Removed from Favorites. Still in the library."
        elif place_id == "favorites" and selected[0] == "collection":
            raise ValueError("Open the collection to remove individual items.")
        else:
            return False
        host._save_podcast_library(refresh_now=True)
        host._announce(spoken)
    except ValueError as error:
        host._announce(str(error))
    return True
