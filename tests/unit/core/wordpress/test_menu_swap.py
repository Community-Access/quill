"""Replacing a menu never leaves the live one empty (review #2233)."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.menu_swap import delete_menu_items, rolled_back_on_error


class _Api:
    def __init__(self) -> None:
        self.deleted: list[str] = []

    def delete(self, route: str, **kwargs: Any) -> None:
        self.deleted.append(route)


def test_a_failed_create_takes_the_new_items_back_out() -> None:
    api = _Api()
    made: dict[int, int] = {}
    with pytest.raises(WordPressApiError):
        with rolled_back_on_error(api, made):  # type: ignore[arg-type]
            made[1] = 101
            made[2] = 102
            raise WordPressApiError("refused")
    assert api.deleted == ["wp/v2/menu-items/101", "wp/v2/menu-items/102"]


def test_a_clean_create_deletes_nothing_until_asked() -> None:
    api = _Api()
    made: dict[int, int] = {}
    with rolled_back_on_error(api, made):  # type: ignore[arg-type]
        made[1] = 101
    assert api.deleted == []
    delete_menu_items(api, [{"id": 51}, {"id": 52}])  # type: ignore[arg-type]
    assert api.deleted == ["wp/v2/menu-items/51", "wp/v2/menu-items/52"]


def test_a_refused_old_link_does_not_stop_the_rest_and_is_counted() -> None:
    """#3302: the first refusal left every later old link in place, unsaid."""

    class _Refuses(_Api):
        def delete(self, route: str, **kwargs: Any) -> None:
            super().delete(route, **kwargs)
            if route.endswith("/52"):
                raise WordPressApiError("refused", status=403)

    api = _Refuses()
    with pytest.raises(WordPressApiError, match="1 of the old ones could not be removed"):
        delete_menu_items(api, [{"id": 51}, {"id": 52}, {"id": 53}])  # type: ignore[arg-type]
    assert api.deleted == [f"wp/v2/menu-items/{n}" for n in (51, 52, 53)]
