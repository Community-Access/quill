"""Read-only issue browsing with paged synthetic GitHub replies."""

from dataclasses import replace

from quill.core.github.issue_tree import IssueNode, IssueTree, Page
from quill.core.github.issue_tree_cache import PlanCache
from quill.core.github.issue_tree_queries import children, enrich, levels


def node(i, **kw):
    return IssueNode(
        i,
        f"Task {i}",
        "open",
        f"https://github.com/o/r/issues/{i}",
        False,
        node_id=str(i),
        repo="o/r",
        **kw,
    )


def raw(i):
    return {
        "id": str(i),
        "databaseId": i,
        "number": i,
        "title": f"Task {i}",
        "state": "OPEN",
        "url": node(i).url,
        "repository": {"nameWithOwner": "o/r", "viewerPermission": "TRIAGE"},
        "subIssuesSummary": {"total": 2, "completed": 1},
    }


def test_roots_and_filtered_matches_do_not_hide_a_child():
    parent = node(1, total=2, done=1)
    child = node(2, parent_id="1")
    assert parent.label("o/r") == "Task 1 #1, 1 of 2 done"
    assert IssueTree([parent, child]).visible() == [parent]
    assert IssueTree([parent, child], matches=True).visible() == [parent, child]
    assert replace(child, repo="other/repo").label("o/r").startswith("other/repo#2")


def test_stale_answer_and_error_keep_the_rest_of_the_plan():
    root = node(1, total=2)
    tree = IssueTree([root, node(10)])
    first = tree.begin(root)
    tree.collapse(root)
    assert not tree.finish(first, Page((node(2),)))
    second = tree.begin(root)
    assert tree.finish(second, Page((node(2), root)))
    assert tree.visible()[2].leaf_reason
    refresh = tree.begin(root)
    tree.fail(refresh)
    assert tree.visible()[1].number == 2
    assert tree.visible()[-1].number == 10
    assert any(row.placeholder == "error" for row in tree.visible())


def test_pages_keep_true_counts_and_limit_depth_and_size():
    root = node(1, total=214)
    tree = IssueTree([root])
    for start in (2, 102, 202):
        stop = min(start + 100, 216)
        tree.finish(
            tree.begin(root),
            Page(tuple(node(i) for i in range(start, stop)), str(stop) if stop < 216 else ""),
            append=start > 2,
        )
        assert (tree.visible()[-1].placeholder == "more") == (stop < 216)
    assert len(tree.visible()) == 215
    assert len(IssueTree([node(i) for i in range(1, 5002)]).visible()) == 5000
    assert not node(1, total=2, depth=8).has_children


def test_only_one_level_is_read_and_aliases_are_bounded(monkeypatch):
    calls = []
    remaining = 49

    def fake(token, query, variables, **kw):
        calls.append((query, variables))
        if "repository(" in query:
            return {"repository": {"i0": raw(1)}}
        return {
            "rateLimit": {"remaining": remaining},
            "p0": {"subIssues": {"nodes": [raw(2), None], "pageInfo": {"hasNextPage": False}}},
        }

    monkeypatch.setattr("quill.core.github.issue_tree_queries.graphql_data", fake)
    root = enrich("fixture", "o/r", [node(1)])[0]
    assert len(calls) == 1 and root.total == 2
    page = children("fixture", root)
    assert len(calls) == 2 and page.nodes[0].total == 2 and page.nodes[1].leaf_reason
    assert page.remaining == 49
    remaining = 500
    levels("fixture", [node(i) for i in range(1, 12)])
    assert len(calls) == 4 and calls[2][0].count("node(id:") == 10
    remaining = 49
    levels("fixture", [node(i) for i in range(1, 12)])
    assert len(calls) == 5


def test_cache_is_local_account_bound_and_reopens_stale(tmp_path):
    cache = PlanCache("github.com", "first", "o/r", tmp_path)
    cache.put("1", Page((node(2),), "next"))
    assert cache.fresh("1")
    restored = PlanCache("github.com", "first", "o/r", tmp_path)
    assert restored.pages["1"].cursor == "next" and not restored.fresh("1")
    assert not PlanCache("github.com", "second", "o/r", tmp_path).pages
    assert not PlanCache("github.com", "first", "o/other", tmp_path).pages


def test_cache_restores_the_view_but_never_restores_write_authority(tmp_path):
    cache = PlanCache("github.com", "one", "o/r", tmp_path)
    cache.set_place("repository:issues", "tree", ("1", "2"), {("1",)})
    cache.put("1", Page((replace(node(2), permission="admin", can_close=True),)))
    restored = PlanCache("github.com", "one", "o/r", tmp_path)
    assert restored.place("repository:issues") == ("tree", ("1", "2"), {("1",)})
    assert restored.place("repository:pulls") == ("", (), set())
    assert not restored.pages["1"].nodes[0].can_close
    assert not restored.pages["1"].nodes[0].permission


def test_signed_out_expansion_uses_rest_and_marks_other_repositories(monkeypatch):
    from quill.core.github.issue_housekeeping import GitHubIssueHousekeeping, SubIssue

    def read(self, repo, number):
        assert (repo, number) == ("o/r", 1)
        return [SubIssue(2, 3, "Other", "closed", "https://github.com/o/other/issues/3")]

    monkeypatch.setattr(GitHubIssueHousekeeping, "sub_issues", read)
    parent = node(1, anonymous=True)
    page = children(None, parent)
    assert page.nodes[0].repo == "o/other"
    assert page.nodes[0].label("o/r") == "o/other#3 Other, closed"
    tree = IssueTree([parent], open_only=True)
    tree.finish(tree.begin(parent), page)
    assert tree.visible() == [parent]


def test_plan_cache_has_a_schema_and_preserves_a_future_view(tmp_path):
    import json

    from quill.core.github.issue_tree_cache import PlanCache

    cache = PlanCache("github.com", "user", "o/r", tmp_path)
    cache.set_place("issues", "tree", ("root",), set())
    data = json.loads(cache.path.read_text())
    assert data["schema_version"] == 1
    data.pop("schema_version")
    cache.path.write_text(json.dumps(data))
    assert PlanCache("github.com", "user", "o/r", tmp_path).place("issues")[0] == "tree"
    data["schema_version"] = 2
    cache.path.write_text(json.dumps(data))
    newer = PlanCache("github.com", "user", "o/r", tmp_path)
    assert newer.place("issues")[0] == ""
    newer.set_place("issues", "list", (), set())
    assert json.loads(cache.path.read_text()) == data
