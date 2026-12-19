"""Keyboard routes and final review outcomes in shared document dialogs."""

from unittest.mock import MagicMock, Mock

import pytest

from quill.ui import go_to_dialog as go
from quill.ui import heading_organizer_dialog as headings
from quill.ui import hygiene_dialog as hygiene


@pytest.mark.parametrize("kind", ["Line", "Bookmark"])
def test_go_to_refuses_bad_target_and_allows_correction(monkeypatch, kind):
    wx = MagicMock()
    group = Mock()
    group.GetSelection.return_value = 0
    group.SetSelection.side_effect = lambda i: setattr(group.GetSelection, "return_value", i)
    monkeypatch.setattr(go, "wx", wx)
    monkeypatch.setattr(go, "GroupedRadioBox", Mock(return_value=group))
    for name in ("dip_size", "apply_modal_ids", "set_accessible_name", "apply_listbox_activation"):
        monkeypatch.setattr(go, name, Mock())
    warn = Mock()
    monkeypatch.setattr(go, "show_message_box", warn, raising=False)
    field = wx.TextCtrl.return_value
    field.GetValue.return_value = "wrong"
    wx.ListBox.return_value.GetSelection.return_value = -1

    def show(dialog, title):
        target = field if kind == "Line" else group
        target.SetFocus.reset_mock()
        if kind == "Line":
            enter = field.Bind.call_args.args[1]
        else:
            enter = go.apply_listbox_activation.call_args.args[1]
        enter(None)
        dialog.EndModal.assert_not_called()
        warn.assert_called_once()
        target.SetFocus.assert_called_once()
        group.SetSelection(0)
        field.GetValue.return_value = "99"
        field.Bind.call_args.args[1](None)
        dialog.EndModal.assert_called_once_with(wx.ID_OK)
        return wx.ID_OK

    monkeypatch.setattr(go, "show_modal_dialog", show)
    assert go.ask_go_to(
        None, line=1, last_line=8, kinds={"Bookmark": []}, initial_kind=kind
    ) == go.GoToResult(line=8)


def test_organizer_tab_traverses_and_explicit_indent_remains(monkeypatch):
    wx = MagicMock()
    monkeypatch.setattr(headings, "wx", wx)
    for name in ("dip_size", "set_accessible_name", "set_spoken_name", "apply_modal_ids"):
        monkeypatch.setattr(headings, name, Mock())
    box = wx.ListBox.return_value
    box.GetSelection.return_value = 0
    say = Mock()

    def show(dialog, title):
        key = next(c.args[1] for c in box.Bind.call_args_list if c.args[0] == wx.EVT_CHAR_HOOK)
        for shift in (False, True):
            event = Mock()
            event.GetKeyCode.return_value = wx.WXK_TAB
            event.ShiftDown.return_value = shift
            key(event)
            event.Skip.assert_called_once()
        say.assert_not_called()
        event.GetKeyCode.return_value = wx.WXK_NUMPAD_ADD
        key(event)
        return wx.ID_OK

    updated = headings.organize_headings(
        None, markup_kind="markdown", text="## Intro\n", say=say, show_modal=show
    )
    assert updated.strip() == "### Intro"


@pytest.mark.parametrize("apply,stale", [(True, False), (False, False), (True, True)])
def test_eraser_final_action_clears_detail_and_reports_once(monkeypatch, apply, stale):
    host = hygiene.HygieneReviewDialog.__new__(hygiene.HygieneReviewDialog)
    host._findings = [Mock()]
    host._ignored = set()
    host._stale = set()
    host._list = Mock()
    host._list.GetItemCount.return_value = 0
    host._detail = Mock()
    host._btn_rescan = Mock()
    host._announce = Mock()
    host._selected_orig_index = lambda: 0
    host._selected_list_index = lambda: 0
    host._rebuild_list = Mock()
    host._on_apply_fix = Mock(return_value="edited")
    monkeypatch.setattr(hygiene, "refresh_after_fix", lambda *args: ([], {1} if stale else set()))
    app = Mock()
    monkeypatch.setattr(hygiene.wx, "GetApp", lambda: app)
    if apply:
        host._on_apply(None)
        host._on_apply_fix.assert_called_once()
        app.GetTopWindow.assert_not_called()
    else:
        host._on_ignore(None)
        host._on_apply_fix.assert_not_called()
    host._detail.SetValue.assert_called_once_with("")
    host._btn_rescan.SetFocus.assert_called_once()
    host._announce.assert_called_once()
    assert ("rescan" in host._announce.call_args.args[0].lower()) == stale
