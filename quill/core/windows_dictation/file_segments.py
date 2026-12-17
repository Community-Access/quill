"""Transcribe a Recording's phrases: the voice detector fed a file.

:class:`Segment` is one phrase the detector found; :func:`silero_segmenter`
is dictation's Silero detector reading a decoded recording rather than a
microphone. Moved out of ``file_transcribe.py`` on 2026-12-16 so the
speakers-first step (speakers_first.py) could cut phrases without that module
outgrowing its size budget. wx-free; numpy and sherpa-onnx load on use.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

__all__ = ["Segment", "Segmenter", "silero_segmenter"]

#: The pause (seconds) that ends a phrase.
_PAUSE_SECONDS = 0.8
_WINDOW = 512  # Silero's window at 16 kHz


@dataclass(frozen=True, slots=True)
class Segment:
    """One phrase the voice detector found: where it starts, and its sound."""

    start: int  # in samples from the start of the recording
    samples: Any
    speaker: int = -1  # the newer speaker model's slot (speakers_first.py), -1 unknown

    @property
    def end(self) -> int:
        return self.start + len(self.samples)


class Segmenter(Protocol):
    def accept(self, samples: Any) -> list[Segment]: ...

    def finish(self) -> list[Segment]: ...


class _SileroSegmenter:
    """Dictation's voice detector, fed a file instead of a microphone."""

    def __init__(self, vad: Any) -> None:
        import numpy as np

        self._vad = vad
        self._pending = np.zeros(0, dtype=np.float32)

    def _drain(self) -> list[Segment]:
        import numpy as np

        out: list[Segment] = []
        while not self._vad.empty():
            front = self._vad.front
            out.append(Segment(int(front.start), np.asarray(front.samples, dtype=np.float32)))
            self._vad.pop()
        return out

    def accept(self, samples: Any) -> list[Segment]:
        import numpy as np

        data = np.concatenate([self._pending, np.asarray(samples, dtype=np.float32)])
        whole = data.size - data.size % _WINDOW
        for begin in range(0, whole, _WINDOW):
            self._vad.accept_waveform(data[begin : begin + _WINDOW])
        self._pending = data[whole:]
        return self._drain()

    def finish(self) -> list[Segment]:
        import numpy as np

        if self._pending.size:
            padded = np.zeros(_WINDOW, dtype=np.float32)
            padded[: self._pending.size] = self._pending
            self._vad.accept_waveform(padded)
            self._pending = np.zeros(0, dtype=np.float32)
        self._vad.flush()
        return self._drain()


def silero_segmenter() -> Segmenter:
    """The real voice detector (raises a sentence when its model is missing)."""
    from quill.core.windows_dictation.local_recognizer import _vad

    return _SileroSegmenter(_vad(_PAUSE_SECONDS))
