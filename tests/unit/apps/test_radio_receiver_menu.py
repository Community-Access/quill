"""The Receiver Dial submenu: every row shows a key, and each row reaches the session."""

from types import SimpleNamespace
from unittest.mock import Mock

import wx

from quill.apps.radio_receiver_menu import _append_dial_menu, append_receiver_item
from quill.core.app_keymaps_radio import RADIO_KEYMAPS


def _host(frame, session, scanner=None):
    return SimpleNamespace(
        frame=frame,
        _receiver_session=session,
        _receiver_scanner=scanner,
        _menu_label=lambda title, command_id: f"{title}\t{RADIO_KEYMAPS[command_id]}",
    )


def test_every_dial_row_advertises_a_key_and_drives_the_session(wx_session_app):
    frame = wx.Frame(None)
    session = Mock()
    scanner = Mock()
    station_menu = wx.Menu()
    ids = _append_dial_menu(station_menu, _host(frame, session, scanner))
    assert len(ids) == 18
    submenu = station_menu.FindItemByPosition(0).GetSubMenu()
    labels = [
        submenu.FindItemByPosition(i).GetItemLabel() for i in range(submenu.GetMenuItemCount())
    ]
    assert all("\t" in label for label in labels), labels
    chords = [label.split("\t")[1] for label in labels]
    assert len(set(chords)) == len(chords)  # no two rows claim one key
    for item_id in ids:
        frame.ProcessEvent(wx.CommandEvent(wx.EVT_MENU.typeId, item_id))
    session.step.assert_any_call(1)
    session.step.assert_any_call(-1)
    session.step.assert_any_call(1, big=True)
    session.step.assert_any_call(-1, big=True)
    session.edge.assert_any_call(high=False)
    session.edge.assert_any_call(high=True)
    session.tune_to_prompt.assert_called_once()
    session.preset_step.assert_any_call(1)
    session.preset_step.assert_any_call(-1)
    session.mode_step.assert_any_call(1)
    session.mode_step.assert_any_call(-1)
    session.band_step.assert_any_call(1)
    session.band_step.assert_any_call(-1)
    session.toggle_am_step.assert_called_once()
    scanner.scan.assert_any_call()
    scanner.scan.assert_any_call(band=True)
    assert scanner.scan.call_count == 2
    scanner.stop.assert_called_once()
    scanner.find_prompt.assert_called_once()
    frame.Destroy()


def test_commands_with_nothing_behind_them_are_not_offered(wx_session_app):
    """Pinned Listening could play nothing, and no window showed a live moment."""
    from quill.core.command_catalogue import radio

    frame = wx.Frame(None)
    station_menu = wx.Menu()
    append_receiver_item(station_menu, _host(frame, Mock(), Mock()))
    labels = [item.GetItemLabelText() for item in station_menu.GetMenuItems()]
    assert labels == ["Radio Receivers...", "Receiver Dial"]
    unfinished = {"radio.pinned_playback", "radio.mark_live_moment"}
    assert not unfinished & set(RADIO_KEYMAPS)
    source = radio.__loader__.get_source(radio.__name__)
    assert not any(command in source for command in unfinished)
    frame.Destroy()
