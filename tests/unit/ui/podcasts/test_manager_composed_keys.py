"""Exercise the complete Manager builders, including pinned rows outside Quick Actions."""

import sys
from unittest.mock import MagicMock, Mock

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.quick_actions import QuickActionOrders
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.menu_routes import mnemonic_of
from quill.ui.podcasts import manager_dialog


def unique(labels):
    keys = [mnemonic_of(label.partition("\t")[0]) for label in labels]
    assigned = [key for key in keys if key]
    assert len(assigned) > 8
    assert len(set(assigned)) == len(assigned), labels


class Menu:
    def __init__(self):
        self.items = []
        self.handlers = {}

    def Append(self, _id, label):
        item = Mock()
        item.GetItemLabel.return_value = label
        item.SetItemLabel.side_effect = lambda text: setattr(
            item.GetItemLabel, "return_value", text
        )
        item.IsSeparator.return_value = False
        item.GetSubMenu.return_value = None
        self.items.append(item)
        return item

    def GetMenuItems(self):
        return self.items

    def Bind(self, _event, handler, item):
        self.handlers[item] = handler

    def Destroy(self):
        pass

    def AppendSeparator(self):
        pass


@pytest.mark.parametrize(
    "played,downloaded", [(False, False), (True, False), (True, True), (False, True)]
)
@pytest.mark.parametrize("custom", [True, False])
def test_composed_dialog_and_row_menus(monkeypatch, tmp_path, played, downloaded, custom):
    wx = MagicMock()
    controls = []

    def control(*args, label="", **kwargs):
        widget = Mock()
        widget.label = label
        widget.SetLabel.side_effect = lambda value: setattr(widget, "label", value)
        controls.append(widget)
        return widget

    wx.Button.side_effect = wx.StaticText.side_effect = control
    wx.Menu.side_effect = Menu
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(manager_dialog, "dip_size", lambda _p, x, y: (x, y))
    cls = manager_dialog.PodcastManagerDialog
    for name in (
        "refresh_tree",
        "_sync_speed_choice",
        "_build_episode_columns",
        "_update_now_playing",
    ):
        monkeypatch.setattr(cls, name, lambda self: None)
    monkeypatch.setattr("quill.ui.podcasts.scan_hold_control.ScanHoldController", Mock())
    episode = PodcastEpisode(
        guid="e",
        title="Story",
        audio_url="https://example.test/audio",
        played=played,
        downloaded_path="audio.mp3" if downloaded else "",
    )
    show = PodcastShow(
        "s",
        "News",
        episodes=[episode],
        feed_url="https://example.test/news",
        route_to_inbox=custom,
        inbox_default_folder_id="folder" if custom else "",
    )
    orders = QuickActionOrders(
        {"episode": ["mark_played", "play"], "show": ["unsubscribe", "refresh"]} if custom else {}
    )
    queue = Mock()
    queue.get.return_value = Mock(status="paused") if custom else None
    dlg = cls(
        None,
        library=PodcastLibrary(shows=[show]),
        download_queue=queue,
        controller=Mock(),
        download_root=tmp_path,
        safe_mode=False,
        quick_actions=orders,
    )
    dlg._cast_area_enabled = lambda _: custom
    dlg._selected_show_id = lambda: "s"
    dlg._selected_episode = lambda: episode
    dlg._show_for_selected_episode = lambda _: show
    dlg._download_item_id = lambda _: "download"
    dlg._episodes.GetSelectedItemCount.return_value = 1
    dlg._episodes.GetFirstSelected.return_value = 0
    dlg._append_transcript_items = Mock()
    dlg._winamp_play_pair = Mock()
    monkeypatch.setattr("quill.ui.podcasts.episode_cursor_ui.remember_episode", Mock())
    dlg._on_episode_selected(None)
    dlg._show_episode_context_menu()
    dlg._show_tree_context_menu()
    for target in (dlg._episodes, dlg._tree):
        menu = target.PopupMenu.call_args.args[0]
        labels = [item.GetItemLabel() for item in menu.items]
        unique(labels)
        assert any("\tCtrl+1" in label for label in labels)
        assert all(
            item.SetHelp.called
            for item in menu.items
            if "\tCtrl+" in item.GetItemLabel()
            and item.Enable.call_args
            and not item.Enable.call_args.args[0]
        )
        target.SetFocus.assert_not_called()
    episode_menu = dlg._episodes.PopupMenu.call_args.args[0]
    play = next(
        item
        for item in episode_menu.items
        if item.GetItemLabel().replace("&", "").split("\t")[0] == "Play"
    )
    episode_menu.handlers[play](None)
    dlg._winamp_play_pair.assert_called_once_with(show, episode)
    unique([w.label for w in controls])
