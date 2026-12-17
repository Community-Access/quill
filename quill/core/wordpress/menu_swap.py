"""Replace a menu's links without ever leaving the live menu empty (review #2233).

The old way deleted every existing link first and then created the new ones, so
one refused link left the site's menu empty or half-built. The new links are
created first and the old ones removed last; if creating fails, the new ones
are taken back out and the menu is as it was.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from typing import Any

from quill.core.wordpress.api import WordPressApi, WordPressApiError


def delete_menu_items(api: WordPressApi, items: Sequence[Mapping[str, Any]]) -> None:
    """Force-delete each menu item (a REST row with an ``id``) in *items*.

    Runs after the new links exist, so it goes on past a refusal and then says
    how many old links are left: stopping at the first one used to leave the
    menu holding both sets behind a bare error (#3302).
    """
    stuck = 0
    for item in items:
        try:
            api.delete(f"wp/v2/menu-items/{int(item.get('id', 0) or 0)}", force=True)
        except WordPressApiError:
            stuck += 1
    if stuck:
        raise WordPressApiError(
            f"the new links are in place, but {stuck} of the old ones could not be "
            "removed, so the menu shows both; remove the old ones in the site's menu editor"
        )


@contextmanager
def rolled_back_on_error(api: WordPressApi, created: dict[int, int]) -> Iterator[None]:
    """Run a block that fills *created* (source id to new id); undo it if it raises."""
    try:
        yield
    except WordPressApiError:
        for new_id in created.values():
            with suppress(WordPressApiError):
                api.delete(f"wp/v2/menu-items/{new_id}", force=True)
        raise
