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
