"""Capture preference save behavior without a GUI; native smoke below."""

import os
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

_ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def subject(monkeypatch, tmp_path):
    wx = ModuleType("wx")
    wx.ID_OK, wx.ID_CANCEL = 1, 2
    monkeypatch.setitem(sys.modules, "wx", wx)
    for name, symbol in (
        ("quill.ui.preferences_search", "install_preferences_search"),
        ("quill.ui.spoken_name", "set_spoken_name"),
    ):
        module = ModuleType(name)
        setattr(module, symbol, Mock())
        monkeypatch.setitem(sys.modules, name, module)
    spec = spec_from_file_location(
        "capture_preferences_dialog_under_test", _ROOT / "quill/ui/capture_preferences_dialog.py"
    )
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    dialog = module.CapturePreferencesDialog.__new__(module.CapturePreferencesDialog)
    dialog.owner = SimpleNamespace(
        _capture_cue_file=tmp_path / "capture-cues.json",
        _capture_cues={"start": True, "stop": True},
        _capture_recording_file=tmp_path / "capture-recording.json",
        _capture_sound_format="m4a",
        _capture_window_recording=False,
        _capture_tray=SimpleNamespace(set_minimize_preference=Mock(return_value=True)),
        _announce=Mock(),
        _show_modal_dialog=Mock(return_value=wx.ID_CANCEL),
        _refresh_sources=Mock(),
        _session=None,
        _busy=False,
    )
    dialog.owner._capture_recording_settings = lambda: {
        "sound_format": dialog.owner._capture_sound_format,
        "window_recording": dialog.owner._capture_window_recording,
    }
    dialog._initial_cues = dict(dialog.owner._capture_cues)
    dialog._initial_tray = False
    dialog._checks = {
        key: Mock(GetValue=Mock(return_value=value))
        for key, value in {
            "start": True,
            "stop": False,
            "minimize": True,
            "window_recording": False,
        }.items()
    }
    dialog._initial_windows = False
    dialog._format_keys = ["m4a", "mp3", "wav", "flac", "opus"]
    dialog._initial_format = "m4a"
    dialog.sound_format = Mock(GetSelection=Mock(return_value=0))
    dialog._track_keys = ["mix", "separate", "both"]
    dialog._initial_tracks = "mix"
    dialog.tracks = Mock(GetSelection=Mock(return_value=0))
    dialog.dialog, dialog._origin, dialog.after_close = Mock(), Mock(), None
    return module, dialog


def test_save_writes_only_changed_settings(subject):
    import json

    _, dialog = subject
    dialog._save(None)
    owner = dialog.owner
    assert json.loads(owner._capture_cue_file.read_text()) == {"start": True, "stop": False}
    assert owner._capture_cues == {"start": True, "stop": False}
    owner._capture_tray.set_minimize_preference.assert_called_once_with(True)
    owner._announce.assert_called_once_with("Capture preferences saved.")
    dialog.dialog.EndModal.assert_called_once_with(1)
    assert dialog._apply()
    owner._capture_tray.set_minimize_preference.assert_called_once_with(True)


def test_failed_tray_save_keeps_dialog_open_and_does_not_launch_tool(subject):
    _, dialog = subject
    owner = dialog.owner
    owner._capture_tray.set_minimize_preference.return_value = False
    callback = Mock()
    dialog._choose_tool(callback)
    assert dialog.after_close is None
    callback.assert_not_called()
    dialog.dialog.EndModal.assert_not_called()
    assert owner._capture_cues == {"start": True, "stop": False}
    assert "Recording sounds were saved." in owner._announce.call_args.args[0]


def test_cancel_leaves_pending_values_untouched_and_restores_focus(subject):
    _, dialog = subject
    dialog.show()
    assert not dialog.owner._capture_cue_file.exists()
    dialog.owner._capture_tray.set_minimize_preference.assert_not_called()
    dialog._origin.SetFocus.assert_called_once_with()


def test_device_tool_runs_after_preference_modal_is_destroyed(subject):
    _, dialog = subject
    dialog.owner._show_modal_dialog.return_value = 1
    called = []
    dialog.dialog.Destroy.side_effect = lambda: called.append("destroy")
    dialog._choose_tool(lambda: called.append("open tools"))
    assert not called
    dialog.show()
    assert called == ["destroy", "open tools"]


