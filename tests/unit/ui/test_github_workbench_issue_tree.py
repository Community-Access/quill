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


def test_browser_exposes_real_selection_to_menu_and_refuses_unready_writes():
    from types import SimpleNamespace

    from quill.core.github.issue_tree import IssueTree
    from quill.core.github.permissions import AccessLevel
    from quill.ui.github_workbench_context import decision, intercept
    from quill.ui.github_workbench_hierarchy_commands import selected_context

    root = IssueNode(1, "Root", "open", "one", False, node_id="r", repo="o/r", total=2, done=1)
    child = IssueNode(
        2, "Child", "open", "two", False, node_id="c", repo="o/r", permission="triage"
    )
    model = IssueTree([root])
    model.finish(model.begin(root), Page((child,)))
    state = SimpleNamespace(model=model, current=lambda: True, token="fixture", repo="o/r")
    provider = SimpleNamespace(issue_browser=state, access_level=lambda: AccessLevel.FULL)
    frame = SimpleNamespace(provider=provider, rows=model.visible(), _say=Mock())
    frame.selected_row = lambda: frame.rows[1]
    frame.issue_context = lambda: selected_context(frame)
    assert frame.issue_context().parent_number == 1
    assert not decision(frame, "github.workbench.move_sub_issue").enabled
    assert intercept(frame, "github.workbench.delete_issue")
    frame._say.assert_called_once()
    frame.selected_row = lambda: frame.rows[0]
    assert frame.issue_context().children_open == 1
    state.current = lambda: False
    assert frame.issue_context() is None


def test_sibling_command_rechecks_and_undoes_by_identity(monkeypatch):
    from types import SimpleNamespace

    from quill.core.github.issue_tree import IssueTree
    from quill.core.github.permissions import AccessLevel
    from quill.ui import github_workbench_hierarchy_commands as commands
    from quill.ui.github_workbench_context import intercept
    from quill.ui.github_workbench_hierarchy_commands import selected_context

    def node(n, **kw):
        return IssueNode(
            n,
            str(n),
            "open",
            str(n),
            False,
            node_id=str(n),
            database_id=n,
            repo="o/r",
            permission="triage",
            **kw,
        )

    parent = node(1, total=2)
    a, b = node(2, parent_id="1"), node(3, parent_id="1")
    model = IssueTree([parent])
    model.finish(model.begin(parent), Page((a, b)))
    state = SimpleNamespace(
        model=model, current=lambda: True, token="fixture", repo="o/r", cache=Mock()
    )
    provider = SimpleNamespace(
        issue_browser=state,
        access_level=lambda: AccessLevel.FULL,
        _confirm=Mock(return_value=True),
        refused=lambda _: False,
    )
    frame = SimpleNamespace(provider=provider, rows=model.visible(), _say=Mock())
    state.frame = frame
    state.provider = provider
    frame.selected_row = lambda: next(r for r in frame.rows if r.number == 3)
    frame.issue_context = lambda: selected_context(frame)

    def paint(focus):
        frame.rows = model.visible()
        assert focus == frame.selected_row().path

    state.paint = paint

    def submit(name, work, done, fail):
        done(work())

    frame._run_background = submit
    pages = [Page((a, b)), Page((b, a)), Page((b, a)), Page((a, b))]
    read = Mock(side_effect=pages)
    order = Mock()
    monkeypatch.setattr(commands, "read_level", read)
    monkeypatch.setattr(commands, "reorder_level", order)
    assert intercept(frame, "github.workbench.move_sub_issue")
    assert [r.number for r in frame.rows] == [1, 3, 2]
    assert intercept(frame, "github.workbench.undo_change")
    assert [r.number for r in frame.rows] == [1, 2, 3]
    assert order.call_count == 2
    assert read.call_count == 4


def test_expand_subtree_in_batches_then_copy_visible_outline():
    from types import SimpleNamespace

    from quill.core.github.issue_tree import IssueTree
    from quill.ui.github_workbench_outline import run_outline

    parent = IssueNode(
        1, "Parent", "open", "one", False, node_id="1", database_id=1, repo="o/r", total=11
    )

    def node(n):
        return IssueNode(
            n,
            str(n),
            "open",
            str(n),
            False,
            node_id=str(n),
            database_id=n,
            repo="o/r",
            total=1 if n < 13 else 0,
        )

    model = IssueTree([parent])
    sizes = []

    def read(token, rows):
        sizes.append(len(rows))
        return {
            r.node_id: Page(tuple(node(n) for n in range(2, 13)))
            if r.number == 1
            else Page((node(100 + r.number),))
            for r in rows
        }

    frame = SimpleNamespace(
        selected_row=lambda: parent,
        copy_text=Mock(),
        _say=Mock(),
        _run_background=lambda name, work, done, fail: done(work()),
    )
    state = SimpleNamespace(
        current=lambda: True,
        token="fixture",
        model=model,
        frame=frame,
        paint=Mock(),
        provider=SimpleNamespace(plan_levels=read),
        repo="o/r",
    )
    assert run_outline(state, "expand_below")
    assert sizes == [1, 10, 1]
    assert len(model.visible()) == 23
    assert run_outline(state, "copy_outline")
    assert frame.copy_text.call_args.args[0].startswith(
        "- [ ] #1 Parent\n  - [ ] #2 2\n    - [ ] #102 102"
    )
    assert run_outline(state, "collapse_below")
    assert len(model.visible()) == 1


def test_escape_during_outline_ignores_late_batch():
    from types import SimpleNamespace

    from quill.core.github.issue_tree import IssueTree
    from quill.ui.github_workbench_outline import cancel, run_outline

    root = IssueNode(1, "Parent", "open", "one", False, node_id="1", total=1)
    model = IssueTree([root])
    frame = SimpleNamespace(selected_row=lambda: root, _run_background=Mock(), _say=Mock())
    state = SimpleNamespace(
        current=lambda: True,
        token="fixture",
        model=model,
        frame=frame,
        paint=Mock(),
        provider=SimpleNamespace(plan_levels=Mock()),
    )
    assert run_outline(state, "expand_below")
    assert cancel(state)
    frame._run_background.call_args.args[2]({"1": Page(())})
    assert not model.pages and not model.expanded and not model.pending
    frame._say.assert_called_once_with("Expansion stopped.")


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
