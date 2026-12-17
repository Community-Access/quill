"""One unknown count must not discard adjacent directory or account data."""

import pytest

from quill.core.scribe.model import Account, ScribeSettings, parse_documents


@pytest.mark.parametrize("bad", [float("inf"), float("-inf"), float("nan")])
def test_missing_counts_are_unknown_and_other_rows_survive(bad):
    docs = parse_documents([{"id": "one", "page_count": bad}, {"id": "two", "page_count": 6}])
    assert [d.page_count for d in docs] == [None, 6]
    account = Account.from_mappings({"email": "a@example.test"}, {"pages_remaining": bad})
    assert account.email == "a@example.test" and account.pages_remaining is None
    assert ScribeSettings.from_mapping({"braille_cells_per_line": bad}).braille_cells_per_line == 40
