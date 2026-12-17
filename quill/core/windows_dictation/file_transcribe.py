"""Transcribe a Recording: a recording into text, in the background.

Local engines and OpenAI use the same 16 kHz decoder, Silero phrase
detector and composer as dictation. OpenAI receives about a minute of
speech per request. Gemini and Azure instead return timed cues for the
recording. All paths use the same paragraph writer and transcript type.

Spoken commands only run when explicitly requested. Local speaker finding
runs before recognition with the Nemotron-3 model (speakers_first.py); without
that model the words are kept and the notice says how to get it. For
whole-file services, speaker labels come with the timed lines. This
module is wx-free. Its engines, decoder and speaker finder can be replaced by
test doubles.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.core.transcription.recording_output import RecordingOutput
from quill.core.windows_dictation.audio_file import RATE, AudioSource, first_seconds, open_audio
from quill.core.windows_dictation.composer import compose
from quill.core.windows_dictation.editing import _CONTINUATIONS
from quill.core.windows_dictation.file_segments import Segment, Segmenter, silero_segmenter
from quill.core.windows_dictation.file_transcript import (
    FileTranscript,
    Paragraph,
    Phrase,
    clamp_phrases,
    timestamp,
)
from quill.core.windows_dictation.options import clean_phrase
from quill.core.windows_dictation.parser import Piece, RecognizedPhrase, parse, words_from_text
from quill.core.windows_dictation.vocabulary import Command, vocabulary_for
from quill.core.windows_dictation.whole_turns import (
    JOIN_GAP_SECONDS,
    PIECE_SECONDS,
    cut_point,
    share_words,
)

__all__ = [
    "PARAGRAPH_PAUSE",
    "FileJob",
    "FileTranscribeError",
    "FileTranscriber",
    "FileTranscript",
    "Paragraph",
    "Phrase",
    "Segment",
    "Segmenter",
    "TranscriptionCancelled",
    "done_sentence",
    "first_seconds",
    "plain",
    "timestamp",
]

#: A pause this long (seconds) starts a new paragraph.
PARAGRAPH_PAUSE = 2.0
#: After this much talk without a long pause, the next pause of any length does.
_LONGEST_PARAGRAPH = 120.0
#: OpenAI is sent this much speech at a time, at most: 60 s of 16 kHz 16-bit
#: WAV is under 2 MB, far inside its 25 MB limit, and short enough that a
#: failed request costs little to send again.
_CLOUD_UNIT_SECONDS = 60.0
#: Whisper with names, without speakers found, hears one voice up to this long
#: at a time (Whisper's window is 30 s). Measured on the 80-minute podcast (T12,
#: PRD 9b): Whisper small took 22 minutes rather than 37 phrase by phrase, wrote
#: the names as well or better, and its words came closer to large-v3-turbo's.
#: With speakers found it hears whole speaker turns instead (whole_turns.py).
_HINTED_UNIT_SECONDS = PIECE_SECONDS
#: Between joined phrases in one OpenAI request, at most this much quiet.
_JOIN_GAP_SECONDS = JOIN_GAP_SECONDS
_WORD = re.compile(r"[a-z0-9']+")
_GLUED_CURRENCY = re.compile(r"(?<=[a-z])(?=[$\u00a3\u20ac]\d)")


class FileTranscribeError(CodedError):
    """A recording could not be transcribed. The message is a sentence."""

    code = "QUILL-DICTATION-FILE-FAILED"


class TranscriptionCancelled(CodedError):
    """The person stopped the transcription."""

    code = "QUILL-DICTATION-FILE-CANCELLED"


@dataclass(frozen=True, slots=True)
class FileJob:
    """One recording and every choice the dialog made for it."""

    path: Path
    #: An engine id (``moonshine``, ``parakeet``...) or ``openai:<model>``.
    model: str
    language: str = "en"
    timestamps: bool = False
    obey_commands: bool = False
    remove_fillers: bool = False
    dash: str = "em"
    #: New document, cursor, review, episode or chapter.
    destination: str = "new"
    #: My Words and Phrases, for OpenAI's ``keywords``.
    keywords: tuple[str, ...] = ()
    #: Into English instead of the words said: multilingual Whisper only (D-26).
    translate: bool = False
    #: Find who spoke when, before the words (speakers_first.py); off for dictation.
    find_speakers: bool = False
    #: How many people speak, when known; 0 lets the clustering decide.
    speaker_count: int = 0
    output: RecordingOutput | None = None
    #: Words to listen for, for a model that takes names (hinted_engine.py).
    hint: str = ""

    @property
    def task(self) -> str:
        return "translate" if self.translate else "transcribe"


def plain(error: BaseException) -> str:
    """*error*'s sentence, without the ``[QUILL-...]`` code a coded error prints."""
    if error.args and isinstance(error.args[0], str) and error.args[0].strip():
        return error.args[0].strip()
    return str(error) or type(error).__name__


