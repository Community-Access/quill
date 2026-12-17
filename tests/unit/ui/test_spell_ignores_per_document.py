"""Per-document spelling ignores survive id reuse and are pruned (#3835 row 19).

The store was keyed by ``id(document)`` alone and never pruned: once a tab
closed, its id could be handed to the next document, which then inherited
the closed document's ignored words, and every list lived as long as the
window.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.spelling.context_menu import IgnoreList
from quill.ui.main_frame_spell_context import SpellContextMenuMixin


class _Host(SpellContextMenuMixin):
    def __init__(self) -> None:
        self._document_tabs: list[SimpleNamespace] = []
        self.document: object = None

    def open(self, document: object) -> None:
        self._document_tabs.append(SimpleNamespace(document=document))
        self.document = document


def test_a_reused_id_does_not_inherit_a_closed_documents_list() -> None:
    host = _Host()
    first = SimpleNamespace(name="letter")
    host.open(first)
    host.spell_ignores().ignore_word("Bishqp")
    # Simulate the id being reused: a different object under the same key.
    store = host._spell_ignores_by_document
    impostor = SimpleNamespace(name="report")
    store[id(impostor)] = store.pop(id(first))
    host._document_tabs = [SimpleNamespace(document=impostor)]
    host.document = impostor

    fresh = host.spell_ignores()

    assert isinstance(fresh, IgnoreList)
    assert "bishqp" not in fresh.words


def test_closed_documents_are_pruned() -> None:
    host = _Host()
    first, second = SimpleNamespace(), SimpleNamespace()
    host.open(first)
    host.spell_ignores()
    host.open(second)
    host.spell_ignores()
    assert len(host._spell_ignores_by_document) == 2

    host._document_tabs = [tab for tab in host._document_tabs if tab.document is second]
    host.spell_ignores()

    assert list(host._spell_ignores_by_document) == [id(second)]
