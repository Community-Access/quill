"""State a window keeps for each open document, keyed by document identity.

A window that holds several documents in tabs keeps a great deal of state that
looks window-wide and is not: the last autosaved revision (#2687), the cached
text and edit journal the status bar reads (#4520, #4542). Keying any of it on
``Document.revision`` alone is wrong, because the revision is a per-document
counter and two tabs are routinely at the same number.

``Document`` is an unhashable dataclass, so the key is ``id(document)``, and
each entry keeps the document itself so a recycled ``id()`` of a closed
document can never answer for a new one. Entries for documents that are no
longer open are dropped whenever a new one is added, so a closed tab's state
goes with it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

__all__ = ["PerDocument", "per_document_store"]


class PerDocument[T]:
    """A small identity-keyed map from open documents to one value each."""

    __slots__ = ("_entries",)

    def __init__(self) -> None:
        self._entries: dict[int, tuple[object, T]] = {}

    def get(self, document: object) -> T | None:
        """The value kept for *document*, or ``None`` when there is none."""
        entry = self._entries.get(id(document))
        if entry is None or entry[0] is not document:
            return None
        return entry[1]

    def set(self, document: object, value: T, open_documents: Iterable[object] = ()) -> T:
        """Keep *value* for *document*, forgetting documents no longer open.

        *open_documents* is every document still open; *document* always
        counts as open. Returns *value* so a caller can create and keep in one
        expression.
        """
        open_ids = {id(document), *(id(other) for other in open_documents)}
        for key in [key for key in self._entries if key not in open_ids]:
            del self._entries[key]
        self._entries[id(document)] = (document, value)
        return value

    def get_or_create(
        self, document: object, create: Callable[[], T], open_documents: Iterable[object] = ()
    ) -> T:
        """The value kept for *document*, creating and keeping one if there is none."""
        value = self.get(document)
        if value is None:
            value = self.set(document, create(), open_documents)
        return value

    def __len__(self) -> int:
        return len(self._entries)

    def __contains__(self, document: object) -> bool:
        return self.get(document) is not None


def per_document_store(owner: Any, name: str) -> PerDocument[Any]:
    """The :class:`PerDocument` kept on *owner* under *name*, made on first use."""
    store = getattr(owner, name, None)
    if not isinstance(store, PerDocument):
        store = PerDocument()
        setattr(owner, name, store)
    return store
