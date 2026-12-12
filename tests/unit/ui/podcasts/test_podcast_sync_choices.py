"""Drive the Podcast Settings command and save to a synthetic library."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.podcasts.models import PodcastSettings
from quill.core.podcasts.subscriptions import PodcastLibrary, load_library, save_library
from quill.ui import dialog_contract
from quill.ui.main_frame_podcast_dialogs import PodcastDialogsMixin
from quill.ui.podcasts import chapter_settings_group
from quill.ui.podcasts import podcast_settings_dialog as ui


@pytest.fixture
def open_settings(monkeypatch, tmp_path):
    """Stand in for the desktop, retaining real controls' event registration."""
    widgets = {}

    def control(*args, **kwargs):
        item = Mock()
        item.GetValue.return_value = kwargs.get("value", kwargs.get("initial"))
        item.SetValue.side_effect = lambda v: setattr(item.GetValue, "return_value", v)
        item.GetSelection.return_value = -1
        item.SetSelection.side_effect = lambda i: setattr(item.GetSelection, "return_value", i)
        item.GetTextValue.return_value = ""
        if len(args) > 1 and args[1] == wx.ID_OK:
            widgets["ok"] = item
        return item

    for name in ("CheckBox", "Choice", "SpinCtrl", "SpinCtrlDouble", "TextCtrl", "Button"):
        monkeypatch.setattr(wx, name, control)
    for name in ("Dialog", "FlexGridSizer", "BoxSizer", "StaticBoxSizer", "StaticText"):
        monkeypatch.setattr(wx, name, Mock())
    monkeypatch.setattr(
        chapter_settings_group, "ChapterSettingsGroup", Mock(return_value=Mock(values=lambda: {}))
    )
    monkeypatch.setattr(ui, "describe_group", Mock())
    monkeypatch.setattr(ui, "dip_size", Mock())
    monkeypatch.setattr(ui, "apply_modal_ids", Mock())

    def run(settings, changes, *, cancel=False):
        library = PodcastLibrary()
        library.settings = settings
        host = SimpleNamespace(
            frame=Mock(),
            _announce=Mock(),
            _podcast_library=library,
            _podcast_download_root=lambda: tmp_path,
            _save_podcast_library=Mock(side_effect=lambda: save_library(tmp_path, library)),
        )

        def modal(_window, _name, **_kwargs):
            save = widgets["ok"].Bind.call_args.args[1]
            dialog = save.__self__
            check = dialog._always_sync_check
            choice = dialog._auto_download_choice
            assert check.GetValue() == (settings.effective_auto_download_count == -1)
            for change in changes:
                if isinstance(change, bool):
                    check.SetValue(change)
                    event, handler = check.Bind.call_args.args
                    assert event == wx.EVT_CHECKBOX
                else:
                    choice.SetSelection(ui._AUTO_DOWNLOAD_VALUES.index(change))
                    assert choice.Bind.called
                    event, handler = choice.Bind.call_args.args
                    assert event == wx.EVT_CHOICE
                handler(None)
                assert check.GetValue() == (
                    choice.GetSelection() == ui._AUTO_DOWNLOAD_VALUES.index(-1)
                )
            if cancel:
                return wx.ID_CANCEL
            save(None)
            return wx.ID_OK

        monkeypatch.setattr(dialog_contract, "show_modal_dialog", modal)
        PodcastDialogsMixin._podcast_open_settings(host)
        if cancel:
            host._save_podcast_library.assert_not_called()
            return library.settings
        host._save_podcast_library.assert_called_once()
        return load_library(tmp_path, strict=True).settings

    return run


@pytest.mark.parametrize(
    "sync,count,changes,expected",
    [
        (True, -1, [False], 0),
        (True, 3, [False], 3),
        (False, -1, [False], 0),
        (True, -1, [5], 5),
        (False, 0, [3, True, False], 3),
        (False, 5, [-1], -1),
        (False, 7, [True, False], 7),
        (False, 7, [], 7),
    ],
)
def test_last_download_instruction_survives_ok_and_reload(
    open_settings, sync, count, changes, expected
):
    original = PodcastSettings(always_sync_full_catalog=sync, auto_download_count=count)
    saved = open_settings(original, changes)
    assert saved.auto_download_count == saved.effective_auto_download_count == expected
    assert saved.always_sync_full_catalog == (expected == -1)
    assert original.auto_download_count == count


@pytest.mark.parametrize("change", [True, -1])
def test_either_route_to_every_episode_applies_the_same_retention_rule(open_settings, change):
    original = PodcastSettings(retention="keep_last_n")
    assert open_settings(original, [change]).retention == "keep_all"


def test_cancel_keeps_the_original_policy(open_settings):
    original = PodcastSettings(always_sync_full_catalog=True, auto_download_count=-1)
    assert open_settings(original, [False], cancel=True) == original
