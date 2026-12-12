"""Preset commands against disposable local files, with no recording or devices."""

from __future__ import annotations

import json
from dataclasses import dataclass
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

wx = pytest.importorskip("wx")

from quill.apps import capture_mix_preset as preset  # noqa: E402
from quill.core.capture_app_list import AppRow  # noqa: E402
from quill.core.capture_devices import WINDOWS_DEFAULT, CaptureDevice  # noqa: E402
from quill.core.demo_pan import PanSettings  # noqa: E402


@dataclass(frozen=True)
class _App:
    source_id: str = "verified-player"
    process_path: str = r"C:\Applications\Player.exe"
    process_file_id: str = "verified-file"
    process_id: int = 0
    process_created: float | None = None
    label: str = "Private playback title"
    level_db: float = -6.0
    track: int = 4


def _box(value):
    box = Mock()
    box.GetValue.side_effect = box.GetSelection.side_effect = lambda: box.value
    box.SetValue.side_effect = box.SetSelection.side_effect = lambda new: setattr(box, "value", new)
    box.GetTextValue.side_effect = lambda: str(box.value)
    box.value = value
    return box


@pytest.fixture
def host(tmp_path, monkeypatch, request):
    def verified(path, *, file_id):
        if (path, file_id) != (_App.process_path, _App.process_file_id):
            raise ValueError("Choose this app again.")
        return _App()

    if not getattr(request, "param", False):
        monkeypatch.setattr(preset.apps, "is_waiting_app", lambda source: source.process_id == 0)
        monkeypatch.setattr(preset.apps, "waiting_app", verified)
        monkeypatch.setattr(preset.apps, "pin_app", lambda source: _App())
    request = SimpleNamespace(
        mode="audio",
        folder=tmp_path,
        microphone=True,
        microphone_channels="1",
        microphone_track=2,
        tracks="both",
    )
    mic = CaptureDevice("microphone", "endpoint", "Desk mic")
    return SimpleNamespace(
        _preset=tmp_path / "capture-preset.json",
        _session=None,
        _busy=False,
        _record_starting=False,
        _request=lambda: request,
        _show_message_box=Mock(return_value=wx.YES),
        _set_message=Mock(),
        _show_selection=Mock(),
        _selected_device=lambda box, rows: (
            rows[box.GetSelection() - 1] if box.GetSelection() > 0 else None
        ),
        _microphones=[mic],
        mic_device=_box(1),
        mic_level=_box(67),
        mic_track=_box(2),
        mic=_box(True),
        mode=_box(0),
        mic_channels=_box(0),
        system_audio=_box(True),
        _capture_pan=PanSettings(
            by_track=True, sources={"microphone": -5, "live": 25}, tracks={4: -36}
        ),
        _app_rows=[
            AppRow(
                _App(source_id="live", process_id=8092, process_created=301.5),
                playing=True,
                included=True,
            )
        ],
        _capture_muted={"live"},
        _muted_apps=set(),
        _apps_muted=False,
    )


def test_save_and_restore_rebinds_mute_pan_and_levels_without_process_or_system_consent(host):
    preset.save_mix_preset(host)
    assert host._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    raw = host._preset.read_text(encoding="utf-8")
    assert all(
        word not in raw
        for word in [
            "system_audio",
            "8092",
            "301.5",
            "playing",
            "Private playback",
            "live",
            "process_id",
        ]
    )
    host.mic_device.SetSelection(0)
    host.mic_level.SetValue(100)
    host.mic_track.SetValue(1)
    host._app_rows = []
    preset.load_mix_preset(host)
    (row,) = host._app_rows
    assert row.included and not row.playing
    assert row.source.process_id == 0 and row.source.process_created is None
    assert row.source.level_db == -6 and row.source.track == 4
    assert host._capture_muted == {"verified-player"}
    assert host._capture_pan.sources == {"microphone": -5, "verified-player": 25}
    assert host._capture_pan.by_track and host._capture_pan.tracks == {4: -36}
    assert host._capture_tracks == "both"
    assert host.mic_level.value == 67 and host.mic_track.value == 2
    assert host.mic_channels.value == 1 and host._folder == host._preset.parent
    assert not host.system_audio.value
    preset.restore_preset_microphone(host)
    assert host.mic_device.value == 1


def test_excluded_choice_keeps_its_place_and_mute_all_is_never_persisted(host):
    host._app_rows = [AppRow(_App(), included=False)]
    host._muted_apps = {"verified-player"}
    host._apps_muted = True
    preset.save_mix_preset(host)
    host._show_message_box.assert_not_called()
    preset.load_mix_preset(host)
    assert not host._app_rows[0].included
    assert not host._capture_muted


@pytest.mark.parametrize("response", [wx.NO, wx.CANCEL])
def test_declining_restart_scope_leaves_old_preset_intact(host, response):
    host._preset.write_bytes(b"previous")
    host._show_message_box.return_value = response
    preset.save_mix_preset(host)
    assert host._preset.read_bytes() == b"previous"


