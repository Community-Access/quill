"""Quill Radio Preferences: "Reset All Stations' Sound Enhancements..."

Bulk counterpart to the per-station Reset to Default button -- clears
every favorite's override at once, confirms first (it's not undoable),
and skips the confirm entirely when there's nothing to reset.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
import wx

import quill.ui.app_preferences_dialog as app_preferences_dialog_module
from quill.apps.radio import RadioAppFrame
from quill.core.radio.favorites import FavoriteStation, RadioFavoritesStore
from quill.core.radio.history import RadioHistory
from quill.core.radio.models import RadioStation
from quill.ui.radio.playback_state import RadioPlayerState


def _station(key_suffix: str = "1") -> RadioStation:
    return RadioStation(
        name=f"Station {key_suffix}", stream_url=f"https://example.com/{key_suffix}"
    )


def _frame(*, playing: RadioStation | None = None) -> Any:
    calls: list[tuple[str, dict]] = []
    frame = RadioAppFrame.__new__(RadioAppFrame)
    frame.frame = object()
    frame._announce = lambda _msg: None
    # A real RadioHistory, not a hand-built stand-in. This was a
    # SimpleNamespace listing twenty-two fields by hand, which meant every new
    # setting on the record broke this test with an AttributeError that had
    # nothing to do with sound enhancements. The dataclass defaults everything;
    # only the handful this test actually cares about are set.
    frame._radio_history = RadioHistory(
        eq_bass_db=1.0,
        eq_mid_db=2.0,
        eq_treble_db=3.0,
        compressor_enabled=True,
        prevent_sleep=True,
        keep_awake_before_recording=True,
        wake_for_scheduled_recording=True,
        catalog_enabled=True,
        catalog_refresh_on_startup=True,
    )
    frame._radio_favorites = RadioFavoritesStore()
    frame._radio_controller = SimpleNamespace(
        state=SimpleNamespace(station=playing, state=RadioPlayerState.PLAYING),
        set_enhancement=lambda **kw: calls.append(("set_enhancement", kw)),
        set_sound_options=lambda **kw: calls.append(("set_sound_options", kw)),
    )
    saved: list[bool] = []
    frame._save_radio_favorites = lambda: saved.append(True)
    frame._calls = calls  # type: ignore[attr-defined]
    frame._saved = saved  # type: ignore[attr-defined]
    return frame


def test_reset_all_announces_and_skips_confirm_when_nothing_overridden() -> None:
    frame = _frame()
    announced: list[str] = []
    frame._announce = lambda msg: announced.append(msg)
    message_box_calls: list[tuple] = []
    frame._show_message_box = lambda *a, **k: message_box_calls.append((a, k)) or wx.YES

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert message_box_calls == [], "nothing to reset -- must not pop a confirm dialog"
    assert announced == ["No stations have their own Sound Enhancements to reset."]
    assert frame._saved == []


def test_reset_all_confirms_before_resetting_and_declining_changes_nothing() -> None:
    frame = _frame()
    favorite = FavoriteStation(station=_station(), has_sound_enhancement_override=True)
    frame._radio_favorites.favorites.append(favorite)
    frame._show_message_box = lambda *a, **k: wx.NO

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert favorite.has_sound_enhancement_override is True
    assert frame._saved == []


def test_reset_all_clears_every_overridden_favorite_on_confirm() -> None:
    frame = _frame()
    fav1 = FavoriteStation(station=_station("1"), has_sound_enhancement_override=True)
    fav2 = FavoriteStation(station=_station("2"), has_sound_enhancement_override=True)
    fav3 = FavoriteStation(station=_station("3"), has_sound_enhancement_override=False)
    frame._radio_favorites.favorites.extend([fav1, fav2, fav3])
    frame._show_message_box = lambda *a, **k: wx.YES

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert fav1.has_sound_enhancement_override is False
    assert fav2.has_sound_enhancement_override is False
    assert fav3.has_sound_enhancement_override is False  # was already off
    assert frame._saved == [True], "must save once, not once per favorite"


def test_reset_all_live_updates_when_playing_station_was_reset() -> None:
    station = _station()
    frame = _frame(playing=station)
    favorite = FavoriteStation(station=station, has_sound_enhancement_override=True)
    frame._radio_favorites.favorites.append(favorite)
    frame._show_message_box = lambda *a, **k: wx.YES

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert frame._calls == [
        (
            "set_enhancement",
            {"bass_db": 1.0, "mid_db": 2.0, "treble_db": 3.0, "compressor_enabled": True},
        ),
        (
            "set_sound_options",
            {
                "channel_mode": "stereo",
                "night_mode_enabled": False,
                "optilab_enabled": False,
                "optilab_mode": "off",
                "optilab_input_db": 0.0,
                "optilab_auto_adapt": 0,
                "optilab_exact_live": False,
            },
        ),
    ]


def test_reset_all_no_live_update_when_playing_station_had_no_override() -> None:
    playing = _station("playing")
    frame = _frame(playing=playing)
    other = FavoriteStation(station=_station("other"), has_sound_enhancement_override=True)
    frame._radio_favorites.favorites.append(other)
    frame._show_message_box = lambda *a, **k: wx.YES

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert frame._calls == []


def test_reset_all_announces_the_count() -> None:
    frame = _frame()
    fav1 = FavoriteStation(station=_station("1"), has_sound_enhancement_override=True)
    fav2 = FavoriteStation(station=_station("2"), has_sound_enhancement_override=True)
    frame._radio_favorites.favorites.extend([fav1, fav2])
    frame._show_message_box = lambda *a, **k: wx.YES
    announced: list[str] = []
    frame._announce = lambda msg: announced.append(msg)

    RadioAppFrame._reset_all_sound_enhancements(frame)

    assert announced == ["Reset 2 stations to the shared default."]


class _FakePreferencesDialog:
    instances: list[_FakePreferencesDialog] = []

    def __init__(self, parent: object, **kwargs: Any) -> None:
        self.kwargs = kwargs
        _FakePreferencesDialog.instances.append(self)

    def show(self):
        return None  # Cancel -- we only care what the dialog was constructed with.


def test_open_preferences_passes_a_reset_all_action(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakePreferencesDialog.instances = []
    monkeypatch.setattr(app_preferences_dialog_module, "PreferencesDialog", _FakePreferencesDialog)
    frame = _frame()
    frame._radio_history.close_action = "ask"
    frame._radio_history.resume_on_launch = False
    frame._radio_history.check_updates_on_startup = False
    frame._radio_history.announce_dialog_transitions = False
    frame._radio_history.recover_from_website = True
    frame._radio_history.output_device = ""
    frame._radio_history.playback_engine = "auto"
    frame._radio_history.alt_f4_to_tray = False
    frame._radio_history.open_browse_at_startup = False
    frame._radio_history.startup_window = ""

    RadioAppFrame._open_preferences(frame)

    actions = _FakePreferencesDialog.instances[0].kwargs["actions"]
    # Nine utility buttons now: App Sounds Play On (2026-10-15, every app's
    # Preferences), Slider Keys (2026-10-26, the same), Speed Steps and Fastest
    # Speed (2026-12-15, the same), Reset All, the Data Folder dialog
    # (2026-08-17), Change
    # Release Channel (2026-10-04), the YouTube group's cookies.txt picker
    # (2026-10-03) and Make Quill Radio My Media Player in Windows and your
    # files (2026-10-04). Then the Scrobbling group's Sign In to last.fm, Sign In
    # to Libre.fm and Get a last.fm API Account (2026-11-07), which follow these
    # nine. This test owns Reset All; the exact count is pinned so a silently
    # dropped action still fails here.
    assert len(actions) == 12
    assert any("Sign In to last.fm" in action.name for action in actions[9:])
    assert "App Sounds Play On" in actions[0].name
    assert actions[1].name == "Slider Keys..."
    assert actions[2].name == "Speed Steps..."
    assert actions[3].name == "Fastest Speed..."
    assert actions[4].on_click == frame._reset_all_sound_enhancements
    assert "Data Fol" in actions[5].name
    assert "Release Channel" in actions[6].name
    assert "cookies.t&xt" in actions[7].name
    assert "My Media Player" in actions[8].name
    assert actions[8].group == "Windows and your files"
