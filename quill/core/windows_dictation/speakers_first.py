"""Find speakers, speakers first: the newer model runs before the words.

With Find speakers on and the Nemotron-3 model ready
(:func:`~quill.core.windows_dictation.speakers_nemotron.nemotron_ready`),
:class:`~quill.core.windows_dictation.file_transcribe.FileTranscriber` hands
the recording here first (speaker-finding-nemotron-prd.md, section 5):

1. the whole recording is decoded once and kept as one array;
2. :func:`quill.core.transcription.sortformer.diarize` marks who is talking
   in every 10 ms, and, when the person said how many people speak,
   :func:`~quill.core.transcription.sortformer.merge_to_count` joins the
   closest voices down to that many;
3. the words then run over the same array, and every phrase the voice
   detector finds is cut where the speaker changes
   (:func:`~quill.core.transcription.sortformer.speaker_pieces`), so each
   piece is recognised already belonging to one person -- a change in the
   middle of a sentence lands where it was said, not at the next pause;
4. the finished transcript is labelled from those pieces, exactly, by
   :func:`~quill.core.windows_dictation.file_speakers.label_transcript`
   without the older model's cleanup (it would undo a quick "yes" that this
   model hears correctly).

The older pair stays as the path when this model is not here. When this model
fails part way, the words still run and the transcript says why it has no
labels; nothing is ever lost to speaker finding. wx-free; numpy and
onnxruntime are imported only when the step runs.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

from quill.core.transcription.speakers import VoiceSpan
from quill.core.windows_dictation.audio_file import RATE
from quill.core.windows_dictation.file_speakers import FINDING_SPEAKERS, ONE_VOICE
from quill.core.windows_dictation.file_transcript import FileTranscript

__all__ = [
    "FIRST_SHARE",
    "NEWER_MODEL_FAILED",
    "TRANSCRIBING",
    "SpeakersFirst",
    "begin_speakers_first",
]

#: The share of the progress the speakers take, before the words. Measured
#: 2026-12-16: about 3 minutes an hour for the speakers against 10 to 20 for
#: the local engines' words.
FIRST_SHARE = 0.2
#: The stage said when the words begin, after the speakers.
TRANSCRIBING = "Transcribing"
#: Said (as the transcript's notice) when the newer model stops with an error.
NEWER_MODEL_FAILED = (
    "Speakers were not found: the speaker finding model stopped with an error. The words are kept."
)
#: The decoded recording is handed to the words in pieces this long.
_REPLAY_SAMPLES = RATE * 30

_log = logging.getLogger(__name__)

Progress = Callable[[float | None, float], None]


@dataclass
class _Cut:
    """A segmenter whose phrases are cut where the speaker changes; each
    piece carries its slot as ``Segment.speaker``."""

    inner: Any
    leaders: Any
    spans: list[VoiceSpan]

    def accept(self, samples: Any) -> list[Any]:
        return self._cut(self.inner.accept(samples))

    def finish(self) -> list[Any]:
        return self._cut(self.inner.finish())

    def _cut(self, segments: list[Any]) -> list[Any]:
        from quill.core.transcription.sortformer import speaker_pieces
        from quill.core.windows_dictation.file_segments import Segment

        out: list[Any] = []
        for segment in segments:
            pieces = speaker_pieces(segment.start / RATE, segment.end / RATE, self.leaders)
            for begin, end, slot in pieces:
                a = max(0, int(round(begin * RATE)) - segment.start)
                b = min(len(segment.samples), int(round(end * RATE)) - segment.start)
                if b <= a:
                    continue
                piece = Segment(segment.start + a, segment.samples[a:b], slot)
                out.append(piece)
                if slot >= 0:
                    self.spans.append((piece.start / RATE, piece.end / RATE, slot))
        return out


@dataclass
class SpeakersFirst:
    """What the speakers step leaves for the words: the recording, the cut,
    and how to label the transcript at the end."""

    samples: Any
    #: The slot leading each 10 ms frame (-1 nobody), after any merge; None
    #: when the model failed (the words run uncut and the notice says why).
    leaders: Any
    keep_at_least: int = 0
    notice: str = ""
    #: Where the words' progress starts.
    done: float = FIRST_SHARE
    spans: list[VoiceSpan] = field(default_factory=list)

    def blocks(self) -> Iterator[Any]:
        for start in range(0, len(self.samples), _REPLAY_SAMPLES):
            yield self.samples[start : start + _REPLAY_SAMPLES]

    def cut(self, segmenter: Any) -> Any:
        if self.leaders is None:
            return segmenter
        return _Cut(segmenter, self.leaders, self.spans)

    def label(self, transcript: FileTranscript) -> FileTranscript:
        from quill.core.windows_dictation.file_speakers import _with_notice, label_transcript

        self.samples = None  # the words are done with it
        if self.notice:
            return _with_notice(transcript, self.notice)
        if not transcript.paragraphs:
            return transcript
        labelled = label_transcript(
            transcript, self.spans, keep_at_least=self.keep_at_least, cleanup=False
        )
        return labelled if labelled.speakers else _with_notice(transcript, ONE_VOICE)


def _decode(source: Any, check: Callable[[], None]) -> Any:
    import numpy as np

    from quill.core.windows_dictation.file_transcribe import _blocks

    kept: list[Any] = []
    for block in _blocks(source):
        check()
        kept.append(np.asarray(block, dtype=np.float32))
    return np.concatenate(kept) if kept else np.zeros(0, dtype=np.float32)


def _open_real() -> Any:
    from quill.core.transcription.sortformer import open_session
    from quill.core.windows_dictation.speakers_nemotron import nemotron_folder

    return open_session(nemotron_folder())


def begin_speakers_first(
    job: Any,
    diarizer: Any,
    source: Any,
    progress: Progress | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    check: Callable[[], None] = lambda: None,
    stage: Callable[[str], None] | None = None,
    *,
    ready: Callable[[], bool] | None = None,
    opener: Callable[[], Any] = _open_real,
    run: Callable[..., Any] | None = None,
) -> SpeakersFirst | None:
    """The speakers step, or ``None`` when it does not apply: Find speakers
    off, a test's own diarizer, or the newer model not ready (the older pair
    then runs after the words, as before).

    *check()* raises the caller's "stopped"; a failure of the model itself
    is never raised -- it becomes the transcript's notice."""
    if not job.find_speakers or diarizer is not None:
        return None
    if ready is None:
        from quill.core.windows_dictation.speakers_nemotron import nemotron_ready

        ready = nemotron_ready
    if not ready():
        return None
    if stage is not None:
        stage(FINDING_SPEAKERS)
    check()
    samples = _decode(source, check)
    seconds = len(samples) / RATE
    last = [-1]

    def report(fraction: float) -> None:
        overall = FIRST_SHARE * min(1.0, fraction)
        if progress is not None and int(overall * 100) != last[0]:
            last[0] = int(overall * 100)
            progress(overall, seconds)

    report(0.0)
    plan = SpeakersFirst(samples, None, keep_at_least=job.speaker_count)
    try:
        from quill.core.transcription import sortformer

        found = (run or sortformer.diarize)(samples, opener(), should_stop=cancelled, report=report)
        check()
        if found is None:  # stopped between chunks, yet not by the person
            raise RuntimeError("the speaker step stopped without being asked")
        leaders = sortformer.dominant(found.probs)
        plan.leaders = sortformer.merge_to_count(leaders, found, job.speaker_count)
    except Exception as error:  # noqa: BLE001 - a failed optional step never loses the words
        check()  # a stop is a stop, not a failure
        _log.warning("speaker finding (newer model) failed: %s", type(error).__name__)
        plan.notice = NEWER_MODEL_FAILED
    if stage is not None:
        stage(TRANSCRIBING)
    return plan
