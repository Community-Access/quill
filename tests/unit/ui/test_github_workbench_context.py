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


def test_issue_popup_anchors_to_tree_or_list_and_checks_pointer_target(monkeypatch):
    from quill.ui import github_workbench_context as menus
    from quill.ui.workbench_frame_actions import WorkbenchActionsMixin

    control = Mock()
    rect = SimpleNamespace(x=16, y=25, height=18)
    control.GetBoundingRect.return_value = control.GetItemRect.return_value = rect
    item = Mock()
    control.HitTest.return_value = (item, 1)
    control.GetItemData.return_value = 1
    event = Mock()
    event.GetPosition.return_value = (-1, -1)
    view = SimpleNamespace(items=[object(), item], focused_index=lambda: 0, focus_index=Mock())
    native = Mock()
    frame = SimpleNamespace(
        _wx=SimpleNamespace(Menu=lambda: native, DefaultPosition=(-1, -1)),
        list=control,
        rows_view=view,
        issue_context=Mock(),
        selected_row=Mock(),
        hear_greyed=Mock(),
        rows=[object(), object()],
        provider=SimpleNamespace(),
        _say=Mock(),
    )
    monkeypatch.setattr(menus, "snapshot", lambda frame: object())
    monkeypatch.setattr(menus, "fill", Mock())
    WorkbenchActionsMixin.show_row_menu(frame, event)
    control.GetBoundingRect.assert_called_once_with(view.items[0], True)
    control.PopupMenu.assert_called_once_with(native, (16, 43))
    event.GetPosition.return_value = (21, 60)
    view.focus_index.side_effect = lambda i: setattr(view, "focused_index", lambda: i)
    WorkbenchActionsMixin.show_row_menu(frame, event)
    view.focus_index.assert_called_once_with(1)
    control.PopupMenu.assert_called_with(native)
    frame.provider.issue_browser = SimpleNamespace(marks=SimpleNamespace(ids={"another"}))
    WorkbenchActionsMixin.show_row_menu(frame, event)
    assert control.PopupMenu.call_count == 2
    assert "Escape" in frame._say.call_args.args[0]
    del view.items
    event.GetPosition.return_value = (-1, -1)
    WorkbenchActionsMixin.show_row_menu(frame, event)
    control.GetItemRect.assert_called_once_with(1)
    control.PopupMenu.assert_called_with(native, (16, 43))
