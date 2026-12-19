"""The native issue tree shares list actions and focus semantics."""

from types import SimpleNamespace

import pytest

from quill.core.workbench.list_place import row_identity
from quill.ui.workbench_tree_view import ListRowView, TreeRowView


@pytest.mark.parametrize("kind", [ListRowView, TreeRowView])
def test_native_views_keep_focus_and_identity(wx_session_app, kind):
    import wx

    frame = wx.Frame(None)
    try:
        if kind is ListRowView:
            control = wx.ListCtrl(frame, style=wx.LC_REPORT)
            control.InsertColumn(0, "Title")
            view = kind(control)
        else:
            view = kind.create(frame)
        rows = [SimpleNamespace(number=i + 1) for i in range(5000)]
        cells = [[str(row.number)] for row in rows]
        view.set_rows(rows, cells)
        view.focus_row(row_identity(rows[21]))
        assert view.selected_indices() == [21]
        assert view.selected_row() is rows[21]
        assert view.update_in_place(rows, [["changed"], *cells[1:]])
        assert view.selected_indices() == [21]
        view.set_rows(rows[1:], cells[1:])
        assert view.selected_indices() == [20]
        view.set_rows([], [])
        assert view.selected_row() is None
    finally:
        frame.Destroy()


def test_frame_actions_use_issue_in_the_row_pane(wx_session_app, quill_data_dir, monkeypatch):
    from quill.ui.github_workbench_window import GitHubWorkbenchProvider
    from quill.ui.workbench_frame import NodeRef, WorkbenchFrame
    from tests.unit.ui.test_github_workbench_window import REPO, _go, _inline, _Items

    seen = []
    provider = GitHubWorkbenchProvider(_Items(), REPO, announce=seen.append)
    frame = WorkbenchFrame(provider, announce=seen.append, run_background=_inline)
    try:
        _go(frame, NodeRef("repository", "issues", REPO))
        row = frame.rows[0]
        frame.use_tree_rows(True)
        assert frame.list is frame.rows_view.control
        assert frame.selected_row() is row
        monkeypatch.setattr(frame, "run", seen.append)
        monkeypatch.setattr(frame, "copy_text", seen.append)
        monkeypatch.setattr(frame, "_popup", lambda window, top, more: seen.append(window))
        monkeypatch.setattr(provider, "open_properties", lambda ref, rows: seen.append(rows))
        frame.default_action()
        assert seen[-1] == frame.row_actions(row)[0][0].command_id
        frame.show_row_menu()
        assert seen[-1] is frame.list
        frame.copy_selection()
        assert "Crash on start" in seen[-1]
        frame.say_selection()
        assert "1" in seen[-1]
        frame.show_properties()
        assert seen[-1] == [row]
        frame.use_tree_rows(False)
        assert frame.selected_row() is row
    finally:
        frame.frame.Destroy()


def test_background_change_only_rewrites_the_other_node():
    from unittest.mock import Mock

    native = Mock()
    native.GetSelection.return_value.IsOk.return_value = True
    native.GetItemData.return_value = 0
    view = TreeRowView(native)
    rows = [SimpleNamespace(number=1), SimpleNamespace(number=2)]
    view.set_rows(rows, [["first"], ["second"]])
    native.reset_mock()
    view.set_rows(rows, [["changed"], ["updated"]], ours=False)
    native.SetItemText.assert_called_once_with(view.items[1], "updated")
    native.SelectItem.assert_not_called()
    native.DeleteAllItems.assert_not_called()
    assert view.selected_row() is rows[0]

    native.GetItemData.return_value = 1
    view._leave_row(Mock())
    native.SetItemText.assert_called_with(view.items[0], "changed")
    native.SelectItem.assert_not_called()


def test_title_change_uses_the_issue_identity_not_the_first_cell():
    from unittest.mock import Mock

    view = TreeRowView(Mock())
    rows = [SimpleNamespace(number=3)]
    view.set_rows(rows, [["Before"]])
    view.control.reset_mock()
    assert view.update_in_place(rows, [["After"]])
    view.control.SetItemText.assert_called_once_with(view.items[0], "After")
    view.control.DeleteAllItems.assert_not_called()
    assert not view.update_in_place([SimpleNamespace(number=4)], [["After"]])
