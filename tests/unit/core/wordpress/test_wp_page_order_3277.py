"""#3277: Save Page Order changes only the pages that moved, and never re-parents an orphan."""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import site_structure as ss


class Api:
    def __init__(self, pages: list[dict[str, Any]]) -> None:
        self.pages = pages
        self.batches: list[list[dict[str, Any]]] = []

    def iter_collection(self, route: str, params: Any = None, **_kw: Any) -> Any:
        assert route == "wp/v2/pages"
        return iter(self.pages)

    def batch(self, requests: list[dict[str, Any]]) -> list[Any]:
        self.batches.append(requests)
        return [{"status": 200} for _ in requests]


def _page(pid: int, title: str, parent: int = 0, order: int = 0) -> dict[str, Any]:
    return {
        "id": pid,
        "title": {"rendered": title},
        "parent": parent,
        "menu_order": order,
        "status": "publish",
    }


# Every page has menu_order 0, as on most sites; QUILL lists them by title.
SITE = [
    _page(1, "About"),
    _page(2, "Contact"),
    _page(3, "Events"),
    _page(4, "History", parent=1),
    _page(5, "Team", parent=1),
    _page(6, "Volunteers", parent=1),
    _page(7, "Old sponsor", parent=99, order=4),  # its parent is in the Trash
]


def _find(tree: list[ss.PageNode], pid: int) -> ss.PageNode:
    return next(n for _d, n, _s in ss.walk_pages(tree) if n.id == pid)


def _sent(api: Api) -> dict[str, dict[str, int]]:
    return {r["path"]: r["body"] for batch in api.batches for r in batch}


def test_a_tree_nobody_moved_sends_nothing() -> None:
    api = Api(SITE)
    tree = ss.load_page_tree(api)
    assert ss.page_order_changes(tree) == []
    assert ss.save_page_order(api, tree) == 0 and api.batches == []


def test_moving_one_child_leaves_the_top_level_and_the_orphan_alone() -> None:
    api = Api(SITE)
    tree = ss.load_page_tree(api)
    assert ss.page_move(tree, _find(tree, 6), "up") == "Volunteers moved up, 2 of 3."
    ss.save_page_order(api, tree)
    assert _sent(api) == {
        "/wp/v2/pages/6": {"parent": 1, "menu_order": 1},
        "/wp/v2/pages/5": {"parent": 1, "menu_order": 2},
    }  # History stays at 0, and About, Contact, Events and the orphan are never sent


def test_reordering_the_top_level_never_gives_the_orphan_parent_zero() -> None:
    api = Api(SITE)
    tree = ss.load_page_tree(api)
    orphan = _find(tree, 7)
    assert ss.is_orphan(tree, orphan) and not ss.is_orphan(tree, _find(tree, 4))
    assert ss.page_move(tree, _find(tree, 3), "up")
    ss.save_page_order(api, tree)
    sent = _sent(api)
    assert "/wp/v2/pages/7" not in sent
    assert sent == {
        "/wp/v2/pages/3": {"parent": 0, "menu_order": 1},
        "/wp/v2/pages/2": {"parent": 0, "menu_order": 2},
    }
    assert ss.page_order_changes(tree) == []  # saved: nothing left to send


def test_an_orphan_cannot_be_shuffled_among_pages_that_are_not_its_siblings() -> None:
    tree = ss.load_page_tree(Api(SITE))
    orphan = _find(tree, 7)
    assert ss.page_move(tree, orphan, "up") == "" and ss.page_move(tree, orphan, "down") == ""
    assert ss.page_order_changes(tree) == []


def test_moving_the_orphan_under_a_page_is_an_explicit_change_and_is_sent() -> None:
    api = Api(SITE)
    tree = ss.load_page_tree(api)
    orphan = _find(tree, 7)
    assert ss.page_move(tree, orphan, "in") == "Old sponsor is now under Events."
    ss.save_page_order(api, tree)
    assert _sent(api) == {"/wp/v2/pages/7": {"parent": 3, "menu_order": 0}}
