"""Exercise the actual focus and activation handlers with synthetic widgets."""

from unittest.mock import MagicMock, Mock, patch

import pytest

from quill.ui import info_pages, searchable_picker


def test_visit_and_copy_follow_the_active_list():
    wx = MagicMock()
    left, right, visit, copy = Mock(), Mock(), Mock(), Mock()
    for row, text in [(left, "old"), (right, "current")]:
        row.GetFirstSelected.return_value = 0
        row.GetItem.return_value.GetText.return_value = text
    info_pages._bind_link_buttons(wx, visit, copy, left, right)
    wx.Window.FindFocus.return_value = right
    with patch("webbrowser.open") as launch:
        visit.Bind.call_args.args[1](Mock())
        launch.assert_called_once_with("current")
    copy.Bind.call_args.args[1](Mock())
    wx.TextDataObject.assert_called_once_with("current")


@pytest.mark.parametrize("cancel", [True, False])
def test_enter_on_cancel_does_not_choose_a_result(monkeypatch, cancel):
    wx = MagicMock()
    wx.ID_CANCEL, wx.ID_OK, wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER = 2, 1, 13, 370
    wx.NOT_FOUND = -1
    dialog = wx.Dialog.return_value.__enter__.return_value
    search = wx.SearchCtrl.return_value
    search.GetValue.return_value = ""
    results = wx.ListBox.return_value
    results.GetSelection.return_value = 0
    results.GetCount.return_value = 1
    button = Mock()
    button.GetId.return_value = wx.ID_CANCEL
    wx.Window.FindFocus.return_value = button if cancel else search
    for key in ("apply_modal_ids", "dip_size", "set_accessible_name"):
        monkeypatch.setattr(searchable_picker, key, Mock())

    def show(window, label):
        event = Mock()
        event.GetKeyCode.return_value = 13
        dialog.Bind.call_args.args[1](event)
        return dialog.EndModal.call_args.args[0]

    answer = searchable_picker.choose_searchable_option(
        wx,
        None,
        show,
        {},
        title="Choose",
        prompt="Search",
        dialog_label="List",
        initial_choices=["first"],
        search_callback=lambda _: ["first"],
    )
    assert answer == (None if cancel else "first")
