"""A second output device: background station and mirror (xradio2 4.6, 4.7).

The rules are pure; the player is driven against a fake engine and fake
choosers, so no sound device is touched and no dialog opens.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.radio import second_output as rule
from quill.core.radio.favorites import RadioFavoritesStore
from quill.core.radio.models import RadioStation

# -- the rules ------------------------------------------------------------------


def test_background_volume_scales_with_the_main_volume() -> None:
    assert rule.scaled_volume(40, 100) == 40
    assert rule.scaled_volume(40, 50) == 20
    assert rule.scaled_volume(40, 80, main_muted=True) == 0


def test_background_pauses_with_the_main_player_and_comes_back() -> None:
    step = rule.follow(rule.BACKGROUND, main_state="PAUSED", main_url="a", main_volume=100)
    assert step.pause and step.volume == 40
    step = rule.follow(
        rule.BACKGROUND, main_state="PLAYING", main_url="a", main_volume=100, paused=True
    )
    assert step.resume


def test_background_keeps_playing_through_stop_and_station_changes() -> None:
    for state in ("STOPPED", "ERROR", "CONNECTING"):
        step = rule.follow(rule.BACKGROUND, main_state=state, main_url="b", main_volume=100)
        assert not (step.close or step.pause or step.load)


def test_mirror_follows_station_pause_and_stop() -> None:
    step = rule.follow(rule.MIRROR, main_state="PLAYING", main_url="a", main_volume=70)
    assert step.load == "a" and step.volume == 70
    step = rule.follow(
        rule.MIRROR, main_state="PLAYING", main_url="b", main_volume=70, playing_url="a"
    )
    assert step.load == "b"
    step = rule.follow(
        rule.MIRROR, main_state="PAUSED", main_url="b", main_volume=70, playing_url="b"
    )
    assert step.pause
    step = rule.follow(
        rule.MIRROR, main_state="STOPPED", main_url="b", main_volume=70, playing_url="b"
    )
    assert step.close


# -- the player -----------------------------------------------------------------


class _Engine:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def set_audio_device(self, name: str) -> None:
        self.calls.append(("device", name))

    def set_volume(self, percent: int) -> None:
        self.calls.append(("volume", percent))

    def load(self, url: str) -> bool:
        self.calls.append(("load", url))
        return True

    def play(self) -> None:
        self.calls.append(("play",))

    def pause(self) -> None:
        self.calls.append(("pause",))

    def close(self) -> None:
        self.calls.append(("close",))


def _state(name: str, url: str = "", volume: int = 100):
    station = RadioStation(name="Main", stream_url=url) if url else None
    return SimpleNamespace(
        state=SimpleNamespace(name=name), station=station, volume_percent=volume, muted=False
    )


def _app(engine: _Engine, monkeypatch):
    from quill.ui.radio import second_output_ui

    monkeypatch.setattr(
        "quill.ui.audio.output_routing.list_output_devices",
        lambda: [("wasapi/main", "Speakers"), ("wasapi/phones", "Headphones")],
    )
    store = RadioFavoritesStore()
    store.add(RadioStation(name="Rain Sounds", stream_url="https://rain.test/"))
    said: list[str] = []
    app = SimpleNamespace(
        frame=None,
        _radio_favorites=store,
        _radio_history=SimpleNamespace(output_device="wasapi/main"),
        _radio_controller=SimpleNamespace(state=_state("PLAYING", "https://main.test/", 50)),
        _announce=said.append,
        _second_engine_factory=lambda _parent, _device: engine,
        said=said,
    )
    return app, second_output_ui


def test_a_background_station_plays_on_the_other_device(monkeypatch) -> None:
    engine = _Engine()
    app, ui = _app(engine, monkeypatch)
    answers = iter([0, 0, 2])  # the favourite, the only other device, 40 percent

    ui.toggle_background(app, choose=lambda _p, _labels: next(answers), ask_yes_no=lambda _q: True)

    assert ("device", "wasapi/phones") in engine.calls
    assert ("load", "https://rain.test/") in engine.calls
    assert ("volume", 20) in engine.calls, "40 percent of a main volume of 50"
    assert app.said[-1].startswith("Rain Sounds is playing in the background on Headphones.")
    ui.follow(app, _state("PAUSED", "https://main.test/", 50))
    assert engine.calls[-1] == ("pause",)
    ui.follow(app, _state("STOPPED"))
    assert engine.calls[-1] == ("play",), "pause follows; a stop does not"


def test_choosing_it_again_offers_to_turn_it_off(monkeypatch) -> None:
    engine = _Engine()
    app, ui = _app(engine, monkeypatch)
    answers = iter([0, 0, 2])
    ui.toggle_background(app, choose=lambda _p, _l: next(answers), ask_yes_no=lambda _q: True)
    asked: list[str] = []

    ui.toggle_background(app, choose=lambda _p, _l: 0, ask_yes_no=lambda q: asked.append(q) or True)

    assert asked == ["The background station Rain Sounds is playing on Headphones. Turn it off?"]
    assert engine.calls[-1] == ("close",)
    assert app.said[-1] == "The background station Rain Sounds turned off."


def test_mirroring_plays_what_the_main_player_plays(monkeypatch) -> None:
    engine = _Engine()
    app, ui = _app(engine, monkeypatch)

    ui.toggle_mirror(app, choose=lambda _p, _l: 0, ask_yes_no=lambda _q: True)

    assert ("load", "https://main.test/") in engine.calls
    assert app.said[-1] == "Mirroring to Headphones. It follows the main player."
    ui.follow(app, _state("PLAYING", "https://next.test/", 50))
    assert engine.calls[-1] == ("load", "https://next.test/")
    ui.follow(app, _state("STOPPED"))
    assert engine.calls[-1] == ("close",)


def test_no_other_device_says_so(monkeypatch) -> None:
    engine = _Engine()
    app, ui = _app(engine, monkeypatch)
    monkeypatch.setattr(
        "quill.ui.audio.output_routing.list_output_devices", lambda: [("wasapi/main", "Speakers")]
    )
    ui.toggle_mirror(app, choose=lambda _p, _l: 0, ask_yes_no=lambda _q: True)
    assert app.said[-1] == "There is no other output device to send it to."
    assert engine.calls == []


def test_without_a_second_player_following_does_nothing() -> None:
    from quill.ui.radio import second_output_ui

    second_output_ui.follow(SimpleNamespace(), _state("PLAYING", "https://x.test/"))


@pytest.mark.parametrize("command", ["toggle_background", "toggle_mirror"])
@pytest.mark.parametrize("failure", ["factory", "device", "volume", "rejected", "load"])
def test_failed_start_is_off_and_retry_uses_a_fresh_engine(monkeypatch, command, failure):
    ready = _Engine()
    app, ui = _app(ready, monkeypatch)
    broken = Mock()

    def unavailable():
        return OSError("private driver details")

    if failure == "device":
        broken.set_audio_device.side_effect = unavailable()
    elif failure == "volume":
        broken.set_volume.side_effect = unavailable()
    elif failure == "load":
        broken.load.side_effect = unavailable()
    else:
        broken.load.return_value = False

    app._second_engine_factory = Mock(
        side_effect=[unavailable() if failure == "factory" else broken, ready]
    )
    toggle = getattr(ui, command)
    ask = Mock(return_value=True)
    toggle(app, choose=lambda *_: 0, ask_yes_no=ask)
    second = app._second_output
    assert not second.active and second.mode == rule.OFF
    assert not second.device and not second.device_label and not second.playing_url
    assert not second.paused and second.station is None
    assert second._engine is None
    assert "could not start" in app.said[-1].lower()
    assert all("private" not in message and "is playing" not in message for message in app.said)
    if failure != "factory":
        broken.close.assert_called_once()
        broken.terminate.assert_called_once()
    ui.follow(app, _state("PLAYING", "https://elsewhere.test"))
    assert app._second_engine_factory.call_count == 1
    toggle(app, choose=lambda *_: 0, ask_yes_no=ask)
    ask.assert_not_called()
    assert second.active and second._engine is ready and second.playing_url


def test_failed_setup_stays_off_even_when_teardown_raises(monkeypatch):
    broken = Mock()
    broken.set_audio_device.side_effect = OSError()
    broken.close.side_effect = OSError()
    broken.terminate.side_effect = OSError()
    app, ui = _app(broken, monkeypatch)
    ui.toggle_mirror(app, choose=lambda *_: 0)
    broken.terminate.assert_called_once()
    assert not app._second_output.active
    assert app._second_output._engine is None
    assert "could not start" in app.said[-1].lower()


def test_async_error_disables_only_the_failed_player_not_its_replacement(monkeypatch):
    from quill.ui.radio import mpv_radio_engine

    app, ui = _app(_Engine(), monkeypatch)
    app._second_engine_factory = None
    monkeypatch.setattr(mpv_radio_engine, "mpv_output_device_available", lambda: True)
    first, retry = Mock(), Mock()
    factory = Mock(side_effect=[first, retry])
    monkeypatch.setattr(mpv_radio_engine, "MpvRadioEngine", factory)
    ui.toggle_mirror(app, choose=lambda *_: 0)
    first_error = factory.call_args.kwargs["on_error"]
    assert app._second_output.active
    first_error("device disappeared")
    assert not app._second_output.active
    first.terminate.assert_called_once()
    assert app.said[-1].startswith("Playback on the second device stopped")
    ui.toggle_mirror(app, choose=lambda *_: 0)
    first_error("late failure")
    assert app._second_output.active
    assert app.said[-1].startswith("Mirroring to Headphones.")
    retry.terminate.assert_not_called()


def test_mirror_rejects_next_load_without_changing_main_player(monkeypatch):
    engine = Mock()
    engine.load.side_effect = [True, False]
    app, ui = _app(engine, monkeypatch)
    ui.toggle_mirror(app, choose=lambda *_: 0)
    main = app._radio_controller.state = _state("PLAYING", "https://next.test/")
    ui.follow(app, main)
    assert not app._second_output.active
    assert app._radio_controller.state is main
    engine.terminate.assert_called_once()
    assert "second device stopped" in app.said[-1]
