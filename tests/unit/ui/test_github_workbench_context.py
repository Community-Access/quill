"""Menu highlighting and dispatch use a fresh permission snapshot."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

from quill.core.github.context_menu import Context, NodeKind
from quill.core.github.permissions import ViewerContext
from quill.ui.github_workbench_context import fill, snapshot
from quill.ui.workbench_frame_commands import WorkbenchCommandsMixin


def test_menu_and_item_mirror_show_reasons_and_dispatch_rechecks():
    ctx = Context(
        NodeKind.ISSUE, repo="one/two", number=1, viewer=ViewerContext(repo_role="triage")
    )
    shown = []

    def menu():
        native = Mock()

        def append(identifier, label, help_text):
            item = Mock()
            shown.append((label, help_text, item))
            return item

        native.Append.side_effect = append
        return native

    frame = SimpleNamespace(
        issue_context=lambda: ctx,
        _wx=SimpleNamespace(Menu=menu, ID_ANY=-1, EVT_MENU=1),
        hear_greyed=Mock(),
        _say=Mock(),
    )
    command = "github.workbench.add_sub_issue"
    assert WorkbenchCommandsMixin.can_run(frame, command)
    ctx = replace(ctx, safe_mode=True)
    for flat in (False, True):
        shown.clear()
        fill(frame, menu(), snapshot(frame), flat=flat)
        _, words, item = next(
            entry for entry in shown if "Add Sub-issue" in entry[0].replace("&", "")
        )
        item.Enable.assert_called_once_with(False)
        assert words.startswith(WorkbenchCommandsMixin.reason(frame, command))
    WorkbenchCommandsMixin.run(frame, command)
    frame._say.assert_called_once_with(WorkbenchCommandsMixin.reason(frame, command))


def test_group_keys_cover_all_rows_without_duplicates():
    from quill.core.github.context_menu import resolve
    from quill.ui.github_workbench_context import access

    for kind in NodeKind:
        keys = {"": set()}
        for entry in resolve(Context(kind, depth=1, children_total=2)).rows:
            group = entry.action.group
            if group not in keys:
                access(group, keys[""])
                keys[group] = set()
            before = len(keys[group])
            access(entry.verdict.label, keys[group])
            assert len(keys[group]) == before + 1, entry.action


def test_close_cancel_preview_and_changed_selection_stop_dispatch():
    from quill.ui.github_workbench_context import intercept

    ctx = Context(
        NodeKind.ISSUE,
        repo="o/r",
        number=3,
        children_open=2,
        children_total=2,
        viewer=ViewerContext(repo_role="admin", viewer={"viewerCanClose": True}),
    )
    provider = Mock()
    frame = SimpleNamespace(issue_context=lambda: ctx, provider=provider, _say=Mock())
    command = "github.workbench.close_reopen"
    for index in (-1, 2, 1):
        provider._choose.return_value = index
        assert intercept(frame, command)
    provider._choose.return_value = 0
    assert not intercept(frame, command)
    frame.issue_context = Mock(side_effect=[ctx, replace(ctx, number=4)])
    assert intercept(frame, command)
    assert "changed" in frame._say.call_args.args[0]
