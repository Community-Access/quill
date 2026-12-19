"""quill.core.per_document: state kept per open document, by identity."""

from __future__ import annotations

from quill.core.document import Document
from quill.core.per_document import PerDocument, per_document_store


def test_equal_documents_are_kept_apart() -> None:
    store: PerDocument[str] = PerDocument()
    first, second = Document(text="same"), Document(text="same")
    assert first == second  # dataclass equality is why identity is the key
    store.set(first, "a", [second])
    store.set(second, "b", [first])
    assert store.get(first) == "a"
    assert store.get(second) == "b"


def test_closed_documents_are_forgotten_on_the_next_set() -> None:
    store: PerDocument[int] = PerDocument()
    first, second = Document(), Document()
    store.set(first, 1)
    store.set(second, 2, [])
    assert first not in store
    assert store.get(second) == 2


def test_get_or_create_creates_once() -> None:
    store: PerDocument[list[int]] = PerDocument()
    document = Document()
    made = store.get_or_create(document, list)
    assert store.get_or_create(document, lambda: [99]) is made


def test_store_is_made_once_per_owner() -> None:
    class Owner:
        pass

    owner = Owner()
    assert per_document_store(owner, "_x") is per_document_store(owner, "_x")