def done_sentence(name: str, transcript: FileTranscript) -> str:
    """``Transcribed meeting.mp3: 12 minutes, 1,804 words, in 3 minutes.``"""
    from quill.core.windows_dictation.file_models import spoken_length

    words = transcript.words
    if not words:
        return f"{name} was read to the end, but no speech was found in it."
    plural = "s" if words != 1 else ""
    took = spoken_length(transcript.elapsed_seconds)
    return (
        f"Transcribed {name}: {spoken_length(transcript.audio_seconds)}, "
        f"{words:,} word{plural}, in {took}."
    )


Recognize = Callable[[Any], str]


def local_engine(engine_id: str, language: str, task: str = "transcribe") -> tuple[Recognize, str]:
    """Return a local recognizer and disclose any fallback to the built-in engine."""
    from quill.core.windows_dictation.engines import DEFAULT_ENGINE
    from quill.core.windows_dictation.local_recognizer import _load, transcribe
    from quill.core.windows_dictation.model_catalog import downloadable

    notice = ""
    try:
        _load(engine_id, language, task)
    except Exception as error:
        if downloadable(engine_id) is None or task != "transcribe":
            raise FileTranscribeError(
                plain(error) or "The speech model could not be loaded."
            ) from error
        from quill.core.windows_dictation.model_loader import fallback_sentence

        notice = fallback_sentence(engine_id).replace("dictation is using", "this used")
        engine_id = DEFAULT_ENGINE
        try:
            _load(engine_id, language)
        except Exception as again:
            raise FileTranscribeError(plain(again)) from again
    chosen = engine_id
    return (lambda samples: transcribe(chosen, samples, language, task)), notice


def openai_engine(
    model: str,
    language: str,
    keywords: Sequence[str],
    *,
    credential: str | None = None,
    permitted: Callable[[], bool] | None = None,
) -> Recognize:
    """OpenAI's file transcription with the person's own key; one retry per piece."""
    from quill.core.windows_dictation.cloud_files import (
        openai_switched_off,
        safe_mode_on,
        supported_model,
    )
    from quill.core.windows_dictation.openai_models import cloud_problem, load_key
    from quill.core.windows_dictation.openai_transcribe import (
        ModelGoneError,
        OpenAIDictationError,
        transcribe_phrase,
    )

    if safe_mode_on() or not supported_model(f"openai:{model}") or openai_switched_off():
        raise FileTranscribeError("OpenAI file transcription is unavailable. Check cloud setup.")
    if credential is None:
        problem = cloud_problem()
        if problem:
            raise FileTranscribeError(problem)
        key = load_key()
    elif not credential.strip() or permitted is None:
        raise FileTranscribeError("Check the key and permission for this recording.")
    else:
        key = credential

    def recognise(samples: Any) -> str:
        for attempt in (1, 2):
            if (
                safe_mode_on()
                or openai_switched_off()
                or (permitted is not None and not permitted())
            ):
                raise FileTranscribeError("Cloud transcription is off. Nothing else was sent.")
            try:
                return transcribe_phrase(
                    key, model, samples, language=language, keywords=keywords, timeout=180.0
                )
            except ModelGoneError as error:
                raise FileTranscribeError(plain(error)) from None
            except OpenAIDictationError as error:
                if attempt == 2 or "key" in plain(error).lower():
                    raise FileTranscribeError(plain(error)) from None
        return ""

    return recognise


