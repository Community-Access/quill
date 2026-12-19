"""Shared Workbench commands, no live services or developer checkout."""

from types import SimpleNamespace as NS

import pytest


def test_recent_back_forward_and_branching(tmp_path, monkeypatch):
    from quill.ui.github_workbench_place import GitHubWorkbenchPlaceMixin
    from quill.ui.workbench_frame import NodeRef, WorkbenchFrame

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    host = GitHubWorkbenchPlaceMixin()
    host.items = NS(token="fixture")
    host._repositories = ["a/b"]
    host._people = []
    first, second, third = [
        NodeRef("repository", key, "a/b") for key in ("overview", "issues", "pulls")
    ]
    frame = NS(
        current=second, history=[first], forward=[third], _items={first: 1, second: 2, third: 3}
    )
    host.frame = frame
    host.remember_place(([], second))
    frame.history, frame.forward = [], []
    host.recall_place()
    assert frame.history == [first] and frame.forward == [third]
    frame.select = lambda ref, remember: setattr(frame, "current", ref)
    WorkbenchFrame.go_forward(frame)
    assert frame.current == third and frame.history == [first, second]
    WorkbenchFrame.back(frame)
    assert frame.current == second and frame.forward == [third]


def test_saved_view_retains_filter_columns_and_order(tmp_path, monkeypatch):
    from quill.core.github.handoffs import store_view, views

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    settings = {
        "filter": "label:review",
        "columns": ["Title", "State"],
        "order": ["updated", "desc"],
    }
    store_view("fixture", "issues", "Review", settings)
    assert views("fixture", "issues") == {"Review": settings}
    assert not views("other", "issues")
    assert not views("fixture", "releases")


def test_handoff_preserves_line_and_rejects_unknown_destination():
    from quill.core.github.handoffs import handoff

    url = "https://github.com/a/b/blob/main/news.md#L2-L5"
    assert url in handoff("a/b", url, "")
    assert "https://github.dev/a/b/blob/main/news.md#L2-L5" in handoff("a/b", url, "")
    with pytest.raises(ValueError):
        handoff("a/b", "https://example.org/a/b", "")


def test_checkout_lists_names_distance_and_worktrees(tmp_path):
    from quill.core.github.handoffs import checkout

    git = tmp_path / ".git"
    git.mkdir()
    (git / "config").write_text(
        '[remote "origin"]\n url = https://github.com/a/b.git\n[remote "upstream"]\n url = https://github.com/org/b.git\n'
    )

    def run(args, **kwargs):
        assert args[0] == "git" and "fetch" not in args
        data = {
            "status": " M news.md\n",
            "rev-parse": "topic\n",
            "branch": "*\ttopic\n",
            "rev-list": "2\t1\n",
            "worktree": "worktree /fixture\nHEAD abc\nbranch refs/heads/topic\n\n",
        }
        cmd = next(c for c in data if c in args)
        return NS(returncode=0, stdout=data[cmd], stderr="")

    report = " ".join(row.label + " " + row.detail for row in checkout(str(tmp_path), "org/b", run))
    for token in (
        "origin: a/b",
        "upstream: org/b",
        "news.md",
        "topic",
        "/fixture",
        "2 ahead",
        "1 behind",
    ):
        assert token in report


def test_action_finder_dispatches_only_the_chosen_available_command(monkeypatch):
    from quill.core.workbench.menus import MenuRow, MenuSpec
    from quill.ui.github_workbench_actions import GitHubWorkbenchActionsMixin

    calls = []
    frame = NS(_wx=None, frame=None, can_run=lambda key: key == "go", run=calls.append)
    host = GitHubWorkbenchActionsMixin()
    host.frame = frame
    host.menu = (MenuSpec("View", (MenuRow("go", "&Next Page"), MenuRow("no", "&Next Issue"))),)
    host._choose = lambda *args: 1

    def pick(*args, **kwargs):
        assert kwargs["initial_choices"] == ["View, Next Page"]
        search = kwargs["search_callback"]
        assert search("issue") == []
        return search("pag NEXT")[0]

    monkeypatch.setattr("quill.ui.searchable_picker.choose_searchable_option", pick)
    assert host.run_action("github.workbench.navigation_tools", None, None)
    assert calls == ["go"]


def test_open_view_restores_columns_filter_and_sort_from_command(tmp_path, monkeypatch):
    from quill.ui.github_workbench_actions import GitHubWorkbenchActionsMixin
    from quill.ui.workbench_frame import NodeRef

    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    host = GitHubWorkbenchActionsMixin()
    settings = {"workbench:items:issues": ["title", "state"]}
    filters = ["label:review"]
    events = []
    host._view = {"sort": "updated"}
    host.view_choice = host._view.get
    host._saved = lambda: NS(columns=settings)
    host._store = settings.__setitem__
    host._account_key = lambda: "fixture"
    host._say = events.append
    host._ask_text = lambda *args: "Review"
    choices = iter([2, 3, 0])
    host._choose = lambda *args: next(choices)
    ref = NodeRef("repository", "issues", "a/b")
    host.frame = NS(
        current=ref,
        node=lambda _: NS(loader="items:issues"),
        filter=NS(GetValue=lambda: filters[-1], ChangeValue=filters.append),
        _set_columns=lambda _: events.append("columns"),
        reload=lambda report: events.append(report),
    )
    assert host.run_action("github.workbench.navigation_tools", ref, None)
    settings.clear()
    filters.append("")
    host._view["sort"] = ""
    assert host.run_action("github.workbench.navigation_tools", ref, None)
    assert settings["workbench:items:issues"] == ["title", "state"]
    assert host._view["sort"] == "updated" and filters[-1] == "label:review"
    assert events == ["Saved view Review on this computer.", "columns", True]


def test_checkout_loader_requires_matching_remote(tmp_path):
    from quill.ui.github_workbench_loaders import load_local

    rows = load_local(
        None,
        NS(loader="local:checkout"),
        instance="a/b",
        host=NS(_checkout_roots={"a/b": str(tmp_path)}),
    )
    assert "matching folder" in rows[0].detail
