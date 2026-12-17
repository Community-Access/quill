"""The rest of #2792: bulk edit, its undo, unused terms and Fix in Bulk read the site's answers.

Fake transports only: ``WordPressApi.request`` is replaced by a scripted site,
so ``batch``, ``get`` and ``iter_collection`` run their real code.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest

from quill.core.wordpress import site, site_fixes, site_library
from quill.core.wordpress.api import ApiResponse, WordPressApi, WordPressApiError
from quill.core.wordpress.site import Term


class _Site(WordPressApi):
    """Answers each request from *routes*: ``(method, route) -> payload or callable``."""

    def __init__(self, routes: dict[tuple[str, str], Any]) -> None:  # noqa: D107
        self.site_name = "Test Site"
        self.routes = routes
        self.sent: list[tuple[str, str, Any, dict[str, Any]]] = []

    def request(  # type: ignore[override]
        self, method: str, route: str, *, params: Any = None, json_body: Any = None, **_: Any
    ) -> ApiResponse:
        self.sent.append((method, route, json_body, dict(params or {})))
        answer = self.routes[(method, route)]
        if callable(answer):
            answer = answer(json_body, dict(params or {}))
        if isinstance(answer, Exception):
            raise answer
        return ApiResponse(answer, 200, {})

    def batches(self) -> list[list[dict[str, Any]]]:
        return [body["requests"] for m, r, body, _p in self.sent if r == "batch/v1"]


def _ok(item_id: int, stamp: str) -> dict[str, Any]:
    return {"status": 200, "body": {"id": item_id, "modified_gmt": stamp}}


def _current(stamps: dict[int, str], field: str = "status") -> Callable[..., Any]:
    def answer(_body: Any, params: dict[str, Any]) -> list[dict[str, Any]]:
        wanted = params.get("_fields", "")
        rows = []
        for item_id, stamp in stamps.items():
            row: dict[str, Any] = {"id": item_id}
            if "modified_gmt" in wanted:
                row["modified_gmt"] = stamp
            if field in wanted:
                row[field] = "publish"
            rows.append(row)
        return rows

    return answer


# --------------------------------------------------------------------------- #
# 1. bulk_edit records only what the site changed


def test_bulk_edit_keeps_undo_only_for_items_the_site_changed() -> None:
    api = _Site({
        ("GET", "wp/v2/posts"): _current({1: "", 2: "", 3: ""}),
        ("POST", "batch/v1"): {"responses": [_ok(1, "T1"), {"status": 403}, None]},
    })
    record = site_library.bulk_edit(
        api, site_id="s", kind="post", ids=[1, 2, 3], field="status", value="draft"
    )
    assert record["before"] == {"1": "publish"}
    assert record["modified"] == {"1": "T1"}
    assert record["changed"] == 1 and record["failed"] == 2


# --------------------------------------------------------------------------- #
# 2. undo_bulk_edit leaves alone what changed on the site since


def test_undo_bulk_edit_skips_items_changed_since_and_keeps_failures() -> None:
    record = {
        "site_id": "s",
        "kind": "post",
        "field": "status",
        "before": {"1": "publish", "2": "publish", "3": "pending"},
        "modified": {"1": "T1", "2": "T2", "3": "T3"},
    }
    api = _Site({
        # Post 2 was edited by someone else after the bulk edit.
        ("GET", "wp/v2/posts"): _current({1: "T1", 2: "LATER", 3: "T3"}),
        ("POST", "batch/v1"): {"responses": [{"status": 200}, None]},
    })
    result = site_library.undo_bulk_edit(api, record)
    [sent] = api.batches()
    assert [r["path"] for r in sent] == ["/wp/v2/posts/1", "/wp/v2/posts/3"]
    assert (result.put_back, result.changed_since, result.failed) == (1, 1, 1)
    # Only the item that failed stays undoable; the changed-since one is let go.
    assert result.left is not None
    assert result.left["before"] == {"3": "pending"}
    assert result.left["modified"] == {"3": "T3"}


def test_undo_bulk_edit_when_everything_changed_since_sends_nothing() -> None:
    record = {"kind": "post", "field": "status", "before": {"1": "x"}, "modified": {"1": "T1"}}
    api = _Site({("GET", "wp/v2/posts"): _current({1: "LATER"})})
    result = site_library.undo_bulk_edit(api, record)
    assert api.batches() == []
    assert (result.put_back, result.changed_since, result.failed, result.left) == (0, 1, 0, None)


# --------------------------------------------------------------------------- #
# 3. Unused terms: a draft, scheduled or private post still uses a term


def test_unused_terms_are_checked_against_posts_of_every_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(site_library, "taxonomy_field", lambda taxonomy, api=None: "categories")
    news = Term(id=5, taxonomy="category", name="News", slug="news", count=0)
    old = Term(id=6, taxonomy="category", name="Old", slug="old", count=0)
    used = Term(id=7, taxonomy="category", name="Used", slug="used", count=3)

    def posts(_body: Any, params: dict[str, Any]) -> list[dict[str, Any]]:
        assert params["status"] == "any"
        return [{"id": 40}] if params.get("categories") == 5 else []  # a draft in News

    api = _Site({("GET", "wp/v2/posts"): posts})
    candidates = site_library.unused([news, old, used], keep=0)
    assert candidates == [news, old]  # count only sees published posts
    assert site_library.confirm_unused(api, candidates) == [old]


# --------------------------------------------------------------------------- #
# 4. Fix in Bulk: a chunk that fails part-way keeps what landed


def test_send_updates_keeps_earlier_chunks_when_a_later_one_raises() -> None:
    changes = [("post", i, f"<p>{i}</p>") for i in range(1, 28)]
    calls = {"n": 0}

    def batch(body: Any, _params: dict[str, Any]) -> Any:
        calls["n"] += 1
        if calls["n"] == 1:
            return {"responses": [_ok(r, f"S{r}") for r in range(1, 26)]}
        return WordPressApiError("Test Site could not be reached.")

    api = _Site({("POST", "batch/v1"): batch})
    stamps, stopped = site_fixes.send_updates(api, changes)
    assert stamps[:25] == [f"S{i}" for i in range(1, 26)]
    assert stamps[25:] == ["", ""]
    assert stopped == "Test Site could not be reached."


def test_send_updates_with_no_trouble_says_nothing_stopped() -> None:
    api = _Site({("POST", "batch/v1"): {"responses": [_ok(1, "S")]}})
    assert site_fixes.send_updates(api, [("page", 1, "x")]) == (["S"], "")
    assert site_fixes.send_updates(api, []) == ([], "")


# --------------------------------------------------------------------------- #
# Found alongside: merge_terms deleted the source even when posts did not move


def test_merge_terms_keeps_the_source_when_a_post_did_not_move(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    deleted: list[int] = []
    monkeypatch.setattr(site, "taxonomy_field", lambda taxonomy, api=None: "categories")
    monkeypatch.setattr(site, "delete_term", lambda api, tax, tid: deleted.append(tid))
    api = _Site({
        ("GET", "wp/v2/posts"): [{"id": 1, "categories": [5]}, {"id": 2, "categories": [5]}],
        ("POST", "batch/v1"): {"responses": [{"status": 200}, None]},
    })
    with pytest.raises(WordPressApiError, match="1 of 2 posts"):
        site.merge_terms(api, "category", 5, 9)
    assert deleted == []
