"""Windows voice-preview playback. Each worker closes only its own MCI alias."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from uuid import uuid4

from quill.core.read_aloud import ReadAloudUnavailableError


def _send(command: str) -> tuple[int, str]:
    import ctypes

    buffer = ctypes.create_unicode_buffer(64)
    winmm = ctypes.windll.winmm  # type: ignore[attr-defined]
    result = int(winmm.mciSendStringW(command, buffer, len(buffer), None))
    return result, buffer.value


def play_mci_preview(
    path: Path,
    current: Callable[[], bool],
    *,
    send: Callable[[str], tuple[int, str]] = _send,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Play a WAV or MP3; a superseded worker closes its own device only."""
    if not current():
        return
    alias = f"quill_preview_{uuid4().hex}"
    kind = "waveaudio" if path.suffix.lower() == ".wav" else "mpegvideo"
    if '"' in str(path):
        raise ReadAloudUnavailableError("The preview file path could not be used.")
    code, _ = send(f'open "{path}" type {kind} alias {alias}')
    if code:
        raise ReadAloudUnavailableError(f"Windows could not open the voice preview (MCI {code}).")
    try:
        if not current():
            return
        code, _ = send(f"play {alias}")
        if code:
            raise ReadAloudUnavailableError(
                f"Windows could not play the voice preview (MCI {code})."
            )
        while current():
            code, state = send(f"status {alias} mode")
            if code:
                raise ReadAloudUnavailableError(
                    f"Windows could not read the voice preview status (MCI {code})."
                )
            if state.strip().lower() != "playing":
                return
            sleep(0.05)
    finally:
        send(f"close {alias}")


def play_file_preview(path: Path, current: Callable[[], bool]) -> None:
    """Play a local preview with cancellation on Windows or macOS."""
    import sys

    if sys.platform == "win32":
        play_mci_preview(path, current)
    elif sys.platform == "darwin":
        import subprocess

        if not current():
            return
        with subprocess.Popen(["/usr/bin/afplay", str(path)]) as player:  # noqa: S603
            try:
                while current() and player.poll() is None:
                    time.sleep(0.05)
            finally:
                if player.poll() is None:
                    player.terminate()
            if current() and player.wait():
                raise ReadAloudUnavailableError("macOS could not play the voice preview.")
    else:
        raise ReadAloudUnavailableError("Voice previews are unavailable on this platform.")
