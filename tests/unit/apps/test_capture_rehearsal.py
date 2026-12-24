"""Exercise Capture's real rehearsal commands with no audio hardware or windows."""

from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps import capture_rehearsal as ui
from quill.core.capture_app_list import AppRow, percent_to_db
from quill.core.demo_recording import SoundSource
from quill.core.quick_capture import QuickCaptureRequest
from tests.wx_session import patch_call_after


class _Control:
    def __init__(self, _panel=None, *, initial=False, **kwargs):
        self.value = initial
        self.Bind = Mock()
        self.SetHelpText = Mock()
        self.Enable = Mock()

    def GetValue(self):
        return self.value

    def SetValue(self, value):
        self.value = value

    SetSelection = SetValue
    GetSelection = GetValue


@pytest.fixture
def rig(monkeypatch):
    patch_call_after(monkeypatch)
    for name in ("Choice", "CheckBox", "SpinCtrl", "StaticText"):
        monkeypatch.setattr(wx, name, _Control)
    source = SoundSource(
        "application",
        "Player",
        "player",
        True,
        process_id=9876543,
        process_name="player.exe",
        process_created=42.0,
    )
    h = SimpleNamespace(
        _session=None,
        _busy=False,
        _record_starting=False,
        _broadcasting=lambda: False,
        _show_message_box=Mock(return_value=wx.YES),
        _announce=Mock(),
        frame=Mock(),
        _caption=lambda _text: None,
        _labelled=lambda ctrl: ctrl,
        _captioned=lambda _caption, ctrl: ctrl,
        _focused_app=lambda: 0,
        app_audio=Mock(),
        _app_rows=[AppRow(source, included=True)],
        _app_view=[0],
        _cells=lambda index: ("Player", "Included", "100%"),
        _show_app_level=Mock(),
        _show_selection=Mock(),
        mic_level=_Control(initial=100),
        _capture_pan=None,
        _capture_muted=set(),
        mic=True,
        endpoint="usb",
        mode="both",
    )

    def request():
        return QuickCaptureRequest(
            h.mode,
            Path("unused"),
            microphone=h.mic,
            microphone_device="Microphone",
            microphone_endpoint=h.endpoint,
            require_named_microphone=True,
            microphone_level_db=percent_to_db(h.mic_level.value),
            application_audio=tuple(r.source for r in h._app_rows if r.included),
        )

    h._request = request
    m = Mock(active=False)
    m.discard.return_value = True
    m.stop.return_value = True

    def create(callback):
        m.event = callback
        return m

    def start(*args, **kwargs):
        m.active = True

    m.start.side_effect = start
    monkeypatch.setattr(ui, "_monitor", create)
    buttons = {}

    def button(title, action, help_text):
        buttons[title] = action
        return _Control()

    def label(text, ctrl, help_text):
        return ctrl(None) if callable(ctrl) else ctrl

    c = ui.CaptureRehearsal(h, None, label, lambda ctrl: ctrl, button)
    return SimpleNamespace(host=h, ctrl=c, monitor=m, buttons=buttons)


def test_mix_keyboard_shortcuts_are_unique_without_a_display(rig):
    letters = [title.partition("&")[2][:1].casefold() for _, title, _, _ in rig.ctrl.menu_rows()]
    assert all(letters) and len(letters) == len(set(letters))


def test_buttons_and_menu_require_affirmative_headphone_confirmation(rig):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    h._show_message_box.return_value = wx.NO
    rig.buttons["Rehearse the mix"]()
    c.test_source()
    c.capture()
    m.start.assert_not_called()
    assert h._show_message_box.call_count == 3
    assert h._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    assert {r[2] for r in c.menu_rows()} == set(rig.buttons.values())


@pytest.mark.parametrize(
    "attr,value",
    [
        ("_session", object()),
        ("_busy", True),
        ("_record_starting", True),
        ("_broadcasting", lambda: True),
        ("_devices_closed", True),
        ("mode", "video"),
    ],
)
def test_no_rehearsal_during_recording_or_video_only(rig, attr, value):
    setattr(rig.host, attr, value)
    rig.ctrl.test_source()
    rig.ctrl.capture()
    rig.ctrl.rehearse()
    rig.monitor.start.assert_not_called()
    rig.host._show_message_box.assert_not_called()


