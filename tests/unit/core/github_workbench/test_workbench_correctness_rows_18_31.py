"""#4689 rows 18-31: Workbench reads that claimed more than they knew.

Each test fails on the code before its fix. Everything runs against fakes;
nothing reaches GitHub.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.github.org_people import member_rows


class PagedApi:
    """``rest`` answers ``(method, path)`` from a table; a list is served page by page."""

    def __init__(self, answers: dict[str, Any]) -> None:
        self.answers = answers
        self.calls: list[tuple[str, str, dict[str, str]]] = []

    def rest(self, method: str, path: str, *, query: Any = None, body: Any = None) -> Any:
        query = dict(query or {})
        self.calls.append((method, path, query))
        key = path + "".join(
            f"|{k}={v}" for k, v in sorted(query.items()) if k not in ("page", "per_page")
        )
        answer = self.answers.get(key, self.answers.get(path))
        if callable(answer):
            answer = answer(query)
        if isinstance(answer, list) and "per_page" in query:
            size, page = int(query["per_page"]), int(query.get("page", "1"))
            answer = answer[(page - 1) * size : page * size]
        return SimpleNamespace(status=200, data=answer, headers={})


def _people(names: list[str]) -> list[dict[str, str]]:
    return [{"login": n} for n in names]


# -- row 26 ------------------------------------------------------------------------


def test_org_members_past_the_first_page_of_two_factor_off_are_not_called_on() -> None:
    members = [f"m{i:04}" for i in range(250)]
    api = PagedApi({
        "/orgs/o/members": _people(members),
        "/orgs/o/members|role=admin": _people(["m0000"]),
        "/orgs/o/members|filter=2fa_disabled": _people(members[:150]),
    })
    warnings: list[str] = []
    rows = {row.key.split(":", 1)[1]: row.label for row in member_rows(api, "o", warnings)}
    assert len(rows) == 250
    assert rows["m0120"].endswith("two-factor off.")  # on the second page of the off list
    assert rows["m0200"].endswith("two-factor on.")


def test_org_two_factor_is_not_known_when_the_off_list_is_cut() -> None:
    members = [f"m{i:04}" for i in range(1100)]
    api = PagedApi({
        "/orgs/o/members": _people(members[:5]),
        "/orgs/o/members|role=admin": [],
        "/orgs/o/members|filter=2fa_disabled": _people(members),
    })
    warnings: list[str] = []
    labels = [row.label for row in member_rows(api, "o", warnings)]
    assert labels[0].endswith("two-factor off.")
    api.answers["/orgs/o/members"] = _people(["zed"])
    labels = [row.label for row in member_rows(api, "o", warnings)]
    assert labels == ["zed, member, two-factor not known."]
    assert any("not known" in w for w in warnings)


# -- row 29 ------------------------------------------------------------------------


class PagedGraphql:
    """``graphql`` serves *nodes* under *connection*, *size* at a time, by cursor."""

    def __init__(self, connection: str, nodes: list[dict[str, Any]], size: int) -> None:
        self.connection, self.nodes, self.size = connection, nodes, size
        self.calls: list[dict[str, Any]] = []

    def graphql(self, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        self.calls.append(variables)
        start = int(variables.get("after") or variables.get("a") or 0)
        chunk = self.nodes[start : start + self.size]
        more = start + self.size < len(self.nodes)
        page = {
            "nodes": chunk,
            "pageInfo": {"hasNextPage": more, "endCursor": str(start + self.size)},
        }
        if self.connection == "comments":
            return {"repository": {"discussion": {"comments": page}}}
        return {"node": {self.connection: page}}


def test_project_item_picker_reaches_past_the_first_hundred() -> None:
    from quill.core.github import quick_table_projects as projects

    nodes = [
        {"id": f"I{i}", "isArchived": False, "content": {"title": f"t{i}", "number": i}}
        for i in range(250)
    ]
    api = PagedGraphql("items", nodes, 100)
    picked = projects._items(api, {"key": "P"})
    assert len(picked) == 250 and picked[-1] == ("#249 t249", "I249")
    assert len(api.calls) == 3


def test_discussion_comment_picker_reaches_past_the_first_fifty() -> None:
    from quill.core.github import quick_table_discuss as discuss

    nodes = [
        {"id": f"C{i}", "body": f"b{i}", "viewerCanUpdate": True, "author": {"login": "me"}}
        for i in range(120)
    ]
    api = PagedGraphql("comments", nodes, 50)
    picked = discuss._comments(api, {"repo": "o/r", "key": "3"})
    assert len(picked) == 120 and picked[-1][1] == "C119"
