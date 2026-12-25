"""A typed name means exactly one term or person, or it is refused (#4689 rows 47, 54, 55).

A fake site answers ``search`` the way WordPress does: every row that
*contains* the text, a page of a hundred at a time. The first row of that was
taken as the answer in the filter, and the first hundred rows in a batch.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import query as wq
from quill.core.wordpress.api import WordPressApiError
from quill.core.wordpress.exact_lookup import named
from quill.core.wordpress.workbench_filter import resolve_terms
from quill.core.wordpress.workbench_plain_batch import parse_request, resolve
from quill.core.wordpress.workbench_sheet_words import term_ids


@pytest.fixture(autouse=True)
def _no_taxonomy_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """The filter asks the cache for a plugin taxonomy's route; these are core's."""
    from quill.core.wordpress import site_taxonomies as tx

    monkeypatch.setattr(tx, "cached_taxonomies", lambda _api: {})


class Site:
    def __init__(self, **collections: list[dict[str, Any]]) -> None:
        self.data = {f"wp/v2/{base}": rows for base, rows in collections.items()}
        self.fail: set[str] = set()
        self.pages_read = 0

    def _matching(self, route: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        if route in self.fail:
            raise WordPressApiError("The site is down.", status=500)
        rows = self.data.get(route, [])
        if "slug" in params:
            return [dict(r) for r in rows if r.get("slug") == params["slug"]]
        if "search" in params:
            word = str(params["search"]).casefold()
            rows = [r for r in rows if word in str(r.get("name", "")).casefold()]
        return [dict(r) for r in rows]

    def get(self, route: str, **params: Any) -> Any:
        return self._matching(route, params)[:10]  # WordPress's default page is ten rows

    def iter_collection(self, route: str, params: Any = None, *, max_pages: int = 1000, **_kw: Any):
        rows = self._matching(route, dict(params or {}))
        for start in range(0, min(len(rows), max_pages * 100), 100):
            self.pages_read += 1
            yield from rows[start : start + 100]


CATEGORIES = [
    {"id": 1, "name": "Newsletters", "slug": "newsletters"},
    {"id": 2, "name": "Old News", "slug": "old-news"},
    {"id": 3, "name": "News", "slug": "latest"},
    {"id": 4, "name": "Q&amp;A", "slug": "questions"},
]


# -- row 47: the filter ---------------------------------------------------------------


def test_a_filter_by_name_takes_the_term_with_that_name_not_the_first_that_contains_it() -> None:
    resolver = resolve_terms(Site(categories=CATEGORIES))  # type: ignore[arg-type]
    assert resolver("categories", ["news"]) == ["3"]  # it was 1, Newsletters
    assert resolver("categories", ["Q&A"]) == ["4"]
    assert resolver("categories", ["old-news", "7"]) == ["2", "7"]  # a slug, and a number


def test_a_filter_name_that_only_contains_matches_is_refused() -> None:
    resolver = resolve_terms(Site(categories=CATEGORIES))  # type: ignore[arg-type]
    with pytest.raises(wq.QueryError, match="There is no categories called new on this site"):
        resolver("categories", ["new"])


def test_a_filter_name_two_terms_share_is_refused_with_their_numbers() -> None:
    twice = [*CATEGORIES, {"id": 9, "name": "News", "slug": "news-archive"}]
    resolver = resolve_terms(Site(categories=twice))  # type: ignore[arg-type]
    with pytest.raises(wq.QueryError) as refused:
        resolver("categories", ["News"])
    assert "2 categories on this site are called News, numbers 3 and 9" in str(refused.value)


def test_a_site_that_will_not_answer_is_not_reported_as_no_such_term() -> None:
    site = Site(categories=CATEGORIES)
    site.fail.add("wp/v2/categories")
    with pytest.raises(wq.QueryError, match="would not look up News in categories"):
        resolve_terms(site)("categories", ["News"])  # type: ignore[arg-type]


def test_a_name_past_the_first_page_of_matches_is_found() -> None:
    tags = [{"id": n, "name": f"Radio show {n}"} for n in range(1, 251)]
    tags.append({"id": 900, "name": "Radio"})
    site = Site(tags=tags)
    assert [r["id"] for r in named(site, "wp/v2/tags", "radio")] == [900]  # type: ignore[arg-type]
    assert site.pages_read == 3


def test_the_spelling_as_typed_wins_among_case_variants() -> None:
    tags = [{"id": 1, "name": "News"}, {"id": 2, "name": "news"}]
    site = Site(tags=tags)
    assert [r["id"] for r in named(site, "wp/v2/tags", "news")] == [2]  # type: ignore[arg-type]
    assert len(named(site, "wp/v2/tags", "NEWS")) == 2  # type: ignore[arg-type]


# -- row 54: the plain-language batch -------------------------------------------------


def _plan(site: Site, words: str) -> Any:
    return resolve(parse_request(words, ["A"], "A"), "A", site)  # type: ignore[arg-type]


def test_a_batch_finds_the_author_past_the_first_hundred_matches() -> None:
    users = [{"id": n, "name": f"Sam {n}"} for n in range(1, 151)]
    users.append({"id": 700, "name": "Sam"})
    site = Site(users=users, posts=[{"id": 5, "type": "post", "status": "draft", "author": 700}])
    plan = _plan(site, "move all drafts by Sam to pending")
    assert plan.problem == ""
    assert not plan.sentence.startswith("A: nothing")


def test_a_batch_refuses_two_people_with_one_name() -> None:
    site = Site(users=[{"id": 4, "name": "Sam Lee"}, {"id": 9, "name": "Sam Lee"}], posts=[])
    plan = _plan(site, "move all drafts by Sam Lee to pending")
    assert plan.rows == []
    assert plan.sentence == (
        "A: nothing, because it has 2 accounts called Sam Lee, numbers 4 and 9, "
        "and QUILL will not guess which you mean."
    )


def test_a_batch_refuses_two_categories_with_one_name_and_never_makes_a_tag_twice() -> None:
    site = Site(
        categories=[{"id": 3, "name": "News"}, {"id": 8, "name": "News"}],
        tags=[{"id": 5, "name": "Old"}, {"id": 6, "name": "old"}],
        posts=[],
    )
    assert (
        "2 categories called News, numbers 3 and 8"
        in _plan(site, "move drafts in the category News to pending").problem
    )
    tagged = _plan(site, "add tag OLD to posts")
    assert "2 tags called OLD" in tagged.problem and tagged.make_tag == ""


# -- row 55: a term whose name is a number -------------------------------------------


def test_a_term_named_like_a_number_is_that_term_not_the_term_with_that_id() -> None:
    names = {"2024": 57, "Top (10)": 61, "News": 12}
    assert term_ids(["2024"], names) == ([57], [])  # it was [2024]
    assert term_ids(["Top (10)"], names) == ([61], [])  # it was [10]
    assert term_ids(["News (12)", "news", "88", "Sport (40)"], names) == ([12, 12, 88, 40], [])


def test_names_nothing_knows_are_still_named_as_unknown() -> None:
    assert term_ids(["Weather", " ", "²"], {"News": 12}) == ([], ["Weather", "²"])
