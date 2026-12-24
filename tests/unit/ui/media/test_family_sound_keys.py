"""Shift+N and Alt+Shift+0, the family's sound keys (winamp.md part 4).

The same two keys mean the same thing in QUILL Player, Quill Radio's
recordings player and QUILL Cast's Now Playing: the shared map resolves them,
:class:`quill.ui.media.family_sound.FamilySoundMixin` runs them, and each
app's controller flips its own Night mode or sets its effects aside. QUILL
Player's own half is in ``tests/unit/apps/test_player_sound.py``.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.ui.media.family_readouts import FamilyReadoutsMixin
from quill.ui.radio import winamp_keys as wk


@pytest.mark.parametrize(
    ("key", "shift", "alt", "action"),
    [("N", True, False, wk.ACTION_NIGHT_MODE), ("0", True, True, wk.ACTION_EFFECTS_OFF)],
)
def test_the_sound_keys_mean_the_same_in_every_player(
    key: str, shift: bool, alt: bool, action: str
) -> None:
    assert wk.resolve_winamp_action(key, shift=shift, alt=alt) == action
    assert wk.resolve_player_action(key, shift=shift, alt=alt) == action
    assert wk.resolve_winamp_action(key) is None  # a bare N or 0 still passes through
    rows = dict(wk.keymap_rows())
    assert "Shift+N" in rows and "Alt+Shift+0" in rows


class _Controller:
    def __init__(self) -> None:
        self.night = False
        self.off = False

    def toggle_night_mode(self) -> bool:
        self.night = not self.night
        return self.night

    def toggle_effects_off(self) -> bool:
        self.off = not self.off
        return self.off


class _Host(FamilyReadoutsMixin):
    def __init__(self, controller: Any) -> None:
        self._controller = controller
        self.said: list[str] = []
        self._announce = self.said.append


def test_a_host_runs_both_keys_through_its_controller() -> None:
    controller = _Controller()
    host = _Host(controller)
    assert host._run_family_readout(wk.ACTION_NIGHT_MODE)
    assert host.said[-1] == "Night mode on" and controller.night
    assert host._run_family_readout(wk.ACTION_EFFECTS_OFF)
    assert host.said[-1] == "Effects off" and controller.off
    host._run_family_readout(wk.ACTION_EFFECTS_OFF)
    assert host.said[-1] == "Effects on"
    host._run_family_readout(wk.ACTION_NIGHT_MODE)
    assert host.said[-1] == "Night mode off"


def test_a_player_without_effects_says_so_rather_than_nothing() -> None:
    host = _Host(object())
    host._run_family_readout(wk.ACTION_NIGHT_MODE)
    assert "cannot use here" in host.said[-1]
    host._run_family_readout(wk.ACTION_EFFECTS_OFF)
    assert host.said[-1] == "There are no sound effects here to turn off."


def test_radio_flips_its_sound_enhancements_and_sets_them_aside() -> None:
    from quill.ui.radio.player_controller import RadioPlayerController

    controller = object.__new__(RadioPlayerController)
    applied: list[bool] = []
    controller._night_mode_enabled = False
    controller._optilab_exact_live = True  # asked for, yet Effects off still wins
    controller._apply_sound_change = lambda: applied.append(True)  # type: ignore[method-assign]
    assert controller.toggle_night_mode() is True and controller._night_mode_enabled
    assert controller.toggle_effects_off() is True
    assert controller._current_filter_graph() == ""  # everything set aside
    assert controller._exact_live_spec() is None
    assert controller.toggle_effects_off() is False
    assert len(applied) == 3


def test_cast_reloads_where_you_are_with_night_mode_or_without_effects() -> None:
    from quill.ui.podcasts.player_controller import PodcastPlayerController

    controller = object.__new__(PodcastPlayerController)
    controller._eq_bass_db = controller._eq_mid_db = controller._eq_treble_db = 0.0
    controller._compressor_enabled = False
    controller._smart_speed_enabled = False
    controller._channel_mode = "stereo"
    reloads: list[dict[str, Any]] = []
    controller.set_enhancement = lambda **kw: reloads.append(kw)  # type: ignore[method-assign]
    assert not controller._is_enhanced()
    assert controller.toggle_night_mode() is True
    assert controller._is_enhanced()  # Night mode alone goes through the relay
    assert controller.toggle_effects_off() is True
    assert not controller._is_enhanced()
    assert len(reloads) == 2 and reloads[0]["channel_mode"] == "stereo"
