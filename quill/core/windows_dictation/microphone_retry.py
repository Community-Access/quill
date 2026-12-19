"""Manage the temporary microphone stream until the current listener accepts it."""

from collections.abc import Callable
from threading import Event
from typing import Any


def release_stream(stream: Any) -> None:
    if stream is not None:
        for step in (stream.stop, stream.close):
            try:
                step()
            except Exception:  # noqa: BLE001 - still close after a failed stop
                pass


def reconnect(
    stopped: Event, delay: float, open_stream: Callable[[], Any], accept: Callable[[Any], bool]
) -> bool:
    """Interrupt the retry delay on Stop and release unclaimed candidates."""
    while not stopped.wait(delay):
        stream = None
        try:
            stream = open_stream()
            if stopped.is_set():
                release_stream(stream)
                return False
            stream.start()
        except Exception:  # noqa: BLE001 - the device is still unavailable
            release_stream(stream)
            continue
        if accept(stream):
            return True
        release_stream(stream)
        return False
    return False
