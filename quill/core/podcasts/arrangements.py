"""Cast's adapters for ordered, pinned rows stored with a podcast library."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

from quill.core.arrange import ListState
from quill.core.podcasts.sorting import listed_episodes, sort_episodes, sort_pairs

if TYPE_CHECKING:
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary

LISTS = "cast_arrange_lists"
PAIRS = ("personal_audio", "continue_listening")


def values(library: PodcastLibrary) -> dict[str, Any]:
    raw = getattr(library, "extra_settings", {}).get(LISTS)
    return raw if isinstance(raw, dict) else {}


def state(library: PodcastLibrary, scope: str) -> ListState:
    return ListState.read(values(library).get(scope)) if scope else ListState()


def save(library: PodcastLibrary, scope: str, current: ListState) -> None:
    lists = dict(values(library))
    entry = current.write(lists.get(scope))
    if entry:
        lists[scope] = entry
    else:
        lists.pop(scope, None)
    if lists:
        library.extra_settings[LISTS] = lists
    else:
        library.extra_settings.pop(LISTS, None)


def show_scope(show_id: str) -> str:
    return f"episodes:{show_id}"


def episode_key(show_id: str, guid: str) -> str:
    return f"episode:{show_id}\x00{guid}"


def project[T](
    library: PodcastLibrary, scope: str, rows: list[T], key: Callable[[T], str]
) -> list[T]:
    plan = state(library, scope)
    if not (plan.pinned or plan.order):
        return rows
    by_key = {key(row): row for row in rows}
    if len(by_key) != len(rows):
        return rows  # Never lose a row on a malformed or legacy duplicate id.
    return [by_key[k] for k in plan.project(by_key)]


def _limited[T](
    plan: ListState,
    rows: Iterable[T],
    key: Callable[[T], str],
    sort: Callable[[Iterable[T], int | None], list[T]],
    limit: int | None,
) -> list[T]:
    """Find saved rows before truncating; keep the ordinary top-N sort bounded."""
    if not (plan.pinned or plan.order):
        return sort(rows, limit)
    keys = set(plan.pinned) | set(plan.order)
    found: dict[str, T] = {}

    def other() -> Iterable[T]:
        for item in rows:
            ident = key(item)
            if ident in keys and ident not in found:
                found[ident] = item
            else:
                yield item

    rest = sort(other(), limit)
    first = [found[k] for k in plan.project(found)]
    return (first + rest)[:limit]


def tree_episodes(
    library: PodcastLibrary, show: PodcastShow, limit: int
) -> tuple[list[tuple[str, str]], int]:
    listed = listed_episodes(show)
    plan = state(library, show_scope(show.id))
    rows = _limited(
        plan,
        listed,
        lambda ep: episode_key(show.id, ep.guid),
        lambda items, n: sort_episodes(list(items), "newest_first", limit=n),
        limit,
    )
    pins = set(plan.pinned)
    return [
        (
            f"{show.id}\x00{ep.guid}",
            f"{ep.title}, pinned" if episode_key(show.id, ep.guid) in pins else ep.title,
        )
        for ep in rows
    ], len(listed) - len(rows)


def pairs_for_place(
    library: PodcastLibrary,
    scope: str,
    pairs: Iterable[tuple[PodcastShow, PodcastEpisode]],
    *,
    limit: int | None,
    view_scope: str | None = None,
) -> list[tuple[PodcastShow, PodcastEpisode]]:
    from quill.core.podcasts.archive_arrange import pairs as visible_pairs
    from quill.core.podcasts.place_views import state as view_state

    effective_scope = scope if view_scope is None else view_scope
    view = view_state(library, effective_scope)
    pairs = visible_pairs(library, effective_scope, pairs)
    if not view.finished:
        pairs = (pair for pair in pairs if not pair[1].played)
    return _limited(
        state(library, scope if scope in PAIRS else ""),
        pairs,
        lambda pair: episode_key(pair[0].id, pair[1].guid),
        lambda items, n: sort_pairs(
            library,
            items,
            view_mode=view.grouping or library.settings.episode_list_view_mode,
            limit=n,
            sort_override=view.sort,
        ),
        limit,
    )
