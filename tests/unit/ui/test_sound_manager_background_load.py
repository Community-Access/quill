"""The first sound pack can load on a worker without losing or reordering anything."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from quill.ui import sound_manager


def _settings(**changes):
    values = {"sound_enabled": True, "sound_pack_path": "", "sound_volume": 80}
    return SimpleNamespace(**{**values, **changes})


@pytest.fixture
def held(monkeypatch):
    """Hold the worker at the start of its read until the test lets it go."""
    go = threading.Event()
    real = sound_manager._SoundManager._load_pack

    def load(self, *args):
        if threading.current_thread().name == "quill-sound-pack-load":
            assert go.wait(10)
        real(self, *args)

    monkeypatch.setattr(sound_manager._SoundManager, "_load_pack", load)
    yield go
    go.set()
    sound_manager.shutdown()


def test_init_returns_before_the_pack_is_read_and_cues_are_just_silent(held) -> None:
    sound_manager.init(_settings(), load_in_background=True)
    assert not sound_manager._manager.player.loaded_event_ids()
    sound_manager.post_sound("save")
    held.set()
    assert sound_manager.get_loaded_events()


def test_the_background_pack_is_the_same_pack(held) -> None:
    held.set()
    sound_manager.init(_settings(indent_tone_scale="diatonic"), load_in_background=True)
    background = sound_manager.get_loaded_events()
    sound_manager.init(_settings(indent_tone_scale="diatonic"))
    assert background == sound_manager.get_loaded_events()


def test_a_change_made_while_loading_wins(held) -> None:
    sound_manager.init(_settings(), load_in_background=True)
    threading.Timer(0.1, held.set).start()
    sound_manager.on_settings_changed(_settings(sound_events_disabled="save"))
    assert sound_manager.is_event_switched_off("save")
    assert sound_manager.get_loaded_events()
