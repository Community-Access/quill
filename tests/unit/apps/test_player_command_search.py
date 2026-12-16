"""Build the actual Player menu bar without a display and invoke its search."""

from __future__ import annotations

from itertools import count
from unittest.mock import Mock

import pytest
import wx

from quill.core.commands import CommandRegistry
from quill.ui import app_sounds, menu_palette, support_menu, whats_new
from quill.ui.media import player_commands as actions
from quill.ui.radio import winamp_keys as wk
from tests.unit.apps.test_player_commands import host as host


class Menu:
    def __init__(self):
        self.rows = []
        self.handlers = {}

    def Bind(self, _event, fn, id):
        self.handlers[id] = fn

    def ProcessEvent(self, event):
        self.handlers[event.GetId()](event)
        return True

    def Append(self, key, label, **kwargs):
        if key == wx.ID_ANY:
            key = wx.NewIdRef()
        item = Mock()
        item.GetId.return_value = key
        item.GetItemLabel.return_value = label
        item.GetSubMenu.return_value = None
        item.GetMenu.return_value = self
        item.IsEnabled.return_value = True
        item.IsCheckable.return_value = item.IsSeparator.return_value = False
        item.IsRadio.return_value = item.IsChecked.return_value = False
        item.Enable.side_effect = lambda flag: setattr(item.IsEnabled, "return_value", flag)
        item.Check.side_effect = lambda state: setattr(item.IsChecked, "return_value", state)
        self.rows.append(item)
        return item

    Prepend = Append

    def AppendSeparator(self):
        self.Append(wx.ID_ANY, "").IsSeparator.return_value = True

    def AppendCheckItem(self, key, label):
        item = self.Append(key, label)
        item.IsCheckable.return_value = True
        return item

    def AppendRadioItem(self, key, label):
        item = self.AppendCheckItem(key, label)
        item.IsRadio.return_value = True
        return item

    def AppendSubMenu(self, menu, label):
        item = self.Append(wx.ID_ANY, label)
        item.GetSubMenu.return_value = menu
        return item

    def GetMenuItems(self):
        return self.rows


class Bar:
    def __init__(self):
        self.menus = []
        self.by_id = {}

    def Append(self, menu, label):
        self.menus.append((menu, label))
        self._add(menu)

    def _add(self, menu):
        for item in menu.rows:
            self.by_id[item.GetId()] = item
            if sub := item.GetSubMenu():
                self._add(sub)

    def GetMenu(self, index):
        return self.menus[index][0]

    def GetMenuLabel(self, index):
        return self.menus[index][1]

    def GetMenuCount(self):
        return len(self.menus)

    def FindItemById(self, key):
        return self.by_id.get(key)


@pytest.fixture
def controls(host, monkeypatch):
    monkeypatch.setattr(wx, "NewIdRef", count(1000).__next__)
    monkeypatch.setattr(wx, "Menu", Menu)
    monkeypatch.setattr(wx, "MenuBar", Bar)
    monkeypatch.setattr(wx, "AcceleratorEntry", Mock())
    monkeypatch.setattr(wx, "CommandEvent", lambda _, key: Mock(GetId=lambda: key))
    monkeypatch.setattr(support_menu, "append_get_help_item", Mock())
    monkeypatch.setattr(whats_new, "append_whats_new_item", Mock())
    monkeypatch.setattr(app_sounds, "append_menu_item", Mock(return_value=99))
    app = host
    app.frame = Mock()
    app.frame.GetEventHandler.return_value = events = Menu()
    app.frame.Bind.side_effect = events.Bind
    app.frame.SetMenuBar.side_effect = lambda obj: setattr(
        app.frame.GetMenuBar, "return_value", obj
    )
    app._wx = wx
    app._safe_mode = False
    app._windows = Mock()
    app._scribe_menu_ready = Mock()
    app._app_host = Mock()
    app._app_host.player_entries.return_value = []
    app._quillin_menu_items = [("tool.first", "Demo action")]
    app._keep_menu_ids = Mock()
    app._restore_from_tray = Mock()
    app._append_show_hide_key_item = Mock()
    app._add_note_cue_menu_item = Mock(return_value=101)
    app._append_app_ai_menu = Mock()
    app._show_message_box = Mock(return_value=wx.NO)
    app._order_prefs = lambda: (False, "off")
    app._playlist_view.IsShown = lambda: True
    app.keymap = {}
    app.commands = CommandRegistry()
    app._build_menu_bar()
    return app


