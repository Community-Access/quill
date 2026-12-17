"""Merge Into and Convert never delete a term that still has items (#2636).

merge_terms moved only the items its preview listed and then force-deleted
the source, so an item filed meanwhile lost its term; one missing item raised
out of a half-moved merge; convert_term deleted the source with a target id of
0; and exact-name lookups read only the first ten search results.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import site_admin
from quill.core.wordpress import workbench_create as wc
from quill.core.wordpress.api import WordPressApiError


class _Site:
    """Posts with categories; categories by id; records every write."""

    def __init__(self) -> None:
        self.posts: dict[int, list[int]] = {}
        self.terms: dict[int, str] = {}
        self.writes: list[tuple[str, str, Any]] = []
        self.missing: set[int] = set()
        self.filed_meanwhile: tuple[int, int] | None = None  # (post, term) on first move
        self.refuse_create = False
        self.search_sizes: list[object] = []

    def iter_collection(self, route: str, params: Any = None, **_kw: Any):
        term = int((params or {}).get("categories", 0))
        for post, cats in list(self.posts.items()):
            if term in cats:
                yield {"id": post}

    def get(self, route: str, **params: Any) -> Any:
        if route.startswith("wp/v2/posts/"):
            post = int(route.rsplit("/", 1)[1])
            if post in self.missing:
                raise WordPressApiError("Not found.", status=404)
            return {"id": post, "categories": list(self.posts[post])}
        if route == "wp/v2/categories":
            self.search_sizes.append(params.get("per_page"))
            name = str(params.get("search", "")).casefold()
            return [{"id": i, "name": n} for i, n in self.terms.items() if name in n.casefold()]
        return {}

    def post(self, route: str, body: Any = None, **_p: Any) -> Any:
        self.writes.append(("POST", route, body))
        if route.startswith("wp/v2/posts/"):
            post = int(route.rsplit("/", 1)[1])
            self.posts[post] = list(body["categories"])
            if self.filed_meanwhile is not None:
                new_post, term = self.filed_meanwhile
                self.filed_meanwhile = None
                self.posts[new_post] = [term]
            return {"id": post}
        if route == "wp/v2/categories":
            if self.refuse_create:
                return {"code": "odd"}
            ident = 500 + len(self.terms)
            self.terms[ident] = body["name"]
            return {"id": ident}
        return {}

    def delete(self, route: str, **params: Any) -> Any:
        self.writes.append(("DELETE", route, params))
        return {}

    def deleted(self) -> list[str]:
        return [route for verb, route, _ in self.writes if verb == "DELETE"]


@pytest.fixture(autouse=True)
def _one_post_type(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wc, "_types_using", lambda _api, _tax: [("categories", "wp/v2/posts")])
    monkeypatch.setattr(wc, "_term_route", lambda _api, _tax: "wp/v2/categories")


def test_an_item_filed_under_the_source_meanwhile_is_moved_before_the_delete() -> None:
    api = _Site()
    api.posts = {1: [5], 2: [5]}
    preview = wc.merge_preview(api, "category", (5, "Old"), (9, "New"))  # type: ignore[arg-type]
    api.filed_meanwhile = (3, 5)  # someone files post 3 under Old during the merge
    failed = wc.merge_terms(api, "category", 5, 9, preview)  # type: ignore[arg-type]
    assert failed == []
    assert api.posts == {1: [9], 2: [9], 3: [9]}
    assert api.deleted() == ["wp/v2/categories/5"]


def test_a_missing_item_is_a_failure_not_an_abort_and_the_source_stays() -> None:
    api = _Site()
    api.posts = {1: [5], 2: [5], 3: [5]}
    preview = wc.merge_preview(api, "category", (5, "Old"), (9, "New"))  # type: ignore[arg-type]
    api.missing = {2}
    failed = wc.merge_terms(api, "category", 5, 9, preview)  # type: ignore[arg-type]
    assert failed == [2]
    assert api.posts[1] == [9] and api.posts[3] == [9]
    assert api.deleted() == []


def test_convert_refuses_when_the_site_did_not_make_the_new_term() -> None:
    api = _Site()
    api.posts = {1: [5]}
    api.refuse_create = True
    with pytest.raises(WordPressApiError):
        wc.convert_term(api, {"id": 5, "name": "Old"}, "post_tag", "category")  # type: ignore[arg-type]
    assert api.deleted() == []
    assert api.posts == {1: [5]}


def test_convert_finds_the_exact_name_past_the_first_page_of_search() -> None:
    api = _Site()
    api.posts = {1: [5]}
    api.terms = {600 + n: f"News {n}" for n in range(12)}
    api.terms[700] = "News"
    target_id, failed = wc.convert_term(  # type: ignore[arg-type]
        api, {"id": 5, "name": "News"}, "post_tag", "category"
    )
    assert (target_id, failed) == (700, [])
    assert all(size == 100 for size in api.search_sizes)


@pytest.mark.parametrize("raw", [None, [], "oops", {"id": "x"}])
def test_an_odd_answer_after_a_write_reads_as_an_empty_user_or_plugin(raw: object) -> None:
    """The write already succeeded: parsing its answer must not raise."""
    assert site_admin.user_from_payload(raw).id == 0
    assert site_admin.plugin_from_payload(raw).plugin == ""
