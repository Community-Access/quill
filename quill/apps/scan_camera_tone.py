"""Plays the camera's guiding tone (quill/io/scanning/guide_tone.py) as it is made.

Windows' built-in player, which Scan's other sounds use, plays whole clips
only: it cannot glide one sound into the next, and joining clips is exactly
the pulse heard in the first listening demo. So the tone streams through
python-sounddevice (PortAudio, MIT; the same library QUILL's dictation uses),
one short block at a time, from the synth.

Never fatal: with no sound device, or without sounddevice in the build,
:meth:`GuideTonePlayer.start` returns False and the camera window falls back to
the rising beeps, and says so.
"""

from __future__ import annotations

import logging
import time

from quill.io.scanning.guide_tone import RATE, GuideSynth, Target

_log = logging.getLogger(__name__)

#: Samples per block: about 23 ms, short enough that a new target is heard at once.
BLOCK = 1024


def sound_volume() -> float:
    """QUILL's sound volume setting, 0 to 1 (80 percent when it cannot be read)."""
    try:
        from quill.core.settings import load_settings

        return max(0, min(100, int(getattr(load_settings(), "sound_volume", 80)))) / 100
    except Exception:  # noqa: BLE001 - a setting that cannot be read is not a failure
        return 0.8


class GuideTonePlayer:
    def __init__(self, volume: float | None = None) -> None:
        self.synth = GuideSynth(volume=sound_volume() if volume is None else volume)
        self.stream = None

    @property
    def playing(self) -> bool:
        return self.stream is not None

    def start(self) -> bool:
        """Open the sound device and start the (silent) tone. False when it cannot."""
        if self.stream is not None:
            return True
        try:
            import sounddevice

            stream = sounddevice.OutputStream(
                samplerate=RATE, channels=2, dtype="float32", blocksize=BLOCK, callback=self._fill
            )
            stream.start()
        except Exception:  # noqa: BLE001 - no device, no library: fall back to the beeps
            _log.warning("The guiding tone could not start", exc_info=True)
            return False
        self.stream = stream
        try:
            device = sounddevice.query_devices(kind="output").get("name", "?")
        except Exception:  # noqa: BLE001 - the name is only for the log
            device = "?"
        _log.info(
            "The guiding tone started on %s (volume %d percent)", device, self.synth.volume * 100
        )
        return True

    def _fill(self, out, frames, _time, _status):
        try:
            out[:] = self.synth.render(frames)
        except Exception:  # noqa: BLE001 - never raise on the audio thread
            out.fill(0)

    def aim(self, target: Target | None) -> None:
        self.synth.aim(target)

    def duck(self, seconds: float) -> None:
        self.synth.duck(seconds)

    def stop(self) -> None:
        """Fade out, then close the device: stopping mid-tone would click."""
        stream, self.stream = self.stream, None
        if stream is None:
            return
        _log.info("The guiding tone stopped")
        self.synth.aim(None)
        time.sleep(0.25)
        try:
            stream.stop()
            stream.close()
        except Exception:  # noqa: BLE001 - closing a dead device is not an error
            _log.debug("The guiding tone did not close cleanly", exc_info=True)