def test_current_bar_and_deck_are_searchable_with_live_keys(controls, monkeypatch):
    app = controls
    bar = app.frame.GetMenuBar()
    menu = menu_palette.menu_rows(bar)
    commands = actions.catalogue(app)
    assert len(menu) > 110
    assert {(row.label, row.path) for row in menu} <= {
        (cmd.label, cmd.path) for cmd in commands.values()
    }
    assert set(wk.DECK_ACTION_LABELS) | set(wk.ACTION_LABELS) <= commands.keys()
    assert actions.BACKGROUND.keys() == {x.key for x in commands.values() if not x.confirm}
    assert all(action.reason for action in commands.values())
    assert commands["play"].shortcut == "X"
    assert commands["time_at_speed"].shortcut == "Ctrl+Shift+T"
    assert commands["percent_40"].shortcut == "4"
    assert commands["back_10_tracks"].shortcut == "Numpad 1"
    assert commands["resume_last"].shortcut == "Ctrl+Alt+Shift+L"
    assert commands["open"].shortcut == "Ctrl+O"
    assert commands["clip_later"].confirm
    assert commands["shuffle"].checked is False
    picker = Mock()
    monkeypatch.setattr(menu_palette, "open_menu_palette", picker)
    search = next(r for r in menu if r.label == menu_palette.TITLE)
    app.frame.GetEventHandler().handlers[search.item_id](None)
    params = picker.call_args.kwargs
    rows = params["rows"]
    assert not menu_palette.find(rows, menu_palette.TITLE)
    assert "Volume Up, Ctrl+Up" in menu_palette.find(rows, "volume up sound")[0].spoken()
    app._run_winamp_action = Mock()
    params["activate"](app, next(r for r in rows if r.label == "Play, X"))
    app._run_winamp_action.assert_called_once_with("play")
    params["activate"](app, menu_palette.find(rows, "Say What's Playing")[0])
    assert app.said[-1] == "Nothing is playing."


def test_deck_search_uses_existing_transport_and_report(controls):
    app = controls
    app.started.append("Story")
    app._now_playing.GetValue.return_value = "Story"
    app._chapters = []
    app._winamp_position_text = lambda: "one minute"
    app._player.play = Mock()
    actions.run(app, "say_playing")
    assert "Story" in app.said[-1] and "one minute" in app.said[-1]
    app._player.is_playing = lambda: False
    actions.run(app, "play")
    app._player.play.assert_called_once()
    app._resume_last = Mock()
    actions.run(app, "resume_last", global_press=True)
    app._resume_last.assert_called_once()
    app._restore_from_tray.assert_not_called()


def test_global_request_rechecks_availability_and_never_clears_in_background(controls):
    app = controls
    bar = app.frame.GetMenuBar()
    target = next(r for r in menu_palette.menu_rows(bar) if r.label == "Clear Playlist")
    command = next(c for c in actions.catalogue(app).values() if c.label == target.label)
    dispatch = Mock()
    app.frame.GetEventHandler().Bind(None, dispatch, id=target.item_id)
    assert command.confirm
    actions.run(app, command.key, global_press=True)
    app._restore_from_tray.assert_called_once()
    assert app._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    dispatch.assert_not_called()

    def disable(*args):
        bar.FindItemById(target.item_id).Enable(False)
        return wx.YES

    app._show_message_box.side_effect = disable
    actions.run(app, command.key, global_press=True)
    dispatch.assert_not_called()
    assert "changed" in app.said[-1]
    actions.run(app, command.key)
    assert "unavailable" in app.said[-1]
    app._show_message_box.side_effect = None
    app._show_message_box.return_value = wx.YES
    bar.FindItemById(target.item_id).Enable(True)
    actions.run(app, command.key, global_press=True)
    dispatch.assert_called_once()


def test_plugin_owned_action_reloads_cannot_transfer_a_binding(controls):
    app = controls
    first = next(c for c in actions.catalogue(app).values() if c.label == "Demo action")
    actions.run(app, first.key)
    app._app_host.run_command.assert_called_once_with("tool.first")
    app._quillin_menu_items = [("tool.other", "Demo action")]
    app._build_menu_bar()
    actions.run(app, first.key)
    assert "unavailable" in app.said[-1]
    app._app_host.run_command.assert_called_once()
    second = next(c for c in actions.catalogue(app).values() if c.label == "Demo action")
    assert first.key != second.key
    app._quillin_menu_items = [("tool.first", "Demo action"), ("tool.other", "Demo action")]
    app._build_menu_bar()
    assert {first.key, second.key} <= actions.catalogue(app).keys()


def test_palette_selected_row_actions_resolve_current_list(controls):
    app = controls
    app._rows_of = lambda _: [2]
    app._set_row_speed = Mock()
    actions.run(app, "row_speed")
    app._set_row_speed.assert_called_once_with("playlist", 2)
    app._active_list = "up_next"
    app._play_up_next_row = Mock()
    actions.run(app, "play_row")
    app._play_up_next_row.assert_called_once_with(2)
    actions.run(app, "show_folder")
    assert "Playlist" in app.said[-1]


def test_character_keys_stay_scoped_and_other_apps_keep_the_original_search(controls, monkeypatch):
    app = controls
    commands = actions.catalogue(app)
    assert next(c for c in commands.values() if c.label == "Preview Clip").shortcut == "P"
    assert next(c for c in commands.values() if c.label == "Save Chapters").shortcut == "Ctrl+S"
    search = Mock()
    monkeypatch.setattr(menu_palette, "open_menu_palette", search)
    key = menu_palette.append_palette_row(app, Menu())
    app.frame.GetEventHandler().handlers[key](None)
    search.assert_called_once_with(app)


def test_new_window_ids_cannot_steal_a_global_request(controls):
    app = controls
    first = actions.catalogue(app)
    app._build_menu_bar()
    assert set(first) == set(actions.catalogue(app))
    app._run_winamp_action = Mock()
    actions.run(app, "arbitrary.application.method", global_press=True)
    assert "unavailable" in app.said[-1]
    app._run_winamp_action.assert_not_called()
    app._show_message_box.assert_not_called()