@dataclass
class _Writer:
    """The transcript as it grows: paragraphs, tidied the way dictation tidies."""

    job: FileJob
    rewrite: Callable[[str], str] | None = None
    paragraphs: list[Paragraph] = field(default_factory=list)
    _text: str = ""
    _start: float = 0.0
    #: Each phrase's written length, and its (start, end): a paragraph's text is
    #: exactly these pieces in order, so a phrase's text is its slice of it.
    _pieces_added: list[int] = field(default_factory=list)
    _times: list[tuple[float, float]] = field(default_factory=list)
    _auto_period: bool = False
    #: Who is speaking now, for an engine that names speakers.
    speaker: str = ""

    def break_paragraph(self) -> None:
        text = self._text.strip()
        if text:
            self.paragraphs.append(Paragraph(self._start, text, self._phrases(), self.speaker))
        self._text = ""
        self._pieces_added = []
        self._times = []
        self._auto_period = False

    def _phrases(self) -> tuple[Phrase, ...]:
        out, at = [], 0
        for size, (start, end) in zip(self._pieces_added, self._times, strict=True):
            piece, at = self._text[at : at + size].strip(), at + size
            if piece:
                out.append(Phrase(start, max(start, end), piece, self.speaker))
        return tuple(out)

    def add(self, heard: str, start: float, end: float, *, carry_on: bool = True) -> None:
        """One phrase's words. *carry_on* False keeps a full stop the engine
        wrote: within one recognised turn the punctuation is the engine's own,
        not a breath's."""
        # Parakeet's tokens join a currency sign to the word before it
        # ("about$12,000", measured 2026-10-05); a space puts it back.
        heard = _GLUED_CURRENCY.sub(" ", " ".join(heard.split()))
        if not heard:
            return
        if self.rewrite is not None:
            try:
                heard = " ".join(self.rewrite(heard).split()) or heard
            except Exception:  # noqa: BLE001 - a broken profile never stops a transcription
                pass
        phrase = clean_phrase(
            RecognizedPhrase(words_from_text(heard), text=heard),
            remove_fillers=self.job.remove_fillers,
            strip_punctuation=False,
            language=self.job.language,
        )
        if self.job.obey_commands:
            parsed = parse(phrase, vocabulary=vocabulary_for(self.job.language))
            if parsed.command is Command.SCRATCH:
                self._scratch()
                return
            if parsed.command is not None:
                return  # editing commands mean nothing in a recording
            pieces, auto = parsed.pieces, parsed.auto_period
        else:
            pieces = tuple(Piece(word.display) for word in phrase.words if word.display)
            last = pieces[-1].text if pieces else ""
            auto = last.endswith(".") and not last.endswith("..")
        if not pieces:
            return
        if not self._text:
            self._start = start
        if carry_on:
            pieces = self._carry_on(pieces)
        written = compose(
            pieces, before=self._text[-300:], dash=self.job.dash, close_paragraphs=True
        )
        if not written.strip():
            return
        self._text += written
        self._pieces_added.append(len(written))
        self._times.append((start, end))
        self._auto_period = auto

    def _carry_on(self, pieces: tuple[Piece, ...]) -> tuple[Piece, ...]:
        """Take back a full stop a breath put in, when this phrase continues it."""
        first = pieces[0]
        if not self._auto_period or first.mark is not None or not self._text.endswith("."):
            return pieces
        word = "".join(_WORD.findall(first.text.lower()))
        if word not in _CONTINUATIONS:
            return pieces
        self._text = self._text[:-1]
        if self._pieces_added:
            self._pieces_added[-1] -= 1
        lowered = first.text[:1].lower() + first.text[1:] if first.text != "I" else first.text
        return (Piece(lowered, first.mark, first.verbatim), *pieces[1:])

    def _scratch(self) -> None:
        if self._pieces_added:
            size = self._pieces_added.pop()
            self._times.pop()
            self._text = self._text[:-size] if size else self._text
            self._auto_period = False


