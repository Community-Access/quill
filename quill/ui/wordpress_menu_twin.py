"""Add and Remove in the Menus window, without a worker touching the shown tree.

``nav.add_item`` and ``nav.remove_item`` change the menu they are given and
then tell the site. Run on the worker against the window's own menu, that was
the tree the list was being read from, changed from another thread, and
changed before the site had answered (#4712 row 7).

So the worker is handed a **twin**: a private copy to change and send. When
the site has taken it, :func:`took_add` and :func:`took_remove` make the same
change to the shown tree, on the UI thread, and only then.
"""

from __future__ import annotations

import copy

from quill.core.wordpress import navigation as nav

__all__ = ["took_add", "took_remove", "twin"]


def twin(menu: nav.Menu, node: nav.MenuNode | None = None) -> tuple[nav.Menu, nav.MenuNode | None]:
    """A private copy of *menu* for the worker, and the copy's own *node*."""
    memo: dict[int, object] = {}
    trial = copy.deepcopy(menu, memo)
    found = memo.get(id(node)) if node is not None else None
    return trial, found if isinstance(found, nav.MenuNode) else None


def _positions_from(menu: nav.Menu, trial: nav.Menu) -> None:
    """Where the site now has each classic item, so the next save sends only what moved."""
    saved = {
        n.item_id: (n.loaded_parent, n.loaded_order)
        for n, _parent, _order in nav.classic_positions(trial.nodes)
        if n.item_id
    }
    for n, _parent, _order in nav.classic_positions(menu.nodes):
        if n.item_id in saved:
            n.loaded_parent, n.loaded_order = saved[n.item_id]


def took_add(menu: nav.Menu, node: nav.MenuNode, sent: nav.MenuNode) -> None:
    """The site has *sent*: *node* joins the shown tree, at the end, with the site's id."""
    node.item_id, node.loaded_parent, node.loaded_order = (
        sent.item_id,
        sent.loaded_parent,
        sent.loaded_order,
    )
    if not any(row.node is node for row in nav.walk(menu.nodes)):
        menu.nodes.append(node)


def took_remove(menu: nav.Menu, node: nav.MenuNode, trial: nav.Menu) -> None:
    """The site has let *node* go: it leaves the shown tree, its items moving up."""
    if any(row.node is node for row in nav.walk(menu.nodes)):
        nav.remove(menu.nodes, node)
    _positions_from(menu, trial)
