"""Exercise the bound commands with a synthetic profile and modal host."""

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from quill.core import paths, problem_log
from quill.ui import dialog_contract, notification_center, problems_dialog


@pytest.fixture
def controls(monkeypatch, tmp_path):
    from quill.ui import accessible_names, spoken_name

    monkeypatch.setattr(accessible_names, "set_accessible_name", MagicMock())
    monkeypatch.setattr(spoken_name, "set_spoken_name", MagicMock())
    wx = MagicMock()
    wx.NOT_FOUND = -1
    wx.YES, wx.NO = 1, 0
    wx.YES_NO, wx.NO_DEFAULT, wx.ICON_QUESTION = 2, 4, 8
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    for module in (notification_center, problems_dialog):
        monkeypatch.setattr(module, "dip_size", lambda *_: (400, 250))
    for module in (dialog_contract, problems_dialog):
        monkeypatch.setattr(module, "apply_listbox_activation", MagicMock())
        monkeypatch.setattr(module, "apply_modal_ids", MagicMock())
    wx.ListBox.return_value.GetCount.return_value = 1
    wx.ListBox.return_value.GetSelection.return_value = 0
    buttons = {}

    def button(*args, label):
        control = MagicMock()
        control.GetHelpText.side_effect = lambda: control.SetHelpText.call_args.args[0]
        buttons[label] = control
        return control

    wx.Button.side_effect = button
    return wx, buttons


@pytest.mark.parametrize("error", [False, True])
def test_notification_dialog_is_disposed_after_each_host_call(controls, tmp_path, error):
    wx, _ = controls
    host = SimpleNamespace(frame=object(), _show_modal_dialog=MagicMock())
    if error:
        host._show_modal_dialog.side_effect = RuntimeError("modal failed")
    for _ in range(3):
        wx.Dialog.return_value = MagicMock()
        if error:
            with pytest.raises(RuntimeError, match="modal failed"):
                notification_center.open_notification_center(host, path=tmp_path / "events.json")
        else:
            notification_center.open_notification_center(host, path=tmp_path / "events.json")
        wx.Dialog.return_value.Destroy.assert_called_once()


@pytest.mark.parametrize("response", ["yes", "no", "dismissed", "changed", "busy"])
def test_select_retry_and_clear_from_recent_problems(controls, tmp_path, monkeypatch, response):
    wx, buttons = controls
    rows = [
        problem_log.Problem(kind=kind, subject="Show", reason="offline")
        for kind in (problem_log.KIND_OTHER, problem_log.KIND_FEED)
    ]
    problem_log.save_problems(tmp_path, rows)
    monkeypatch.setattr(problems_dialog, "_RETRY_HANDLERS", {problem_log.KIND_FEED: lambda _: ""})
    said = []

    def confirm(message, title, style, parent, **kwargs):
        assert style & wx.NO_DEFAULT and parent is wx.Dialog.return_value
        if response == "changed":
            problem_log.save_problems(tmp_path, rows + [rows[0]])
        if response == "busy":
            monkeypatch.setattr(
                problem_log, "write_json_atomic", MagicMock(side_effect=OSError("busy"))
            )
        return {"no": wx.NO, "dismissed": -1}.get(response, wx.YES)

    monkeypatch.setattr(dialog_contract, "show_message_box", confirm)

    def show(dialog, title):
        retry = buttons["&Retry"]
        assert "cannot retry" in retry.GetHelpText()
        box = wx.ListBox.return_value
        box.GetSelection.return_value = 1
        box.Bind.call_args.args[1](None)
        assert "cannot retry" not in retry.GetHelpText()
        buttons["C&lear List"].Bind.call_args.args[1](None)

    host = SimpleNamespace(frame=object(), _show_modal_dialog=show, _announce=said.append)
    problems_dialog.show_recent_problems(host)
    assert len(problem_log.load_problems(tmp_path)) == {"yes": 0, "changed": 3}.get(response, 2)
    assert any(msg.startswith("Cleared ") for msg in said) == (response == "yes")
    wx.Dialog.return_value.Destroy.assert_called_once()
