"""Searching a second folder with Find must reset the first (#3806)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.ui.radio import browse_find


class _Node:
    def __init__(self, name: str) -> None:
        self.name = name
        self.data: dict[str, Any] = {"folder": True, "loaded": False}
        self.children: list[Any] = []

    def IsOk(self) -> bool:  # noqa: N802 - wx spelling
        return True


class _Tree:
    def __init__(self) -> None:
        self.collapsed: list[_Node] = []

    def DeleteChildren(self, node: _Node) -> None:  # noqa: N802
        node.children.clear()

    def AppendItem(self, node: _Node, text: str) -> _Node:  # noqa: N802
        child = _Node(text)
        node.children.append(child)
        return child

    def SetItemData(self, node: _Node, data: dict[str, Any]) -> None:  # noqa: N802
        node.data = data

    def Collapse(self, node: _Node) -> None:  # noqa: N802
        self.collapsed.append(node)

    def Expand(self, node: _Node) -> None:  # noqa: N802
        pass

    def GetFirstChild(self, node: _Node) -> tuple[Any, int]:  # noqa: N802
        return (node.children[0] if node.children else SimpleNamespace(IsOk=lambda: False)), 0

    def SelectItem(self, node: Any) -> None:  # noqa: N802
        pass

    def SetFocus(self) -> None:  # noqa: N802
        pass


def test_a_second_folder_search_puts_the_first_folder_back() -> None:
    tree = _Tree()
    first, second = _Node("A"), _Node("B")
    host: Any = SimpleNamespace(
        _tree=tree,
        _find_return_node=None,
        _find_active=False,
        _announce=lambda _t: None,
        _is_folder_data=lambda d: bool(d and d.get("folder")),
        _placeholder=lambda: {"placeholder": True},
        _node_data=lambda n: n.data,
    )
    browse_find.show_find_results(host, first, "A", [{"label": "hit"}], False)
    first_data = first.data
    assert first_data["loaded"] is True
    browse_find.show_find_results(host, second, "B", [{"label": "hit"}], False)
    assert first.data["loaded"] is False
    assert first in tree.collapsed
    assert host._find_return_node is second
