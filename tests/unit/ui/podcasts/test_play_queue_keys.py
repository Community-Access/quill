"""Drive the Podcast Manager's Play Queue button row with synthetic controls."""

from __future__ import annotations

import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

from quill.core.podcasts.models import QueueItem
from quill.core.podcasts.subscriptions import PodcastLibrary
from quill.ui.podcasts import play_queue_dialog
from quill.ui.podcasts.manager_phase4 import ManagerPhase4Mixin


def test_queue_keys_are_unique_and_mark_and_move_use_distinct_actions(monkeypatch):
    library = PodcastLibrary(queue=[QueueItem("show", guid) for guid in "abc"])
    host = SimpleNamespace(
        dialog=None,
        _library=library,
        _on_library_changed=Mock(),
        _announce=Mock(),
        _play_pair=Mock(),
    )
    buttons = {}

    def button(parent, *, label, **kwargs):
        control = buttons[label] = Mock()
        return control

    wx = MagicMock()
    wx.Button = button
    monkeypatch.setitem(sys.modules, "wx", wx)
    monkeypatch.setattr(play_queue_dialog, "dip_size", lambda *args: (560, 420))
    dialog = play_queue_dialog.PlayQueueDialog
    monkeypatch.setattr(dialog, "_reload", Mock())
    monkeypatch.setattr(dialog, "_selected", lambda self: 0)
    monkeypatch.setattr(dialog, "_selected_indexes", lambda self: [0])
    monkeypatch.setattr(dialog, "_heading_group", lambda self: None)
    monkeypatch.setattr(dialog, "show", lambda self: None)
    ManagerPhase4Mixin._on_open_play_queue(host)

    labels = [call.kwargs["label"] for call in wx.StaticText.call_args_list] + list(buttons)
    keys = [label.split("&")[1][0].casefold() for label in labels if "&" in label]
    assert len(keys) == len(set(keys))

    def press(label):
        event, callback = buttons[label].Bind.call_args.args
        assert event == wx.EVT_BUTTON
        callback(None)

    press("&Mark for Move")
    assert host._announce.call_args.args[0].startswith("Marked position 1.")
    assert [item.episode_guid for item in library.queue] == list("abc")
    press("Mo&ve to Bottom")
    assert [item.episode_guid for item in library.queue] == list("bca")
    host._on_library_changed.assert_called_once()
