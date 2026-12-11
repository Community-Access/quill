"""Hear the broadcast: what listeners hear, played on a chosen output (drop.md G3).

The monitor is one more *public* output of the stream mixer, so it is exactly
what goes out: silent while Mute everything public is on, and never the saved
copy's unmuted sound. Like every output it is fed through its own bounded
queue and thread (``BlockWriter``), so a slow or stalled sound card can drop
its own sound but never hold up the mix, the servers or the saved copy.

The device is chosen by name and never falls back to another one: speakers
next to an open microphone feed back, so it plays only where the presenter
said. A short queue keeps it close to live; it is still a little behind,
because it is the mix, not the microphone.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from quill.platform.windows.live_stream_mix import BLOCK, CHANNELS, RATE, BlockWriter

logger = logging.getLogger(__name__)

__all__ = ["BroadcastMonitor", "find_output", "list_outputs"]

#: Preferred host APIs, best first: WASAPI keeps the delay short.
_APIS = ("Windows WASAPI", "Windows DirectSound", "MME")
#: About a quarter of a second of sound may wait for the card.
_QUEUE_BLOCKS = 12


def _sd() -> Any:
    import sounddevice as sd

    return sd


def list_outputs() -> list[str]:
    """Output devices by name, one per name, for the chooser."""
    try:
        from quill.platform.windows.audio_routing import RENDER, list_devices

        names = [device.name for device in list_devices(RENDER)]
    except Exception:  # noqa: BLE001 - PortAudio's list is the fallback
        names = []
    if names:
        return names
    try:
        sd = _sd()
        found: list[str] = []
        for device in sd.query_devices():
            name = str(device["name"]).strip()
            if int(device["max_output_channels"]) > 0 and name not in found:
                found.append(name)
        return found
    except Exception:  # noqa: BLE001 - no sound stack is an empty list
        return []


def find_output(name: str) -> list[tuple[int, str]]:
    """PortAudio ``(index, host API)`` pairs for the output *name*, best first.

    MME cuts names at 31 characters, so a cut name matches only when exactly
    one full name begins with it. Never a different device.
    """
    sd = _sd()
    apis = [str(api["name"]) for api in sd.query_hostapis()]
    matches = []
    for index, device in enumerate(sd.query_devices()):
        if int(device["max_output_channels"]) < 1:
            continue
        api = apis[int(device["hostapi"])]
        if api not in _APIS:
            continue
        found = str(device["name"]).strip()
        exact = found == name
        cut = len(found) == 31 and name.startswith(found)
        if exact or cut:
            matches.append((index, api))
    return sorted(matches, key=lambda pair: _APIS.index(pair[1]))


class BroadcastMonitor:
    """The public mix, played on one named output device."""

    def __init__(self, device: str, *, open_stream: Callable[[str], Any] | None = None) -> None:
        self.device = device
        self._open_stream = open_stream or self._open
        self._stream: Any = None
        self._out: BlockWriter | None = None

    def _open(self, device: str) -> Any:
        sd = _sd()
        problem = f"the output {device} is not connected"
        for index, api in find_output(device):
            extra = None
            if api == "Windows WASAPI":
                try:
                    extra = sd.WasapiSettings(auto_convert=True)
                except TypeError:  # an older sounddevice: shared mode at its own rate
                    extra = None
            try:
                stream = sd.RawOutputStream(
                    samplerate=RATE,
                    channels=CHANNELS,
                    dtype="int16",
                    device=index,
                    blocksize=BLOCK,
                    extra_settings=extra,
                )
                stream.start()
                return stream
            except Exception as error:  # noqa: BLE001 - PortAudio raises several types
                problem = str(error) or type(error).__name__
        raise OSError(problem)

    def start(self) -> str:
        """Open the device and start playing; ``""`` once playing, else why not."""
        try:
            self._stream = self._open_stream(self.device)
        except Exception as error:  # noqa: BLE001 - said, never raised into the show
            return str(error) or type(error).__name__
        self._out = BlockWriter(
            "stream-monitor-writer",
            self._play,
            capacity=_QUEUE_BLOCKS,
            # A late card loses its own sound only: nothing else waits for it.
            on_overflow=lambda: logger.debug("The broadcast monitor fell behind"),
        )
        return ""

    def _play(self, block: bytes) -> None:
        stream = self._stream
        if stream is not None:
            stream.write(block)

    def put(self, block: bytes) -> None:
        out = self._out
        if out is not None:
            out.put(block)

    def close(self) -> None:
        out, self._out = self._out, None
        if out is not None:
            out.close(drain=False, timeout=2)
        stream, self._stream = self._stream, None
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:  # noqa: BLE001 - closing must never stop the show
                pass