def test_route_change_during_consent_never_opens_an_input(rig):
    def change(*args):
        rig.host.endpoint = "replacement"
        assert not rig.ctrl.before_take()
        return wx.YES

    rig.host._show_message_box.side_effect = change
    rig.ctrl.capture()
    rig.monitor.start.assert_not_called()


def test_microphone_alone_applies_levels_and_monitor_controls_immediately(rig):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    h._app_rows = []
    h._focused_app = lambda: None
    c.rehearse()
    kind, (mic,) = m.start.call_args.args
    assert kind == "live" and mic.endpoint_id == "usb" and mic.strict_endpoint
    assert m.start.call_args.kwargs["headphones_confirmed"]
    h.mic_level.SetValue(0)
    c.changed(h._request())
    (mic,) = m.update.call_args.args[0]
    assert mic.enabled and mic.level_db == -60
    c.mono.SetValue(True)
    c.volume.SetValue(35)
    c._playback_changed(None)
    assert m.update.call_args.kwargs == {"mono": True, "volume": 35}
    assert h.mic_level.value == 0
    c.undo()
    assert h.mic_level.value == 100
    h._capture_muted.add("microphone")
    c.changed(h._request())
    assert not m.update.call_args.args[0][0].enabled
    c.stop()
    m.discard.assert_called_once()


def test_test_sound_does_not_add_app_or_capture_input(rig):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    h._app_rows[0] = replace(h._app_rows[0], included=False)
    c.loop.SetValue(True)
    c.test_source()
    assert m.start.call_args.args[0] == "samples"
    assert m.start.call_args.kwargs["samples"] == {"player": "test"}
    assert not m.start.call_args.kwargs["loop"]
    assert not h._app_rows[0].included


@pytest.mark.parametrize("index,kinds", [(1, {"music"}), (2, {"speech"}), (3, {"music", "speech"})])
def test_original_samples_without_any_selected_input(rig, index, kinds):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    h.mic = False
    h._app_rows = []
    c.kind.SetSelection(index)
    c.loop.SetValue(True)
    c.rehearse()
    assert m.start.call_args.args[0] == "samples"
    assert m.start.call_args.kwargs["loop"]
    assert set(m.start.call_args.kwargs["samples"].values()) == kinds


def test_capture_replays_same_excerpt_and_compare_is_non_destructive(rig):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    c.capture()
    assert m.start.call_args.args[0] == "capture"
    m.active = False
    m.event("captured", "Ready")
    assert m.start.call_args.args[0] == "replay"
    assert h._show_message_box.call_count == 1
    row = h._app_rows[0]
    h._app_rows[0] = replace(row, source=replace(row.source, level_db=-5.0))
    c.changed(h._request())
    assert m.update.call_args.args[0][1].level_db == -5.0
    c.compare()
    assert m.update.call_args.args[0][1].level_db == 0.0
    assert h._app_rows[0].source.level_db == -5.0
    c.compare()
    assert m.update.call_args.args[0][1].level_db == -5.0
    c.restart()
    assert m.restart.call_count == 3 and m.start.call_count == 2
    c.undo()
    assert h._app_rows[0] == row
    h.app_audio.SetItem.assert_called_once_with(0, 2, "100%")
    c.discard()
    m.discard.assert_called_once()


def test_pan_restore_and_cancelled_comparison(rig, monkeypatch):
    h, c, m = rig.host, rig.ctrl, rig.monitor

    @dataclass(frozen=True)
    class Positioned(SoundSource):
        pan: int = 0

    def with_pan(request):
        pan = h._capture_pan.sources["player"] if h._capture_pan else 0
        return ui._Mix(
            (Positioned("application", "Player", "player", True, pan=pan),), h._capture_pan
        )

    monkeypatch.setattr(c, "_mix", with_pan)
    c.capture()
    m.active = False
    m.event("captured", "Ready")
    h._capture_pan = SimpleNamespace(by_track=False, sources={"player": -65})
    c.changed(h._request())
    assert m.update.call_args.args[0][0].pan == -65
    c.compare()
    assert m.update.call_args.args[0][0].pan == 0
    c.compare()
    assert m.update.call_args.args[0][0].pan == -65
    m.active = False
    h._show_message_box.return_value = wx.NO
    c.compare()
    assert m.start.call_count == 2
    assert not c._comparing
    c.undo()
    assert h._capture_pan is None


