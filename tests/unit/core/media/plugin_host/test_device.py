"""The helper's sound card: chosen, the Windows default followed, a lost card reopened.

A fake ``sounddevice`` stands in: a device list that can change (as PortAudio's
does when it is reinitialised), streams that can fail, and a clock the test moves.
"""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.media.plugin_host.device import (
    DEFAULT_POLL_SECONDS,
    LOST_SECONDS,
    OutputKeeper,
    find_device,
)


class FakeStream:
    def __init__(self, sd: FakeSd, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.active = False
        self.stopped = True
        self.closed = False
        self.latency = 0.01
        self._sd = sd

    def start(self) -> None:
        if self._sd.fail_open:
            raise OSError("Error opening OutputStream: Device unavailable")
        self.active, self.stopped = True, False

    def stop(self) -> None:
        self.active, self.stopped = False, True

    def close(self) -> None:
        self.closed = True


class FakeSd:
    """Two host APIs, WASAPI listing the cards it was last initialised with."""

    def __init__(self) -> None:
        self.cards = [("Speakers (Realtek)", 48000), ("Headphones (USB)", 44100)]
        self.default = 0
        self.listed = list(self.cards)  # what PortAudio saw at initialisation
        self.listed_default = 0
        self.streams: list[FakeStream] = []
        self.reinitialised = 0
        self.fail_open = False

    def query_hostapis(self, index: int | None = None) -> Any:
        apis = [
            {"name": "MME", "devices": [], "default_output_device": -1},
            {
                "name": "Windows WASAPI",
                "devices": list(range(len(self.listed))),
                "default_output_device": self.listed_default,
            },
        ]
        return apis if index is None else apis[index]

    def query_devices(self, index: int) -> dict[str, Any]:
        name, rate = self.listed[index]
        return {
            "name": name,
            "hostapi": 1,
            "max_output_channels": 2,
            "default_samplerate": rate,
        }

    def WasapiSettings(self, exclusive: bool = False) -> str:  # noqa: N802 - sounddevice's name
        return "wasapi"

    def OutputStream(self, **kwargs: Any) -> FakeStream:  # noqa: N802
        stream = FakeStream(self, **kwargs)
        self.streams.append(stream)
        return stream

    def _terminate(self) -> None:
        pass

    def _initialize(self) -> None:
        self.reinitialised += 1
        self.listed = list(self.cards)
        self.listed_default = self.default


class Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


def _keeper(sd: FakeSd, clock: Clock, default: list[str] | None = None) -> OutputKeeper:
    names = default if default is not None else ["Speakers (Realtek)"]
    return OutputKeeper(
        sd, lambda *_a: None, blocksize=480, default_name=lambda: names[0], clock=clock
    )


def test_find_device_by_name_or_the_default() -> None:
    sd = FakeSd()
    assert find_device(sd, "headphones (usb)") == (1, True)
    assert find_device(sd, "") == (0, True)
    assert find_device(sd, "Gone") == (0, False)


def test_opening_names_the_card_and_takes_its_rate() -> None:
    sd = FakeSd()
    keeper = _keeper(sd, Clock())
    keeper.open("Headphones (USB)")
    assert (keeper.name, keeper.rate, keeper.matched) == ("Headphones (USB)", 44100, True)
    assert sd.streams[-1].kwargs["samplerate"] == 44100
    keeper.open("")
    assert keeper.name == "Speakers (Realtek)" and keeper.rate == 48000
    assert sd.streams[0].closed  # the old stream is closed first
    assert sd.reinitialised == 1  # and the device list read again


def test_a_new_windows_default_is_followed_when_player_uses_the_default() -> None:
    sd, clock = FakeSd(), Clock()
    names = ["Speakers (Realtek)"]
    keeper = _keeper(sd, clock, names)
    keeper.open("")
    cb = 0
    for _ in range(3):  # callbacks moving, default unchanged: stay
        clock.now += 0.2
        cb += 10
        assert keeper.reason_to_move(cb, in_callback=False) == ""
    names[0] = "Headphones (USB)"
    sd.default = 1
    clock.now += DEFAULT_POLL_SECONDS
    cb += 10
    assert keeper.reason_to_move(cb, in_callback=False) == "default"
    keeper.open(keeper.want)
    assert keeper.name == "Headphones (USB)" and keeper.rate == 44100


def test_a_chosen_card_ignores_the_windows_default() -> None:
    sd, clock = FakeSd(), Clock()
    names = ["Speakers (Realtek)"]
    keeper = _keeper(sd, clock, names)
    keeper.open("Headphones (USB)")
    names[0] = "Speakers (Realtek)"
    clock.now += DEFAULT_POLL_SECONDS * 2
    assert keeper.reason_to_move(5, in_callback=False) == ""


def test_an_injected_stream_error_is_a_lost_card() -> None:
    sd, clock = FakeSd(), Clock()
    keeper = _keeper(sd, clock)
    keeper.open("")
    assert keeper.reason_to_move(1, in_callback=False) == ""
    sd.streams[-1].active = False  # PortAudio stopped the stream: the card went away
    assert keeper.reason_to_move(2, in_callback=False) == "lost"


def test_stopped_callbacks_are_a_lost_card_but_a_stuck_plugin_is_not() -> None:
    sd, clock = FakeSd(), Clock()
    keeper = _keeper(sd, clock)
    keeper.open("")
    keeper.reason_to_move(7, in_callback=False)
    clock.now += LOST_SECONDS + 0.1
    # Inside a callback that never returns: a plugin hang, the Player's watchdog's job.
    assert keeper.reason_to_move(7, in_callback=True) == ""
    assert keeper.reason_to_move(7, in_callback=False) == "lost"


def test_a_card_that_cannot_open_raises_for_the_helper_to_report() -> None:
    sd = FakeSd()
    keeper = _keeper(sd, Clock())
    keeper.open("")
    sd.fail_open = True
    with pytest.raises(OSError, match="Device unavailable"):
        keeper.open("")
