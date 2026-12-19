"""View > Show exercises the same commands as the Workbench with a fake site."""

from collections import namedtuple
from unittest.mock import MagicMock, Mock

from quill.core.github.issue_tree import IssueNode, Page
from quill.core.github.workbench_view_menu import SHOW_SUB
from quill.ui.github_workbench_view import GitHubWorkbenchViewMixin


def test_view_show_loads_only_the_opened_level_and_ignores_a_late_answer(tmp_path, monkeypatch):
    monkeypatch.setattr("quill.core.github.issue_tree_cache.machine_local_dir", lambda: tmp_path)
    root = IssueNode(
        1,
        "Root",
        "open",
        "https://github.com/org/repo/issues/1",
        False,
        node_id="r",
        repo="org/repo",
        total=1,
    )
    child = IssueNode(
        2,
        "Child",
        "open",
        "https://github.com/org/repo/issues/2",
        False,
        node_id="c",
        repo="org/repo",
    )
    commands = {row.command_id for row in SHOW_SUB.rows if row}
    assert {"github.workbench.as_tree", "github.workbench.as_list"} <= commands
    jobs = []
    frame = Mock()
    frame._generation = 1
    frame.rows = [root]
    frame.rows_view.rows = []
    frame.current = namedtuple("View", "instance key")(instance="org/repo", key="issues")
    frame._wx.CallAfter = lambda fn: fn()

    def submit(name, work, done, fail):
        if name in ("Remember issue view", "Keep issue plan"):
            done(work())
        else:
            jobs.append((work, done))

    frame._run_background = submit
    frame.filter.GetValue.return_value = ""
    frame.selected_row.side_effect = lambda: frame.rows[0]
    provider = GitHubWorkbenchViewMixin()
    provider._view = {"group": "none"}
    provider.frame = frame
    provider.items = object()
    provider.plan_reader = lambda token, repo, rows: rows
    provider.plan_children = lambda token, row, cursor: Page((child,))
    provider.issue_list_shown = lambda: True
    assert provider.run_view("github.workbench.as_tree")
    work, done = jobs.pop()
    done(work())
    assert not jobs
    state = provider.issue_browser
    state.expand(root)
    work, done = jobs.pop()
    state.collapse(root)
    done(work())
    assert frame.rows == [root]
    state.expand(root)
    work, done = jobs.pop()
    done(work())
    assert [row.number for row in frame.rows] == [1, 2]
    assert frame.rows[1].depth == 1
    assert provider.run_view("github.workbench.as_list")
    frame.use_tree_rows.assert_called_with(False)


def test_level_load_never_replaces_or_reselects_the_parent():
    from quill.ui.github_issue_tree_patch import patch
    from quill.ui.workbench_tree_view import TreeRowView

    root = IssueNode(1, "Root", "open", "url", False, node_id="r", total=1)
    child = IssueNode(2, "Child", "open", "child", False, node_id="c", depth=1, ancestors=root.path)
    control = Mock()
    control.GetItemData.return_value = 0
    view = TreeRowView(control)
    view.set_rows([root], [["Root"]])
    item = view.items[0]
    control.reset_mock()
    assert patch(view, [root, child], [["Root"], ["Child"]], 0)
    assert view.items[0] is item
    control.DeleteAllItems.assert_not_called()
    control.SelectItem.assert_not_called()
    control.SetItemText.assert_not_called()
    assert patch(view, [root], [["Root"]], 0)
    control.Delete.assert_called_once()
    control.SelectItem.assert_not_called()


def test_export_list_includes_visible_levels(tmp_path, monkeypatch):
    import csv

    from quill.ui import github_workbench_export_list as export

    bench = MagicMock()
    frame = bench.frame
    frame.rows = [
        IssueNode(1, "Parent", "open", "one", False),
        IssueNode(2, "Child", "open", "two", False, depth=1),
    ]
    frame.node.return_value.loader = "issues"
    frame.node.return_value.columns = ("title",)
    bench.columns.return_value = ("title",)
    bench.cells.side_effect = lambda row, columns: [row.title]
    path = tmp_path / "issues.csv"
    wx = frame._wx
    wx.FD_SAVE, wx.FD_OVERWRITE_PROMPT, wx.ID_OK = 1, 2, 3
    wx.FileDialog.return_value.__enter__.return_value.GetPath.return_value = str(path)
    monkeypatch.setattr(export, "show_modal_dialog", lambda *_: 3)
    export.export_list(bench)
    with path.open(encoding="utf-8-sig") as stream:
        assert list(csv.reader(stream)) == [["Level", "Title"], ["1", "Parent"], ["2", "Child"]]


def test_retry_after_second_page_failure_retains_the_cursor():
    from quill.core.github.issue_tree import IssueTree
    from quill.ui.github_workbench_issue_tree import Browser

    root = IssueNode(1, "Root", "open", "one", False, node_id="r", total=2)
    child = IssueNode(2, "Child", "open", "two", False, node_id="c")
    model = IssueTree([root])
    model.finish(model.begin(root), Page((child,), "next"))
    model.fail(model.begin(root), append=True)
    state = Mock(model=model)
    state.frame.rows = model.visible()
    Browser.activate(state, state.frame.rows[-1])
    state.expand.assert_called_once_with(root, append=True)


def test_context_commands_cannot_bypass_the_read_only_browser():
    from types import SimpleNamespace

    from quill.ui.workbench_frame_commands import WorkbenchCommandsMixin

    row = IssueNode(3, "Child", "open", "url", False, repo="o/r", node_id="child")
    state = SimpleNamespace(model=True, current=lambda: True, ref=SimpleNamespace(instance="o/r"))
    frame = SimpleNamespace(
        provider=SimpleNamespace(issue_browser=state, go_nodes={}, run_action=Mock()),
        selected_row=lambda: row,
        _say=Mock(),
        issue_context=lambda: None,
    )
    command = "github.workbench.close_reopen"
    reason = WorkbenchCommandsMixin.reason(frame, command)
    assert "repository list" in reason
    assert not WorkbenchCommandsMixin.can_run(frame, command)
    WorkbenchCommandsMixin.run(frame, command)
    frame._say.assert_called_once_with(reason)
    frame.provider.run_action.assert_not_called()
