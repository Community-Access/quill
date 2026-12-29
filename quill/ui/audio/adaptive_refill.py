"""Bounded mpv refill for seekable HTTP audio, using Radio's cushion policy.

The caller polls only its current loaded item, not another transport. Opening,
seeking and deliberate pausing are not network underruns. No URL is retained.
"""

from __future__ import annotations

import ipaddress
import logging
from collections.abc import Callable
from typing import Protocol
from urllib.parse import urlsplit

from quill.core.radio import cushion

_log = logging.getLogger(__name__)


class RefillClient(Protocol):
    def get_flag(self, name: str) -> bool | None: ...

    def set_str(self, name: str, value: str) -> int: ...


def _direct_network_stream(path: str) -> bool:
    """The local enhancement relay may serve a downloaded file, not a network stream."""
    try:
        parsed = urlsplit(path)
        host = (parsed.hostname or "").rstrip(".")
        if parsed.scheme not in {"http", "https"} or not host or host == "localhost":
            return False
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return not host.rstrip(".").endswith(".localhost")
        mapped = getattr(address, "ipv4_mapped", None)
        return not (mapped or address).is_loopback
    except ValueError:
        return False


class AdaptiveRefill:
    def __init__(self, client: RefillClient, clock: Callable[[], float] | None = None) -> None:
        self._client = client
        self._policy = cushion.CushionPolicy() if clock is None else cushion.CushionPolicy(clock)
        self._active = False
        self._ready = False
        self._stalled = False
        self._buffering = False
        self._playing = False
        self._applied: float | None = None

    def open(self, path: str) -> None:
        """Reset on every new load, without changing local-file behavior."""
        was_active = self._active
        self._active = _direct_network_stream(path)
        self._policy.reset()
        self._ready = self._stalled = self._buffering = self._playing = False
        if self._active or was_active:
            self._apply(cushion.NORMAL_SECONDS)
        if not self._active:
            self._applied = None

    def interrupt(self) -> None:
        """Pause or seek: the next cache pause isn't evidence of an underrun."""
        self._ready = self._stalled = self._buffering = self._playing = False
        self._policy.interrupt()

    def poll(self) -> None:
        if not self._active:
            return
        try:
            paused = self._client.get_flag("pause")
            stalled = self._client.get_flag("paused-for-cache")
        except OSError:
            self.interrupt()
            return
        if paused is not False or stalled is None:
            self.interrupt()
            return
        self._playing = True
        self._buffering = stalled
        if not self._ready:
            if not stalled:
                self._ready = True
                self._policy.stall_ended()
            return
        if stalled and not self._stalled:
            self._apply(self._policy.stall_started())
        elif self._stalled and not stalled:
            self._policy.stall_ended()
        elif not stalled:
            self._apply(self._policy.tick())
        self._stalled = stalled

    def _apply(self, seconds: float | None) -> None:
        if seconds is None:
            return
        try:
            status = self._client.set_str("cache-pause-wait", cushion.mpv_value(seconds))
        except OSError:
            status = -1
        if status < 0:
            self._applied = None
            _log.warning("mpv refused cache-pause-wait (status %s)", status)
        else:
            self._applied = seconds

    def status(self) -> str:
        """Current state only; no URLs, claims about audible sound, or stale values."""
        if not self._active or not self._playing:
            return ""
        if self._buffering:
            state = "Buffering"
        elif self._applied is not None and self._applied > cushion.NORMAL_SECONDS:
            state = "Stream recovery"
        else:
            return ""
        if self._applied is None:
            return state + " (refill target unavailable)."
        return f"{state}: {self._applied:g}-second refill target."
