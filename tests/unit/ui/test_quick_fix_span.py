"""Large edits must use bulk comparisons and preserve native offsets."""

from unittest.mock import Mock

import pytest

from quill.core.lsp.convert import QuickFix
from quill.core.selection import changed_span
from quill.core.text_units import native_offset, utf16_length
from quill.ui import problems_commands as problems


class BulkText(str):
    def __getitem__(self, key):
        assert isinstance(key, slice), "per-character access in a document edit"
        return super().__getitem__(key)

    def __iter__(self):
        raise AssertionError("iterated over the whole buffer")


@pytest.mark.parametrize("n", [65535, 65536, 65537, 1000000])
def test_shared_span_handles_chunk_edges_and_unequal_replacements(n):
    left = "a" * n
    right = "b" * (n + 3)
    before = BulkText(left + "旧" + right)
    after = BulkText(left + "new" + right)
    assert changed_span(before, after) == (n, n + 1, "new")


def test_quick_fix_one_native_replacement_for_two_distant_edits(monkeypatch):
    prefix = "😀" + "a" * 500000
    before = BulkText(prefix + "1😀2" + "z" * 500000)
    i = len(prefix)
    fix = QuickFix("Change digits", ((i, i + 1, "X"), (i + 2, i + 3, "YY")), False)
    host = Mock()
    host._problems_text.return_value = before
    host._problems_choose.return_value = 0
    monkeypatch.setattr(
        problems, "native_offset", lambda text, n: native_offset(text, n, platform="win32")
    )
    problems.ProblemsCommandsMixin._offer_quick_fixes(host, before, [fix])
    host._problems_replace.assert_called_once_with(i + 1, i + 5, "X😀YY")


def test_native_units_use_bulk_counting_even_with_unpaired_surrogate():
    assert utf16_length(BulkText("a" * 100000 + "😀\ud800")) == 100003