@dataclass
class FileTranscriber:
    """Runs one :class:`FileJob`. Every heavy piece can be replaced for a test."""

    job: FileJob
    opener: Callable[[Path], AudioSource] = open_audio
    segmenter: Callable[[], Segmenter] = silero_segmenter
    #: ``(model, language, keywords) -> (recognise, notice)``; None picks the real engine.
    engine: Callable[[FileJob], tuple[Recognize, str]] | None = None
    rewrite: Callable[[str], str] | None = None
    clock: Callable[[], float] = time.monotonic
    #: ``(job, progress, cancelled) -> CloudFileResult`` for Google Gemini and
    #: Microsoft Azure, which take the whole recording; None is the real one.
    whole_file: Callable[..., Any] | None = None
    #: The speakers-first step (speakers_first.py); None is the real one.
    speakers_first: Callable[..., Any] | None = None

    def run(
        self,
        progress: Callable[[float | None, float], None] | None = None,
        cancelled: Callable[[], bool] = lambda: False,
        stage: Callable[[str], None] | None = None,
    ) -> FileTranscript:
        """Transcribe, calling *progress(fraction, seconds_heard)* now and then.

        With :attr:`FileJob.find_speakers`, speaker finding takes the first
        ``speakers_first.FIRST_SHARE`` of the fraction and the words the rest,
        and *stage* hears ``"Finding speakers"`` when that step begins.

        Raises :class:`TranscriptionCancelled` as soon as *cancelled* says so,
        and :class:`FileTranscribeError` (or ``AudioFileError``) with a sentence
        when something cannot be done.
        """
        episode = self.job.output.episode if self.job.output else None
        if self.job.destination == "chapter" or (episode and episode.start_ms is not None):
            from quill.core.podcasts.chapter_audio import chapter_recording

            if episode is None or episode.start_ms is None or episode.end_ms is None:
                raise FileTranscribeError("Choose the chapter again.")
            if cancelled():
                raise TranscriptionCancelled("Transcription stopped.")
            if stage:
                stage("Preparing chapter audio")
            with chapter_recording(self.job.path, episode.start_ms, episode.end_ms) as wav:
                if cancelled():
                    raise TranscriptionCancelled("Transcription stopped.")
                clip = replace(self, job=replace(self.job, path=wav))
                return clip._recording(progress, cancelled, stage)
        return self._recording(progress, cancelled, stage)

    def _recording(
        self,
        progress: Callable[[float | None, float], None] | None,
        cancelled: Callable[[], bool],
        stage: Callable[[str], None] | None,
    ) -> FileTranscript:
        from quill.core.windows_dictation.cloud_files import (
            is_cloud_model,
            is_whole_file,
            record_engine,
        )

        if is_whole_file(self.job.model):
            from quill.core.windows_dictation.cloud_files_run import run_whole_file

            transcript = run_whole_file(
                self.job, self.rewrite, self.whole_file, self.clock, progress, cancelled
            )
            record_engine(self.job.model)
            return transcript
        unloader: Any = None
        if self.engine is None and not is_cloud_model(self.job.model):
            # Dictation's loaded-model cache: kept while this runs, unloaded a
            # few minutes after the last user lets go (keep_up.IdleUnloader).
            from quill.core.windows_dictation.local_recognizer import _UNLOADER

            unloader = _UNLOADER
            unloader.busy()
        try:
            transcript = self._run(progress, cancelled, stage)
        finally:
            if unloader is not None:
                unloader.idle()
        record_engine(self.job.model)
        return transcript

    def _run(
        self,
        progress: Callable[[float | None, float], None] | None,
        cancelled: Callable[[], bool],
        stage: Callable[[str], None] | None = None,
    ) -> FileTranscript:
        started = self.clock()
        source = self.opener(self.job.path)
        recognise, notice = (self.engine or _real_engine)(self.job)
        from quill.core.windows_dictation.hinted_engine import takes_names

        cloud = self.job.model.startswith("openai:")  # a minute at a time
        limit = _CLOUD_UNIT_SECONDS if cloud else _HINTED_UNIT_SECONDS
        grouped = cloud or takes_names(self.job.model)  # one voice a unit

        def check() -> None:
            if cancelled():
                raise TranscriptionCancelled("Transcription stopped.")

        from quill.core.windows_dictation.speakers_first import begin_speakers_first

        first = (self.speakers_first or begin_speakers_first)(
            self.job, source, progress, cancelled, check, stage
        )
        segmenter = first.cut(self.segmenter()) if first else self.segmenter()
        # Whisper with names and speakers found: one whole speaker turn at a
        # time, cut at the widest pause near 28 s; times stay the phrases'.
        turns = grouped and not cloud and first is not None
        turn: list[tuple[Segment, bool]] = []  # each phrase, and whether a paragraph starts there
        writer = _Writer(self.job, self.rewrite)
        total = source.duration * RATE
        heard = 0
        reported = -1
        last_end: int | None = None
        paragraph_from = 0
        unit: list[Segment] = []
        base, share = (first.done, 1.0 - first.done) if first else (0.0, 1.0)

        def flush_unit() -> None:
            if not unit:
                return
            text = recognise(_joined(unit))
            check()
            writer.add(text, unit[0].start / RATE, unit[-1].end / RATE)
            unit.clear()

        def recognise_piece(count: int) -> None:
            piece = turn[:count]
            del turn[:count]
            text = recognise(_joined([segment for segment, _ in piece]))
            check()
            starts = [starts for _, starts in piece]
            shares = share_words(text, [len(segment.samples) for segment, _ in piece], starts)
            for index, ((segment, starts_here), words) in enumerate(
                zip(piece, shares, strict=True)
            ):
                if starts_here:
                    writer.break_paragraph()
                writer.add(words, segment.start / RATE, segment.end / RATE, carry_on=index == 0)

        def flush_turn() -> None:
            while turn:
                recognise_piece(cut_point([segment for segment, _ in turn]))

        def take(segment: Segment) -> None:
            nonlocal last_end, paragraph_from
            check()
            gap = (segment.start - last_end) / RATE if last_end is not None else 0.0
            long_talk = (segment.start - paragraph_from) / RATE >= _LONGEST_PARAGRAPH
            new_paragraph = last_end is not None and (gap >= PARAGRAPH_PAUSE or long_talk)
            if turns:
                if turn and turn[0][0].speaker != segment.speaker:
                    flush_turn()
                turn.append((segment, new_paragraph))
                if new_paragraph:
                    paragraph_from = segment.start
                last_end = segment.end
                # Recognise what fits once the turn is longer than one piece.
                segments = [held for held, _ in turn]
                while len(turn) > 1 and cut_point(segments) < len(turn):
                    recognise_piece(cut_point(segments))
                    segments = [held for held, _ in turn]
                return
            if grouped:
                unit_seconds = (segment.end - unit[0].start) / RATE if unit else 0.0
                switch = bool(unit) and unit[0].speaker != segment.speaker  # one voice a unit
                if new_paragraph or unit_seconds > limit or switch:
                    flush_unit()
            if new_paragraph:
                writer.break_paragraph()
                paragraph_from = segment.start
            last_end = segment.end
            if grouped:
                unit.append(segment)
                return
            writer.add(recognise(segment.samples), segment.start / RATE, segment.end / RATE)

        for block in first.blocks() if first else _blocks(source):
            check()
            heard += len(block)
            for segment in segmenter.accept(block):
                take(segment)
            if progress is not None:
                fraction = base + min(0.99, heard / total) * share if total > 0 else None
                step = int(fraction * 100) if fraction is not None else heard // (RATE * 60)
                if step != reported:
                    reported = step
                    progress(fraction, heard / RATE)
        for segment in segmenter.finish():
            take(segment)
        flush_turn()
        flush_unit()
        writer.break_paragraph()
        audio = source.duration or heard / RATE
        paragraphs = clamp_phrases(tuple(writer.paragraphs), audio)
        transcript = FileTranscript(paragraphs, audio, 0.0, notice)
        if first:
            transcript = first.label(transcript)
        elif self.job.find_speakers:
            from quill.core.windows_dictation.file_speakers import (
                _with_notice,
                speakers_missing_sentence,
            )

            # Nemotron is not here: the words are kept, and the notice says
            # how to get it. The earlier pair is never used (retired 2026-12-17).
            transcript = _with_notice(transcript, speakers_missing_sentence())
        return replace(transcript, elapsed_seconds=self.clock() - started)


