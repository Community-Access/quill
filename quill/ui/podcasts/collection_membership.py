"""Cast-only public collection membership, never the shared subscription library.

Keep this independent activation gate off until the sidecar and local player
are integrated and verified. The legacy shared enrollment gate stays false.
"""

from __future__ import annotations

from typing import Any

from quill.core.paths import app_data_dir
from quill.ui import collection_surface as life

SIDECAR_MEMBERSHIP_ENABLED = False


def enabled() -> bool:
    return SIDECAR_MEMBERSHIP_ENABLED


def snapshot(host: Any) -> Any:
    if not enabled() or not life.alive(host):
        return None
    from quill.core.podcasts import public_collection_library as store

    try:
        current = store.load(app_data_dir())
        host._cast_guarded_membership_urls = frozenset(show.feed_url for show in current.shows)
        return current
    except Exception:  # noqa: BLE001 - do not turn unreadable state into empty or mutate
        host._announce("Could not read your collection podcasts. Nothing was changed.")
        return None


def ordinary_urls(host: Any) -> set[str] | None:
    """Skip existing ordinary subscriptions, including a newer disk writer."""
    if getattr(host, "_podcast_library_loading", False):
        return None
    from quill.core.podcasts.subscriptions import load_library

    try:
        disk = load_library(app_data_dir(), strict=True)
    except Exception:  # noqa: BLE001 - cannot safely resolve duplicates
        return None
    current = getattr(getattr(host, "_podcast_library", None), "shows", ())
    return {show.feed_url for show in (*current, *disk.shows) if show.feed_url}


def followed(host: Any, address: str) -> Any:
    current = snapshot(host)
    if current is None:
        return None
    return current.find_show_by_feed_url(address)


def commit_follow(host: Any, expected: Any, prepared: tuple[Any, ...]) -> tuple[int, int] | None:
    """Persist only the exact reviewed CAS generation; never touch shared library."""
    if not enabled() or not life.alive(host) or host._safe_mode:
        return None
    from quill.core.podcasts import public_collection_library as store
    from quill.ui.podcasts.followed_collection_commands import _source_contains

    existing = ordinary_urls(host)
    if existing is None:
        host._announce("Could not check podcasts you already follow. Nothing was followed.")
        return None
    existing.update(show.feed_url for show in expected.shows)
    eligible = []
    for show in prepared:
        if show.feed_url not in existing and _source_contains(
            show.public_collection_source_url, show.feed_url
        ):
            eligible.append(show)
            existing.add(show.feed_url)
    skipped = len(prepared) - len(eligible)
    if not eligible:
        return 0, skipped
    try:
        saved = store.follow_many(app_data_dir(), expected, tuple(eligible))
    except Exception:  # noqa: BLE001 - exact CAS conflict must not silently rebase
        host._announce(
            "Collection podcasts changed or could not be saved. Review again; nothing was followed."
        )
        return None
    _refresh_tree(host, saved)
    return len(saved.shows) - len(expected.shows), skipped


def unfollow(host: Any, show_id: str) -> bool:
    current = snapshot(host)
    if current is None:
        return False
    show = current.find_show(show_id)
    if show is None:
        host._announce("That collection podcast is no longer followed.")
        return False
    from quill.core.podcasts import public_collection_library as store
    from quill.ui.podcasts.collection_tree_actions import _confirm

    generation = life.begin(host)
    if (
        not _confirm(
            host,
            "Unfollow Collection Podcast",
            f"Stop following {show.title} in your collection podcasts? "
            "The podcasts in your personal library are unchanged. "
            "Saved collection audio stays on this device.",
        )
        or not life.current(host, generation)
        or not enabled()
    ):
        return False
    try:
        saved = store.unfollow(app_data_dir(), current, show_id)
    except Exception:  # noqa: BLE001 - no silent conflict/rebase
        host._announce("Collection podcasts changed or could not be saved. Nothing was unfollowed.")
        return False
    _refresh_tree(host, saved)
    host._announce(f"Unfollowed {show.title} from your collection podcasts.")
    return True


def _refresh_tree(host: Any, saved: Any) -> None:
    host._cast_guarded_membership_urls = frozenset(show.feed_url for show in saved.shows)
    redraw = getattr(host, "_reload_library_tree", None)
    if callable(redraw) and life.alive(host):
        redraw()


def open_show(host: Any, show_id: str) -> None:
    current = snapshot(host)
    if current is None:
        return
    show = current.find_show(show_id)
    if show is None:
        host._announce("That collection podcast is no longer followed.")
        return
    from quill.ui.podcasts.collection_episodes_dialog import show_episodes

    show_episodes(host, show_id)


def open_my(host: Any) -> None:
    """Collection membership survives changes to an OPML source or its rows."""
    current = snapshot(host)
    if current is None:
        return
    if not current.shows:
        host._announce(
            "You do not follow any individual collection podcasts yet. "
            "Choose a podcast in Collections to preview and follow."
        )
        return
    from quill.ui.podcasts.followed_collection_commands import _choose

    generation = life.begin(host)
    shown = tuple(current.shows)
    from urllib.parse import urlsplit

    index = _choose(
        host,
        "My Collection Podcasts",
        "Choose a followed collection podcast, separate from your personal library.",
        [
            f"{show.title}, {urlsplit(show.feed_url).hostname}, {len(show.episodes)} episodes"
            for show in shown
        ],
    )
    if index is None or not 0 <= index < len(shown) or not life.current(host, generation):
        return
    open_show(host, shown[index].id)