def test_the_sound_only_format_is_saved_and_used_for_the_next_recording(subject):
    """G9 (drop.md): the choice is written, and the owner reads it from then on."""
    import json

    _, dialog = subject
    owner = dialog.owner
    dialog._checks["stop"].GetValue.return_value = True  # only the format changes
    dialog._checks["minimize"].GetValue.return_value = False
    dialog.sound_format.GetSelection.return_value = dialog._format_keys.index("flac")
    assert dialog._apply()
    assert json.loads(owner._capture_recording_file.read_text()) == {
        "sound_format": "flac",
        "window_recording": False,
        "tracks": "mix",
    }
    assert owner._capture_sound_format == "flac"
    owner._announce.assert_called_once_with("Capture preferences saved.")


def test_an_unchanged_format_writes_nothing(subject):
    _, dialog = subject
    dialog._checks["stop"].GetValue.return_value = True
    dialog._checks["minimize"].GetValue.return_value = False
    assert dialog._apply()
    assert not dialog.owner._capture_recording_file.exists()
    dialog.owner._announce.assert_not_called()


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="needs native wx display"
)
def test_native_search_reveals_other_category_without_mutating_control(tmp_path, wx_session_app):
    wx = pytest.importorskip("wx")
    from quill.ui.capture_preferences_dialog import CapturePreferencesDialog

    app = wx_session_app
    frame = wx.Frame(None)
    frame.Show()
    owner = SimpleNamespace(
        frame=frame,
        _capture_cue_file=tmp_path / "capture-cues.json",
        _capture_cues={"start": True, "stop": True},
        _capture_recording_file=tmp_path / "capture-recording.json",
        _capture_sound_format="m4a",
        _capture_window_recording=False,
        _capture_tray=SimpleNamespace(
            minimize=False, set_minimize_preference=Mock(return_value=True)
        ),
        _configure_capture_hotkeys=Mock(),
        _configure_capture_devices=Mock(),
        _announce=Mock(),
        _session=None,
        _busy=False,
    )
    preference = CapturePreferencesDialog(owner)
    dialog = preference.dialog
    try:
        dialog.Show()
        app.Yield()
        search = dialog._quill_preferences_search
        search.search.SetValue("taskbar")
        app.Yield()
        assert len(search.matches) == 1, [(t.label, t.description) for t in search._all_targets()]
        assert preference.book.GetSelection() == preference._pages["sounds"]
        search._on_choose(None)
        app.Yield()
        assert preference.book.GetSelection() == preference._pages["tray"]
        assert not preference._checks["minimize"].GetValue()
        assert wx.Window.FindFocus() == preference._checks["minimize"]
        search.search.SetValue("without-match-1234")
        app.Yield()
        assert search.matches == []
        search.search.SetValue("")
        app.Yield()
        assert not search.results.IsShown()
    finally:
        dialog.Destroy()
        frame.Destroy()
        app.Yield()


def test_window_recording_is_a_setting_that_keeps_the_format_and_refreshes(subject):
    """missing.md: Preferences > Experimental, never an environment variable."""
    import json

    _, dialog = subject
    owner = dialog.owner
    owner._capture_sound_format = "flac"
    dialog._initial_format = "flac"
    dialog.sound_format.GetSelection.return_value = dialog._format_keys.index("flac")
    dialog._checks["stop"].GetValue.return_value = True
    dialog._checks["minimize"].GetValue.return_value = False
    dialog._checks["window_recording"].GetValue.return_value = True
    assert dialog._apply()
    assert json.loads(owner._capture_recording_file.read_text()) == {
        "sound_format": "flac",  # one save never drops the other setting
        "window_recording": True,
        "tracks": "mix",
    }
    assert owner._capture_window_recording is True
    owner._refresh_sources.assert_called_once_with()  # the window choices appear now


def test_sound_tracks_are_saved_and_the_list_follows(subject):
    """missing.md: one track, separate tracks or both, for multitrack editing."""
    import json

    _, dialog = subject
    owner = dialog.owner
    dialog._checks["stop"].GetValue.return_value = True
    dialog._checks["minimize"].GetValue.return_value = False
    owner._capture_tracks = "mix"
    owner._tracks_changed = Mock()
    dialog.tracks.GetSelection.return_value = dialog._track_keys.index("both")
    assert dialog._apply()
    saved = json.loads(owner._capture_recording_file.read_text())
    assert saved["tracks"] == "both" and saved["sound_format"] == "m4a"
    assert owner._capture_tracks == "both"
    owner._tracks_changed.assert_called_once_with()  # the Track column appears now
