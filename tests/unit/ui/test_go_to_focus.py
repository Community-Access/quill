"""Exercise the modal Go To entry point and the bound kind-change handler."""

from unittest.mock import MagicMock, Mock

import pytest

from quill.ui import go_to_dialog as go


@pytest.mark.parametrize("initial,accept", [(None, True), ("Heading", False), ("Bookmark", True)])
def test_arrows_update_details_without_moving_focus(monkeypatch, initial, accept):
    wx = MagicMock()
    group = Mock()
    group.GetSelection.return_value = 0
    group.SetSelection.side_effect = lambda i: setattr(group.GetSelection, "return_value", i)
    monkeypatch.setattr(go, "wx", wx)
    monkeypatch.setattr(go, "GroupedRadioBox", Mock(return_value=group))
    for name in ("dip_size", "apply_modal_ids", "set_accessible_name", "apply_listbox_activation"):
        monkeypatch.setattr(go, name, Mock())
    field, places = wx.TextCtrl.return_value, wx.ListBox.return_value
    places.GetSelection.return_value = 0

    def show(dialog, _title):
        assert field.SetFocus.call_count == int(initial is None)
        assert places.SetFocus.call_count == int(initial == "Heading")
        assert group.Bind.call_args.args[0] == wx.EVT_RADIOBOX
        field.SetFocus.reset_mock()
        places.SetFocus.reset_mock()
        for kind in (1, 2, 1, 0, 1):
            group.SetSelection(kind)
            group.Bind.call_args.args[1](None)
            field.Enable.assert_called_with(kind == 0)
            places.Enable.assert_called_with(kind != 0)
            places.Set.assert_called_with(["First"] if kind == 1 else [])
        field.SetFocus.assert_not_called()
        places.SetFocus.assert_not_called()
        return wx.ID_OK if accept else wx.ID_CANCEL

    monkeypatch.setattr(go, "show_modal_dialog", show)
    result = go.ask_go_to(
        None,
        line=2,
        last_line=10,
        kinds={"Heading": [go.GoToTarget("First", 8)], "Bookmark": []},
        initial_kind=initial,
    )
    assert result == (go.GoToResult(position=8) if accept else None)
