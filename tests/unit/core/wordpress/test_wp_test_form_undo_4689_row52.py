"""#4689 row 52: Test This Form's undo names only the entry the test made.

A fake Gravity Forms with fake entries; no form is submitted anywhere.
"""

from __future__ import annotations

from typing import Any

from quill.core.wordpress import workbench_gravity_submit as submitting
from quill.core.wordpress.api import WordPressApiError

PAGE = "https://radio.example/contact/"
REST = "https://radio.example/wp-json/gf/v2/forms/1/submissions"
VALUES = {"input_1": "Ann Example", "input_2": "ann@example.org", "input_3": ""}


class _Gf:
    """Entries by id; *arrive* are added when the submission is posted."""

    def __init__(
        self, entries: list[dict[str, Any]], arrive: list[dict[str, Any]], *, unreadable=False
    ) -> None:
        self.entries = entries
        self.arrive = arrive
        self.unreadable = unreadable
        self.deleted: list[str] = []

    def get(self, route: str, **params: Any) -> Any:
        assert route == "gf/v2/forms/1/entries"
        if self.unreadable:
            raise WordPressApiError("You may not read entries.", status=403)
        newest = sorted(self.entries, key=lambda e: int(e["id"]), reverse=True)
        return {"entries": newest[: int(params["paging[page_size]"])]}

    def post(self, route: str, body: Any = None, **_params: Any) -> Any:
        self.entries += self.arrive
        return {"is_valid": True, "confirmation_message": "Thanks!"}


def _submit(api: _Gf) -> str:
    return submitting.submit(api, "1", VALUES, validate_only=False).entry_id


def _ours(ident: str, **more: Any) -> dict[str, Any]:
    return {"id": ident, "1": "Ann Example", "2": "ann@example.org", "source_url": REST, **more}


def _visitor(ident: str) -> dict[str, Any]:
    return {"id": ident, "1": "Bo Visitor", "2": "bo@example.net", "source_url": PAGE}


def test_a_visitor_entry_that_arrives_after_ours_is_not_the_one_undone() -> None:
    # The visitor's is the newest: the old "newest after submitting" rule named 9.
    api = _Gf([_visitor("7")], [_ours("8"), _visitor("9")])
    assert _submit(api) == "8"


def test_a_visitor_entry_alone_is_never_taken_for_the_test_entry() -> None:
    # The form kept no entry for the test (spam-held, or entries off) and a
    # visitor's arrived meanwhile.
    api = _Gf([_visitor("7")], [_visitor("8")])
    assert _submit(api) == ""


def test_the_values_sent_identify_the_entry_when_the_source_address_does_not() -> None:
    api = _Gf([], [_ours("3", source_url=PAGE), _visitor("4")])
    assert _submit(api) == "3"


def test_two_entries_that_both_qualify_name_none() -> None:
    api = _Gf([_visitor("7")], [_ours("8"), _ours("9")])
    assert _submit(api) == ""


def test_entries_that_could_not_be_read_beforehand_name_none() -> None:
    api = _Gf([_visitor("7")], [_ours("8")], unreadable=True)
    assert _submit(api) == ""


def test_an_older_entry_with_the_same_words_is_not_the_test_entry() -> None:
    # Yesterday's test is still there; today's made no entry.
    api = _Gf([_ours("5")], [])
    assert _submit(api) == ""


def test_what_marks_an_entry_as_the_tests() -> None:
    assert submitting.is_test_entry({"source_url": REST + "/"}, "1", VALUES)
    assert not submitting.is_test_entry({"source_url": REST}, "2", VALUES)  # another form
    assert submitting.is_test_entry({"1": " ann  example ", "2": "ANN@example.org"}, "1", VALUES)
    assert not submitting.is_test_entry({"1": "Ann Example"}, "1", VALUES)  # one value short
    assert not submitting.is_test_entry({"source_url": PAGE}, "1", {"input_1": " "})
