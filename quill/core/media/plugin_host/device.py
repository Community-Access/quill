"""The plugin helper's sound card: open it, follow it, reopen it.

Runs inside the helper process only (it is handed ``sounddevice``; it never
imports it). Three things move a stream to another card, each with plugins and
the heard position kept:

* **Player chose a card** (its Audio Output Device): the ``device`` command.
* **Windows changed its default**, while Player uses the default: a poll of
  the current default's name, once a second (:attr:`OutputKeeper.default_name`,
  Core Audio in the helper, which is live where PortAudio's list is cached).
* **The card went away** (unplugged, disabled, its driver reset): the stream
  stops being active, or its callback count stops while no callback is running
  -- unlike a plugin stuck *inside* the callback, which reopening cannot cure
  and the Player's watchdog deals with.

PortAudio's device list is read once at start-up, so every reopen reinitialises
it first; a card plugged in since start-up is then found. A card whose rate
differs from the last one opens at its own rate, and :attr:`OutputKeeper.rate`
says so, so the decoder can follow.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

__all__ = [
    "DEFAULT_POLL_SECONDS",
    "LOST_SECONDS",
    "OutputKeeper",
    "find_device",
    "windows_default_name",
]

#: How often the Windows default is asked for, while Player uses the default.
DEFAULT_POLL_SECONDS = 1.0
#: Callbacks stopped this long, with none running, means the card went away.
#: Well inside the Player's watchdog (session.STALL_SECONDS), so a reopen
#: starts before Player would give up on the helper.
LOST_SECONDS = 0.6


def find_device(sd: Any, name: str) -> tuple[int, bool]:
    """The WASAPI output called *name* (True), or the default output (False)."""
    wanted = name.strip().casefold()
    default = -1
    for api in sd.query_hostapis():
        if "WASAPI" not in api["name"]:
            continue
        default = int(api["default_output_device"])
        if wanted:
            for index in api["devices"]:
                info = sd.query_devices(index)
                if info["max_output_channels"] > 0 and str(info["name"]).casefold() == wanted:
                    return int(index), True
    if default < 0:
        default = int(sd.default.device[1])
    return default, not wanted


class OutputKeeper:
    """The open output stream, the card it is on, and when to move it."""

    def __init__(
        self,
        sd: Any,
        callback: Callable[..., None],
        *,
        blocksize: int,
        fixed_rate: int = 0,
        default_name: Callable[[], str] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._sd = sd
        self._callback = callback
        self._blocksize = blocksize
        self._fixed_rate = fixed_rate
        self.default_name = default_name
        self._clock = clock
        self.stream: Any = None
        self.want = ""  # "" = follow Windows' default
        self.name = ""  # the card actually in use
        self.rate = 0
        self.matched = True
        self.latency_ms = 0.0
        self._opened_once = False
        self._last_cb = -1
        self._last_cb_at = 0.0
        self._next_default_at = 0.0

    def open(self, want: str) -> None:
        """Close any stream and open one on *want* ("" = the default). Raises on failure."""
        self.close()
        if self._opened_once:
            self._refresh_device_list()
        sd = self._sd
        device, matched = find_device(sd, want)
        info = sd.query_devices(device)
        rate = self._fixed_rate or int(info["default_samplerate"])
        api = sd.query_hostapis(info["hostapi"])
        extra = sd.WasapiSettings(exclusive=False) if "WASAPI" in str(api["name"]) else None
        stream = sd.OutputStream(
            samplerate=rate,
            blocksize=self._blocksize,
            device=device,
            channels=2,
            dtype="float32",
            latency="low",
            extra_settings=extra,
            callback=self._callback,
        )
        stream.start()
        self.stream = stream
        self._opened_once = True
        self.want = want.strip()
        self.name = str(info["name"])
        self.rate = rate
        self.matched = matched
        try:
            self.latency_ms = round(float(stream.latency) * 1000.0, 2)
        except (TypeError, ValueError):
            self.latency_ms = 0.0
        now = self._clock()
        self._last_cb, self._last_cb_at = -1, now
        self._next_default_at = now + DEFAULT_POLL_SECONDS

    def close(self) -> None:
        stream, self.stream = self.stream, None
        if stream is None:
            return
        for step in (stream.stop, stream.close):
            try:
                step()
            except Exception:  # noqa: BLE001, S110 - a card that vanished cannot be stopped
                pass

    def _refresh_device_list(self) -> None:
        # PortAudio lists devices once, at initialisation: reinitialise it so a
        # new default, or a card plugged in since, can be opened at all.
        terminate = getattr(self._sd, "_terminate", None)
        initialize = getattr(self._sd, "_initialize", None)
        if callable(terminate) and callable(initialize):
            try:
                terminate()
            finally:
                initialize()

    def reason_to_move(self, callbacks: int, *, in_callback: bool) -> str:
        """ "lost", "default" or "" -- asked a few times a second by the helper."""
        stream = self.stream
        if stream is None:
            return ""
        now = self._clock()
        if callbacks != self._last_cb:
            self._last_cb, self._last_cb_at = callbacks, now
        if not getattr(stream, "active", True):
            return "lost"
        if not in_callback and now - self._last_cb_at >= LOST_SECONDS:
            return "lost"
        if self.want or self.default_name is None or now < self._next_default_at:
            return ""
        self._next_default_at = now + DEFAULT_POLL_SECONDS
        try:
            default = self.default_name().strip()
        except Exception:  # noqa: BLE001 - no answer is no change
            return ""
        if default and default.casefold() != self.name.casefold():
            return "default"
        return ""


def windows_default_name() -> str:
    """The name of Windows' default playback device ("" when it cannot be read)."""
    try:
        from quill.platform.windows.audio_routing import list_devices
    except ImportError:
        return ""
    try:
        return next((d.name for d in list_devices() if d.is_default), "")
    except Exception:  # noqa: BLE001 - Core Audio unavailable: follow nothing
        return ""