def _blocks(source: AudioSource) -> Iterator[Any]:
    try:
        yield from source.blocks()
    except (TranscriptionCancelled, FileTranscribeError):
        raise
    except CodedError:
        raise
    except Exception as error:
        raise FileTranscribeError(
            f"{source.path.name} stopped being readable part way through: {error}"
        ) from error


def _joined(unit: list[Segment]) -> Any:
    """Several phrases as one piece of sound, with their pauses kept short."""
    import numpy as np

    parts: list[Any] = []
    previous: Segment | None = None
    for segment in unit:
        if previous is not None:
            gap = min(_JOIN_GAP_SECONDS, max(0.0, (segment.start - previous.end) / RATE))
            parts.append(np.zeros(int(gap * RATE), dtype=np.float32))
        parts.append(np.asarray(segment.samples, dtype=np.float32))
        previous = segment
    return np.concatenate(parts) if parts else np.zeros(0, dtype=np.float32)


def _real_engine(
    job: FileJob, *, permitted: Callable[[], bool] | None = None
) -> tuple[Recognize, str]:
    if job.model.startswith("openai:"):
        if job.translate:
            raise FileTranscribeError(
                "OpenAI writes the words said here; to translate into English, choose a "
                "multilingual Whisper model."
            )
        model = job.model.split(":", 1)[1]
        return openai_engine(model, job.language, job.keywords, permitted=permitted), ""
    from quill.core.windows_dictation.hinted_engine import HINTED_KIND, hinted_recogniser
    from quill.core.windows_dictation.model_catalog import downloadable

    hinted = downloadable(job.model)
    if hinted is not None and hinted.kind == HINTED_KIND:
        return hinted_recogniser(hinted, job.language, job.hint, task=job.task), ""
    return local_engine(job.model, job.language, job.task)
