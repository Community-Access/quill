"""Slice H (BN): GitHub Pages and your personal lists across the repositories of a set.

Against a stateful fake of the Workbench's GitHubApi: nothing reaches GitHub, and every
write is read back the way the real run proves it.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.github.across_by_name import survey
from quill.core.github.across_pages_lists import (
    apply_lists,
    apply_pages,
    plan_lists_same,
    plan_pages_add,
    plan_pages_same,
)
from quill.core.github.across_scope_matrix import classify, matrix
from quill.core.github.rest_transport import GitHubRestError

SET = ["o/a", "o/b", "o/c", "o/d"]


def _site(build: str = "legacy", branch: str = "main", path: str = "/", https: bool = True) -> Any:
    site: dict[str, Any] = {"build_type": build, "https_enforced": https, "status": "built"}
    if build == "legacy":
        site["source"] = {"branch": branch, "path": path}
    return site


class FakeApi:
    """Pages sites, your stars and your subscriptions, by repository."""

    def __init__(self) -> None:
        self.sites: dict[str, Any] = {
            "o/a": _site(),
            "o/b": _site(path="/docs", https=False),
            "o/c": None,
            "o/d": _site("workflow", https=False),
        }
        self.stars = {"o/a"}
        self.subs: dict[str, dict[str, Any]] = {"o/b": {"subscribed": True}}
        self.sent: list[tuple[str, str, Any]] = []

    def _missing(self, path: str) -> GitHubRestError:
        return GitHubRestError(f"404 {path}", status=404)

    def rest(self, method: str, path: str, *, body: Any = None, query: Any = None) -> Any:
        parts = path.strip("/").split("/")
        if method != "GET":
            self.sent.append((method, path, body))
        if parts[0] == "user":  # /user/starred/o/a
            repo = "/".join(parts[2:])
            if method == "PUT":
                self.stars.add(repo)
            elif method == "DELETE":
                self.stars.discard(repo)
            elif repo not in self.stars:
                raise self._missing(path)
            return SimpleNamespace(status=204 if method == "GET" else 200, data={}, headers={})
        repo = "/".join(parts[1:3])
        tail = parts[3] if len(parts) > 3 else ""
        if tail == "":
            return SimpleNamespace(
                status=200, data={"permissions": {"admin": True, "push": True}}, headers={}
            )
        if tail == "subscription":
            if method == "PUT":
                self.subs[repo] = dict(body)
            elif method == "DELETE":
                self.subs.pop(repo, None)
            elif repo not in self.subs:
                raise self._missing(path)
            return SimpleNamespace(status=200, data=self.subs.get(repo, {}), headers={})
        assert tail == "pages", path
        if method == "GET":
            if self.sites[repo] is None:
                raise self._missing(path)
            return SimpleNamespace(status=200, data=self.sites[repo], headers={})
        site = self.sites[repo] = self.sites[repo] or {"status": "building"}
        if method == "POST":
            self.sites[repo] = {**body, "https_enforced": False, "status": "building"}
        elif method == "PUT":
            site.update(body)
        return SimpleNamespace(status=200, data=self.sites[repo], headers={})


def _row(found: Any, name: str) -> Any:
    row = found.row(name)
    assert row is not None, name
    return row


# -- Pages by Name ----------------------------------------------------------------------------


def test_pages_rows_count_each_value_and_name_the_repositories_with_no_site() -> None:
    found = survey(FakeApi(), "pages", SET)
    https = _row(found, "Enforce HTTPS")
    assert https.sentence() == "Enforce HTTPS: off in 2, on in 1, no Pages site in 1"
    assert https.missing == ("o/c",)
    build = _row(found, "Build")
    assert {c.repository: c.prop("value") for c in build.copies} == {
        "o/a": "from a branch",
        "o/b": "from a branch",
        "o/d": "by a workflow",
    }
    # A workflow-built site has no branch; it says so rather than leaving a hole.
    assert found.has("o/d", "Branch and folder").prop("value").startswith("none")
    assert "No Pages Site In: o/c" in https.detail()


def test_a_repository_that_refuses_is_unread_not_missing() -> None:
    api = FakeApi()
    real = api.rest

    def refuse(method: str, path: str, **kw: Any) -> Any:
        if path.endswith("o/b/pages") and method == "GET":
            raise GitHubRestError("403 forbidden", status=403)
        return real(method, path, **kw)

    api.rest = refuse  # type: ignore[method-assign]
    found = survey(api, "pages", SET)
    assert [repo for repo, _why in found.unread] == ["o/b"]
    assert "o/b" not in _row(found, "Build").missing


def test_make_the_same_https_sets_each_site_reads_it_back_and_can_be_undone() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    plan = plan_pages_same(found, _row(found, "Enforce HTTPS"), (("value", "on"),))
    assert [s.repository for s in plan.runnable] == ["o/b", "o/d"]
    results = apply_pages(api, plan)
    assert [r.ok for r in results] == [True, True, True]  # a is already on: a result, no write
    assert [(m, p, b) for m, p, b in api.sent] == [
        ("PUT", "/repos/o/b/pages", {"https_enforced": True}),
        ("PUT", "/repos/o/d/pages", {"https_enforced": True}),
    ]
    log = results[1].log
    assert log is not None and log.kind == "repository" and log.can_undo and log.confirmed
    assert log.changes == (("pages_https", "Enforce HTTPS", False, True),)


def test_make_the_same_build_and_branch_use_the_pages_sheets_encoding() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    plan = plan_pages_same(found, _row(found, "Branch and folder"), (("value", "main /"),))
    # o/d is built by a workflow, which ignores a branch: refused, with the reason.
    blocked = {s.repository: s.blocked for s in plan.steps if s.blocked}
    assert list(blocked) == ["o/d"] and "workflow" in blocked["o/d"]
    apply_pages(api, plan)
    assert api.sent == [("PUT", "/repos/o/b/pages", {"source": {"branch": "main", "path": "/"}})]
    build = plan_pages_same(found, _row(found, "Build"), (("value", "by a workflow"),))
    apply_pages(api, build)
    assert ("PUT", "/repos/o/a/pages", {"build_type": "workflow"}) in api.sent


def test_a_custom_domain_and_the_status_are_never_made_the_same() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    for name in ("Custom domain", "Status"):
        row = _row(found, name)
        winner = (("value", "example.org"),)
        plan = plan_pages_same(found, row, winner)
        assert not plan.runnable
        assert all(s.blocked for s in plan.steps if s.action != "skip")
    assert api.sent == []


def test_a_site_changed_since_you_looked_is_left_alone() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    plan = plan_pages_same(found, _row(found, "Enforce HTTPS"), (("value", "on"),))
    api.sites["o/b"]["https_enforced"] = True  # someone else turned it on meanwhile
    results = {r.repository: r for r in apply_pages(api, plan)}
    assert not results["o/b"].ok and "changed on GitHub" in results["o/b"].said
    assert [p for _m, p, _b in api.sent] == ["/repos/o/d/pages"]


def test_add_to_missing_turns_pages_on_the_way_most_sites_are_built() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    plan = plan_pages_add(found, _row(found, "Build"), ["o/c"])
    assert plan.operation == "Turn on" and [s.repository for s in plan.runnable] == ["o/c"]
    assert "from main" in plan.steps[0].after
    (result,) = apply_pages(api, plan)
    assert result.ok
    assert api.sent == [
        (
            "POST",
            "/repos/o/c/pages",
            {"build_type": "legacy", "source": {"branch": "main", "path": "/"}},
        )
    ]


def test_add_to_missing_will_not_turn_on_a_site_that_appeared_meanwhile() -> None:
    api = FakeApi()
    found = survey(api, "pages", SET)
    plan = plan_pages_add(found, _row(found, "Build"), ["o/c"])
    api.sites["o/c"] = _site()
    (result,) = apply_pages(api, plan)
    assert not result.ok and api.sent == []


def test_add_to_missing_with_no_site_to_copy_says_so() -> None:
    api = FakeApi()
    api.sites = {repo: None for repo in SET}
    found = survey(api, "pages", SET)
    assert found.rows == ()  # nothing to turn on from: no row to act on
    api.sites["o/a"] = _site("workflow")
    found = survey(api, "pages", SET)
    plan = plan_pages_add(found, _row(found, "Build"), ["o/c"])
    assert plan.steps[0].after == "by a workflow"


# -- Your Lists by Name -----------------------------------------------------------------------


def test_your_lists_say_what_you_starred_and_how_you_watch() -> None:
    found = survey(FakeApi(), "lists", SET)
    assert _row(found, "Starred").sentence() == "Starred: not starred in 3, starred in 1"
    assert _row(found, "Watch level").sentence() == "Watch level: not watching in 3, watching in 1"


def test_make_the_same_stars_every_repository_and_the_preview_says_it_is_public() -> None:
    api = FakeApi()
    found = survey(api, "lists", SET)
    plan = plan_lists_same(found, _row(found, "Starred"), (("value", "starred"),))
    assert "public" in plan.preview()
    results = apply_lists(api, plan)
    assert all(r.ok for r in results) and api.stars == set(SET)
    assert [m for m, _p, _b in api.sent] == ["PUT"] * 3
    log = next(r.log for r in results if r.log is not None)
    assert log.can_undo and log.changes == (("starred", "Starred", False, True),)


def test_make_the_same_unstars_and_sets_watch_levels() -> None:
    api = FakeApi()
    found = survey(api, "lists", SET)
    apply_lists(api, plan_lists_same(found, _row(found, "Starred"), (("value", "not starred"),)))
    assert api.stars == set() and api.sent == [("DELETE", "/user/starred/o/a", None)]
    api.sent.clear()
    watch = _row(found, "Watch level")
    apply_lists(api, plan_lists_same(found, watch, (("value", "ignoring"),)))
    assert api.subs["o/a"] == {"ignored": True} and api.subs["o/b"] == {"ignored": True}
    found = survey(api, "lists", SET)
    results = apply_lists(
        api, plan_lists_same(found, _row(found, "Watch level"), (("value", "not watching"),))
    )
    assert api.subs == {} and all(r.ok for r in results)
    assert results[0].log is not None and not results[0].log.can_undo  # no sheet reverses a watch


def test_a_list_entry_changed_since_you_looked_is_left_alone() -> None:
    api = FakeApi()
    found = survey(api, "lists", SET)
    plan = plan_lists_same(found, _row(found, "Starred"), (("value", "starred"),))
    api.stars.add("o/b")
    results = {r.repository: r for r in apply_lists(api, plan)}
    assert not results["o/b"].ok and "changed on GitHub" in results["o/b"].said
    assert results["o/c"].ok


# -- The matrix ---------------------------------------------------------------------------------


def test_the_matrix_offers_pages_and_your_lists_across_every_scope() -> None:
    cells = matrix()
    for scope in ("repository_set", "filter_set", "organization", "own_repositories"):
        for kind, op, verb in (
            ("pages", "make_same", "across_make_same"),
            ("pages", "copy_missing", "across_add_missing"),
            ("personal_lists", "make_same", "across_make_same"),
            ("personal_lists", "list", "across_variants"),
        ):
            cell = cells[("by_name", kind, scope, op)]
            assert cell.supported and cell.verb == verb, (kind, scope, op)
    assert not classify("by_name", "pages", "repository_set", "delete").supported


def test_favorites_are_this_computers_list_and_github_is_never_told() -> None:
    from quill.core.github.tracked_accounts import TrackedAccounts

    class Store:
        favorite_repositories = ["o/a"]
        is_favorite_repository = TrackedAccounts.is_favorite_repository
        set_favorite_repository = TrackedAccounts.set_favorite_repository

        def save(self) -> None:
            pass

    store = Store()
    api = FakeApi()
    local = {"favorites": {"o/a"}}
    found = survey(api, "lists", SET, local=local)
    row = _row(found, "Favorite")
    assert row.sentence() == "Favorite: not a favorite in 3, a favorite in 1"
    plan = plan_lists_same(found, row, (("value", "a favorite"),))
    assert "GitHub is not told" in plan.preview()
    results = apply_lists(api, plan, store)
    assert all(r.ok for r in results)
    assert sorted(store.favorite_repositories) == sorted(SET)
    assert api.sent == []  # nothing went to GitHub
    # Without a store (no local list passed) the row is simply absent.
    assert survey(api, "lists", SET).row("Favorite") is None
