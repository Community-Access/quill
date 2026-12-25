"""Emmet expansion: resolve multipliers and ``$`` numbering, within a size limit.

Split from :mod:`quill.core.emmet`, which imports this module. Nothing here
imports that one while loading (its error class is fetched when it is needed),
so either can be imported first.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from quill.core.emmet import EmmetNode

_NUMBERING_RE = re.compile(r"\$+")

#: Most elements one abbreviation may expand to. Multipliers multiply down the
#: tree, so ``ul*500>li*500>b*500`` asks for 125 million elements: the editor
#: froze building them (#4713 row 8). A real table or list is a few hundred.
MAX_EXPANDED_NODES = 5000

#: Longest run of digits read as a multiplier. Anything longer is past the
#: limit above whatever it says, and ``int()`` refuses very long digit strings.
_MAX_MULTIPLIER_DIGITS = 6


def multiplier_from_digits(digits: str) -> int:
    """The multiplier written as *digits*, refusing one no expansion could honour."""
    if not digits.isdecimal() or len(digits) > _MAX_MULTIPLIER_DIGITS:
        raise _too_large()
    return int(digits)


def _substitute_numbering(value: str, index: int, total: int) -> str:
    def repl(match: re.Match[str]) -> str:
        width = len(match.group(0))
        return str(index).zfill(width) if width > 1 else str(index)

    return _NUMBERING_RE.sub(repl, value)


def _apply_numbering(node: EmmetNode, index: int, total: int) -> None:
    if node.id is not None:
        node.id = _substitute_numbering(node.id, index, total)
    node.classes = [_substitute_numbering(c, index, total) for c in node.classes]
    node.attrs = [
        (name, _substitute_numbering(value, index, total) if value is not None else value)
        for name, value in node.attrs
    ]
    if node.text is not None:
        node.text = _substitute_numbering(node.text, index, total)


def _expand_node(node: EmmetNode, ambient: tuple[int, int] = (1, 1)) -> list[EmmetNode]:
    """Resolve one node's multiplier/numbering, propagating ``ambient`` (the
    nearest enclosing repetition's index/total) to descendants that have no
    multiplier of their own -- so ``li*3>span.label$`` numbers the span by
    its enclosing ``li`` instance rather than always rendering ``label1``.
    """
    if node.is_fragment:
        total = max(node.multiplier, 1)
        result: list[EmmetNode] = []
        for index in range(1, total + 1):
            for template in node.children:
                result.extend(_expand_node(template.clone(), ambient=(index, total)))
        return result

    total = max(node.multiplier, 1)
    if total > 1:
        result = []
        for index in range(1, total + 1):
            copy = node.clone()
            copy.multiplier = 1
            result.extend(_expand_node(copy, ambient=(index, total)))
        return result

    copy = node.clone()
    _apply_numbering(copy, ambient[0], ambient[1])
    expanded_children: list[EmmetNode] = []
    for child in copy.children:
        expanded_children.extend(_expand_node(child, ambient=ambient))
    copy.children = expanded_children
    return [copy]


def _too_large() -> Exception:
    from quill.core.emmet import EmmetSyntaxError

    return EmmetSyntaxError(
        f"This abbreviation would insert more than {MAX_EXPANDED_NODES:,} elements; "
        "use smaller multipliers."
    )


def _expanded_size(node: EmmetNode) -> int:
    """How many elements *node* becomes once its multipliers are resolved.

    Arithmetic only, so the answer costs nothing however large it is. Stops
    counting once past the limit.
    """
    inner = 0 if node.is_fragment else 1
    for child in node.children:
        inner += _expanded_size(child)
        if inner > MAX_EXPANDED_NODES:
            return inner
    return max(node.multiplier, 1) * inner


def expand_tree(roots: list[EmmetNode]) -> list[EmmetNode]:
    """Resolve multipliers and ``$`` numbering, returning the final tree.

    Refuses, before building anything, an abbreviation that would expand past
    :data:`MAX_EXPANDED_NODES`.
    """
    total = 0
    for root in roots:
        total += _expanded_size(root)
        if total > MAX_EXPANDED_NODES:
            raise _too_large()
    expanded: list[EmmetNode] = []
    for root in roots:
        expanded.extend(_expand_node(root))
    return expanded