@pytest.mark.parametrize(
    "change",
    [
        {"file_id": "different-file"},
        {"path": r"C:\Another\Player.exe"},
        {"file_id": ""},
        {"muted": "false"},
        {"track": False},
        {"pan": 101},
        {"level_db": "bad"},
    ],
)
def test_changed_or_uncertain_entry_is_omitted_without_fallback(host, change):
    preset.save_mix_preset(host)
    saved = json.loads(host._preset.read_text(encoding="utf-8"))
    saved["apps"][0].update(change)
    saved["system_audio"] = True
    host._preset.write_text(json.dumps(saved), encoding="utf-8")
    preset.load_mix_preset(host)
    assert not host._app_rows and not host._capture_muted
    assert "left out" in host._preset_notice
    assert not host.system_audio.value


def test_duplicate_identity_cannot_restore_a_different_mute_choice(host):
    preset.save_mix_preset(host)
    saved = json.loads(host._preset.read_text(encoding="utf-8"))
    saved["apps"].append(dict(saved["apps"][0], muted=False))
    host._preset.write_text(json.dumps(saved), encoding="utf-8")
    preset.load_mix_preset(host)
    assert not host._app_rows


def test_disappearing_process_does_not_replace_the_preset(host, monkeypatch):
    host._preset.write_bytes(b"previous")
    monkeypatch.setattr(preset.apps, "pin_app", Mock(side_effect=ValueError("No longer verified")))
    preset.save_mix_preset(host)
    assert host._preset.read_bytes() == b"previous"
    assert "Could not save" in host._set_message.call_args.args[0]


def test_microphone_missing_or_same_label_is_never_substituted_or_late_bound(host):
    preset.save_mix_preset(host)
    preset.load_mix_preset(host)
    host.mic_device.SetSelection(0)
    initial = host._microphones
    host._microphones = [
        CaptureDevice("microphone", WINDOWS_DEFAULT, "Windows default"),
        CaptureDevice("microphone", "different", "Desk mic"),
    ]
    preset.restore_preset_microphone(host)
    host._microphones = initial
    preset.restore_preset_microphone(host)
    assert host.mic_device.value == 0
    assert "unavailable" in host._set_message.call_args.args[0]


@pytest.mark.parametrize(
    "raw", ["not json", "[]", '{"system_audio": true}', '{"version": "wrong"}']
)
def test_invalid_or_legacy_preset_never_enables_system_audio(host, raw):
    host._preset.write_text(raw, encoding="utf-8")
    preset.load_mix_preset(host)
    assert not host.system_audio.value and not host._app_rows


def test_preset_does_not_change_an_active_mix(host):
    host._session = Mock()
    preset.save_mix_preset(host)
    preset.load_mix_preset(host)
    assert host._capture_muted == {"live"}
    assert host._app_rows[0].source.source_id == "live"
    host._session.mute_source.assert_not_called()
    host.system_audio.SetValue.assert_not_called()
    assert not host._preset.exists()


def test_legacy_microphone_and_channels_without_implicit_endpoint(host):
    host._preset.write_text(
        json.dumps({"mode": "audio", "microphone": True, "microphone_channels": "2"}),
        encoding="utf-8",
    )
    host.mic_device.SetSelection(0)
    preset.load_mix_preset(host)
    preset.restore_preset_microphone(host)
    assert host.mic.value and host.mic_channels.value == 2
    assert host.mic_device.value == 0
    assert not host.system_audio.value


@pytest.mark.parametrize("default", [False, True])
def test_pending_microphone_never_replaces_a_newer_user_choice(host, default):
    host._microphones.append(CaptureDevice("microphone", WINDOWS_DEFAULT, "Windows default"))
    host.mic_device.SetSelection(2 if default else 1)
    preset.save_mix_preset(host)
    preset.load_mix_preset(host)
    newer_choice = 1 if default else 2
    host.mic_device.SetSelection(newer_choice)
    preset.restore_preset_microphone(host)
    assert host.mic_device.value == newer_choice


def test_previous_preset_survives_a_refused_save(host, monkeypatch):
    host._preset.write_bytes(b"old choices")
    monkeypatch.setattr(preset, "write_json_atomic", Mock(side_effect=OSError("Busy")))
    preset.save_mix_preset(host)
    assert host._preset.read_bytes() == b"old choices"
    assert "Could not save" in host._set_message.call_args.args[0]


@pytest.mark.parametrize("host", [True], indirect=True)
def test_verified_file_choice_survives_silence_but_not_an_update(host, tmp_path):
    # A plain data file stands for a local executable. It is never opened as a program.
    player = tmp_path / "Player.exe"
    player.write_text("version one", encoding="utf-8")
    chosen = preset.apps.waiting_app(str(player))
    host._app_rows = [AppRow(chosen, included=True)]
    host._capture_muted = {chosen.source_id}
    host._capture_pan = PanSettings(sources={chosen.source_id: -25})
    preset.save_mix_preset(host)
    host._show_message_box.assert_not_called()
    preset.load_mix_preset(host)
    rows = preset.apps.merge_rows(host._app_rows, [], [])
    assert len(rows) == 1 and rows[0].included and not rows[0].playing
    assert rows[0].source.source_id == chosen.source_id
    assert host._capture_muted == {chosen.source_id}
    assert host._capture_pan.sources[chosen.source_id] == -25
    player.write_text("another version", encoding="utf-8")
    preset.load_mix_preset(host)
    assert not host._app_rows
    assert not host._capture_muted
    assert not host.system_audio.value
    assert "left out" in host._preset_notice
