"""Muting by turning the volume to zero, then pressing Mute, must bring sound back."""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui.radio.player_controller import RadioPlayerController


def _controller() -> tuple[RadioPlayerController, list[int]]:
    sent: list[int] = []
    controller = object.__new__(RadioPlayerController)
    controller._state = SimpleNamespace(volume_percent=60, muted=False)
    controller._engine = SimpleNamespace(set_volume=sent.append)
    controller._pre_mute_volume = 100
    controller._effective_volume = lambda: controller._state.volume_percent
    controller._notify = lambda: None
    return controller, sent


def test_unmuting_after_volume_zero_restores_the_earlier_level() -> None:
    controller, sent = _controller()
    controller.set_volume(0)
    assert controller._state.muted is True
    controller.toggle_mute()
    assert controller._state.muted is False
    assert controller._state.volume_percent == 60
    assert sent[-1] == 60
