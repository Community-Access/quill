"""Exercise Application Status without a real provider or timer."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

from quill.ui import status_dialog as status


def _dialog():
    dlg = status.HelpStatusDialog.__new__(status.HelpStatusDialog)
    dlg._wx = NS(LIST_NEXT_ALL=0, LIST_STATE_FOCUSED=1, LIST_STATE_SELECTED=2, VERTICAL=4)
    dlg.dialog = Mock()
    dlg.dialog.IsBeingDeleted.return_value = False
    dlg.dialog.IsShown.return_value = True
    for name in ("_status_list", "_tasks_list", "_features_list"):
        ctrl = Mock()
        ctrl.GetNextItem.return_value = -1
        ctrl.GetItemCount.return_value = 0
        setattr(dlg, name, ctrl)
    dlg._actions_ctrl = Mock()
    dlg._actions_ctrl.GetValue.return_value = "- First"
    return dlg


def test_refresh_preserves_actions_and_tracks_task_when_another_arrives():
    dlg = _dialog()
    task = ("Read", "Running", "50%", "10:00", "")
    data = {"actions": ["First"], "task_rows": [task]}
    dlg.refresh(data)
    ctrl = dlg._tasks_list
    ctrl.GetNextItem.return_value = 0
    ctrl.GetItemCount.return_value = 2
    ctrl.reset_mock()
    dlg.refresh(data)
    ctrl.DeleteAllItems.assert_not_called()
    dlg._actions_ctrl.ChangeValue.assert_not_called()
    dlg.refresh({**data, "task_rows": [("Read", "Running", "", "11:00", ""), task]})
    ctrl.SetItemState.assert_called_once_with(1, 3, 3)


def test_hiding_invalidates_pending_status_and_stops_timer(monkeypatch):
    dlg = _dialog()
    stopped = Mock()
    dlg.set_hide_callback(stopped)
    requests = []

    def submit(work, done, **options):
        requests.append((work, done, options))

    monkeypatch.setattr(status, "run_off_thread", submit)
    dlg.refresh = Mock()
    data = {
        "whisper_settings": ("local_first", "local_whisper", "recommended", "whisper-base"),
        "status_rows": [],
    }
    dlg.update_live(data, Mock())
    dlg.update_live(data, Mock())
    assert len(requests) == 1
    dlg._hide()
    stopped.assert_called_once_with()
    dlg.dialog.Hide.assert_called_once_with()
    assert not requests[0][2]["current"]()
    dlg.dialog.IsShown.return_value = False
    dlg.update_live(data, Mock())
    assert len(requests) == 1
    dlg.dialog.IsShown.return_value = True
    dlg.update_live(data, Mock())
    assert len(requests) == 2
    assert not requests[0][2]["current"]()
    requests[1][1]([("QUILL Whisperer", "Provider", "Example")])
    assert ("QUILL Whisperer", "Provider", "Example") in dlg.refresh.call_args.args[0][
        "status_rows"
    ]


def test_changed_actions_preserve_selection_and_scroll_position():
    dlg = _dialog()
    actions = dlg._actions_ctrl
    actions.GetSelection.return_value = (2, 5)
    actions.GetLastPosition.return_value = 16
    actions.GetScrollPos.side_effect = [3, 0]
    dlg.refresh({"actions": ["First", "Second"]})
    actions.SetSelection.assert_called_once_with(2, 5)
    actions.ScrollLines.assert_called_once_with(3)


def test_refresh_updates_changed_values_without_clearing_selection():
    dlg = _dialog()
    dlg._actions_ctrl.GetValue.return_value = ""
    dlg.refresh({"status_rows": [("Overview", "Running", "3")]})
    ctrl = dlg._status_list
    ctrl.reset_mock()
    dlg.refresh({"status_rows": [("Overview", "Running", "4")]})
    ctrl.SetItem.assert_called_once_with(0, 2, "4")
    ctrl.DeleteAllItems.assert_not_called()
