"""Bound source inspection without relying on wall-clock timing."""

from unittest.mock import Mock

from quill.core.find_model import FindQuery
from quill.core.open_documents_search import OpenDoc, find_all_across
from quill.ui.find_dialog import QuillFindDialog


def test_find_in_open_documents_counts_each_prefix_once():
    class Document(str):
        scanned = 0

        def count(self, sub, start=0, end=None):
            self.scanned += (end if end is not None else len(self)) - start
            return super().count(sub, start, end)

    text = Document("pre\r\n" + "x x\r\n" * 1000)
    hits, more = find_all_across([OpenDoc("test", text)], FindQuery(text="x"), max_matches=1998)
    assert more and len(hits) == 1998
    assert (hits[-1][1].line, hits[-1][1].column) == (1000, 3)
    assert text.scanned <= len(text)


def test_find_announces_bounded_context_without_walking_the_document():
    class Document(str):
        def __getitem__(self, key):
            assert isinstance(key, slice)
            assert (key.stop if key.stop is not None else len(self)) - (key.start or 0) <= 512
            return super().__getitem__(key)

    host = Mock()
    host._build_query.return_value = FindQuery(text="needle")
    host._host.get_text.return_value = Document("a" * 20000 + "needle" + "z" * 20000)
    host.query_anchor.return_value = 0
    QuillFindDialog.find(host, backwards=False)
    host._host.select_range.assert_called_once_with(20000, 20006)
    spoken = host._host.announce.call_args.args[0]
    assert "needle" in spoken and len(spoken) <= 126