@pytest.mark.parametrize("change", ["mute", "remove", "replace"])
def test_discard_stale_excerpt_on_route_or_privacy_change(rig, change):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    c.capture()
    if change == "mute":
        h._capture_muted.add("player")
    elif change == "remove":
        h._app_rows.clear()
    else:
        h.endpoint = "new"
    c.changed(h._request())
    m.event("captured", "Late")
    c.restart()
    m.discard.assert_called_once()
    assert m.start.call_count == 1


def test_failed_drain_refuses_recording_and_ignores_late_callback(rig):
    c, m = rig.ctrl, rig.monitor
    c.capture()
    callback = m.event
    m.discard.side_effect = [False, RuntimeError(), True]
    assert not c.before_take()
    callback("captured", "Late")
    assert not c.before_take()
    assert c.before_take()
    c.capture()
    callback("captured", "Late")
    assert [call.args[0] for call in m.start.call_args_list] == ["capture", "capture"]


def test_update_failure_discards_route_and_does_not_announce_raw_device_error(rig):
    h, c, m = rig.host, rig.ctrl, rig.monitor
    c.rehearse()
    m.update.side_effect = ValueError("private endpoint name")
    h.mic_level.SetValue(80)
    c.changed(h._request())
    m.discard.assert_called_once()
    assert "private endpoint" not in str(h._announce.call_args_list)


def test_cancelling_a_new_rehearsal_preserves_the_previous_excerpt(rig):
    c, m, h = rig.ctrl, rig.monitor, rig.host
    c.capture()
    m.active = False
    m.event("captured", "Ready")
    m.active = False
    h._show_message_box.return_value = wx.NO
    c.test_source()
    m.discard.assert_not_called()
    assert "discard" in h._show_message_box.call_args.args[0]
    h._show_message_box.return_value = wx.YES
    c.restart()
    assert m.start.call_args.args[0] == "replay"


def test_stop_during_capture_suppresses_queued_auto_play(rig):
    c, m = rig.ctrl, rig.monitor
    c.capture()
    m.active = False
    c.stop()
    m.event("captured", "Late")
    assert m.start.call_count == 1
    m.discard.assert_called_once()


def test_stereo_control_edits_approved_inputs_before_choosing_a_screen(rig, monkeypatch):
    from quill.apps import capture_pan
    from quill.core.demo_pan import PanSettings

    chosen = PanSettings(sources={"player": 25})
    dialog = Mock(side_effect=[chosen, None])
    monkeypatch.setattr(capture_pan, "edit_pan", dialog)
    rig.buttons["Advanced stereo position…"]()
    assert [s.source_id for s in dialog.call_args.args[1]] == ["microphone", "player"]
    assert rig.host._capture_pan == chosen
    rig.buttons["Advanced stereo position…"]()
    assert rig.host._capture_pan == chosen
    rig.host._show_selection.assert_called_once()
    rig.monitor.start.assert_not_called()


def test_active_monitor_blocks_all_take_paths_until_drained():
    from quill.apps.capture_broadcast import CaptureBroadcastMixin
    from quill.apps.capture_transport import CaptureTransport

    host = SimpleNamespace(
        _mix_rehearsal=Mock(before_take=Mock(return_value=False)),
        _request=Mock(),
        handle_app_close=Mock(),
    )
    event = Mock(CanVeto=lambda: True)
    CaptureTransport._check(host)
    CaptureTransport._start(host)
    assert "Stop rehearsal" in CaptureBroadcastMixin._broadcast_refusal(host)
    CaptureBroadcastMixin._capture_close(host, event)
    event.Veto.assert_called_once()
    host.handle_app_close.assert_not_called()
    host._request.assert_not_called()
    assert host._mix_rehearsal.before_take.call_count == 4
