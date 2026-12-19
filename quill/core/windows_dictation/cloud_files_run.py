"""Testing a cloud transcription service, and running one recording through it.

The verbs of :mod:`quill.core.windows_dictation.cloud_files`, split out under
GATE-11: :func:`check_service` is Set Up Cloud Transcription's Test button, and
:func:`transcribe_whole` is what Transcribe a Recording runs for Google Gemini
and Microsoft Azure, which take the whole recording at once. OpenAI keeps its
own path, a minute at a time (:func:`.file_transcribe.openai_engine`).

Every request leaves through the engines' own reviewed egress sites
(``gemini_transcribe_api._exchange``, ``azure_fast_transcribe._send`` and
``openai_transcribe.transcribe_phrase``); nothing here opens a connection of
its own. Every failure is one plain sentence in the company's name: a key it
did not accept, no credit, a recording too large, no connection, or too many
requests. Safe Mode refuses first.

wx-free and strict-typed; :data:`seams` lets tests replace each request.
"""

from __future__ import annotations

import io
import tempfile
import time
import wave
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from threading import Event
from typing import TYPE_CHECKING, Any

from quill.core.windows_dictation.cloud_files import (
    GEMINI,
    OPENAI,
    SAFE_MODE_SENTENCE,
    CloudFileError,
    CloudService,
    _azure_location,
    _check_location,
    _endpoint,
    _key_for,
    _remember,
    is_whole_file,
    safe_mode_on,
    service,
    service_for_model,
    supported_model,
    switched_off,
)

if TYPE_CHECKING:
    from quill.core.windows_dictation.file_transcript import FileTranscript

__all__ = [
    "CloudFileResult",
    "check_service",
    "failure_sentence",
    "run_whole_file",
    "seams",
    "transcribe_whole",
]

#: Google's Files API takes a file of up to 2 GB.
_GEMINI_MAX_BYTES = 2_000_000_000
#: Azure MAI-Transcribe-2 takes up to 200 keyword hints.
_MAI_PHRASES = 200


# -- Testing a service -----------------------------------------------------------


def _silence_wav(seconds: float = 3.0) -> bytes:
    """A short silent 16 kHz mono WAV: the smallest real request a service takes."""
    frames = int(16000 * seconds)
    out = io.BytesIO()
    with wave.open(out, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x00\x00" * frames)
    return out.getvalue()


def _clock() -> float:
    return time.monotonic()


@dataclass(slots=True)
class _Seams:
    """What :func:`check_service` calls, replaced in tests."""

    gemini: Callable[[str, bytes], None] | None = None
    openai: Callable[[str, bytes], None] | None = None
    azure: Callable[[str, str, Path], None] | None = None
    clock: Callable[[], float] = field(default=_clock)


seams = _Seams()


def _test_gemini(key: str, audio: bytes) -> None:
    from quill.core.speech.gemini_transcribe_api import (
        GeminiTranscribeClient,
        audio_part_inline,
        build_interaction_body,
    )

    client = GeminiTranscribeClient(key, max_attempts=2, timeout_s=60.0)
    body = build_interaction_body(audio_part_inline(audio, "audio/wav"), speakers=False)
    client.run(body, give_up_after_s=60.0)


def _test_openai(key: str, audio: bytes) -> None:
    import numpy as np

    from quill.core.windows_dictation.openai_models import REPLACEMENT
    from quill.core.windows_dictation.openai_transcribe import transcribe_phrase

    samples = np.frombuffer(audio[44:], dtype=np.int16).astype(np.float32) / 32768.0
    transcribe_phrase(key, REPLACEMENT, samples, timeout=60.0)


def _test_azure(key: str, location: str, path: Path) -> None:
    from quill.core.speech.azure_fast_transcribe import transcribe_fast

    transcribe_fast(path, key, _endpoint(location), diarize=False, duration_ms=3000)


def check_service(service_id: str, key: str = "", location: str = "") -> str:
    """Send three seconds of generated silence to *service_id* and say how it went.

    Only ever called when the person presses Test. *key* and *location* are
    what the window holds; empty means the saved ones. Returns the success
    sentence ("Google Gemini answered in 1.2 seconds. Your key works.");
    raises :class:`CloudFileError` with the plain reason otherwise.
    """
    if safe_mode_on():
        raise CloudFileError(SAFE_MODE_SENTENCE)
    found = service(service_id)
    secret = key.strip() or _key_for(service_id)
    if not secret:
        raise CloudFileError(f"Paste your {found.name} key first, then test it.")
    if any(c.isspace() for c in secret):
        raise CloudFileError("Paste a single key without spaces or line breaks.")
    _remember(secret)
    place = ""
    if found.needs_location:
        place = _check_location(location or _azure_location())
    audio = _silence_wav()
    started = seams.clock()
    try:
        if service_id == GEMINI:
            (seams.gemini or _test_gemini)(secret, audio)
        elif service_id == OPENAI:
            (seams.openai or _test_openai)(secret, audio)
        else:
            work = Path(tempfile.mkdtemp(prefix="quill_cloud_test_"))
            try:
                sample = work / "quill-test.wav"
                sample.write_bytes(audio)
                (seams.azure or _test_azure)(secret, place, sample)
            finally:
                for leftover in work.glob("*"):
                    leftover.unlink(missing_ok=True)
                work.rmdir()
    except CloudFileError:
        raise
    except Exception as error:  # noqa: BLE001 - every engine's failure is a sentence
        raise CloudFileError(failure_sentence(found, error)) from None
    took = max(0.0, seams.clock() - started)
    return f"{found.name} answered in {took:.1f} seconds. Your key works for transcription."


def _plain(error: BaseException) -> str:
    if error.args and isinstance(error.args[0], str) and error.args[0].strip():
        return error.args[0].strip()
    return str(error) or type(error).__name__


def failure_sentence(found: CloudService, error: BaseException) -> str:
    """The plain sentence for a failed request: bad key, no credit, too large,
    no connection or too many requests, in the company's own name."""
    name = type(error).__name__
    said = _plain(error)
    if name == "GeminiSafeMode":
        return SAFE_MODE_SENTENCE
    if name == "AzureKeyError":
        return (
            "Microsoft Azure did not accept the key, or the Speech resource has used up "
            "its allowance. Check Key 1, the region, and the resource's pricing tier in "
            "the Azure portal. Nothing was transcribed."
        )
    if name == "AzureRegionError":
        return (
            "Microsoft Azure could not find that Speech resource. Check the region or "
            "endpoint address on the resource's Keys and Endpoint page. Nothing was "
            "transcribed."
        )
    if name == "AzureRateError":
        return (
            "Microsoft Azure is limiting requests from this resource right now. Wait a "
            "minute and try again."
        )
    if name == "AzureSizeError":
        return (
            "This recording is too large for Microsoft Azure, which takes recordings "
            "shorter than 2 hours and smaller than 250 MB. Choose a shorter file."
        )
    if name == "AzureTimeoutError":
        return (
            "Microsoft Azure did not answer in time. Check the internet connection and try again."
        )
    if "could not be reached" in said.lower() or name in ("URLError", "ConnectionError"):
        return f"{found.name} could not be reached. Check the internet connection and try again."
    if name == "GeminiKeyRejected":
        return "Google Gemini did not accept the saved key. Check it in Choose Your AI."
    if name == "GeminiBusy":
        if "quota" in said.lower():
            return "Google Gemini reached its rate limit or its daily quota. Try again later."
        return "Google Gemini is busy. Wait a moment and try again."
    if name in ("GeminiTimeout", "TimeoutError"):
        return f"{found.name} did not answer in time. Check your connection and try again."
    if name == "GeminiEmptyAnswer":
        return "Google Gemini returned no words. Check the recording and language."
    if "8 hours" in said:
        return "For Google Gemini choose a recording up to 8 hours long."
    if name in ("ModelGoneError", "OpenAIDictationError"):
        if "key" in said.lower():
            return "Check your OpenAI key and model access in Use My Own AI Key."
        if "credit" in said.lower():
            return "Check your OpenAI balance and wait a minute before trying again."
    # Never echo unknown provider bodies or exception strings into Activity.
    return f"{found.name} could not transcribe this audio. Check the file and service settings."


# -- Running one recording -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CloudFileResult:
    """What a whole-file engine sent back: timed lines, possibly with speakers."""

    cues: tuple[Any, ...]  # TranscriptCue
    audio_seconds: float


Progress = Callable[["float | None", float], None]


def transcribe_whole(
    job: Any,
    progress: Progress | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    *,
    permitted: Callable[[], bool] | None = None,
) -> CloudFileResult:
    """Transcribe *job*'s recording with Google Gemini or Microsoft Azure. Blocking.

    *job* is a :class:`~quill.core.windows_dictation.file_transcribe.FileJob`.
    Raises :class:`CloudFileError` with a sentence on any failure, and
    ``TranscriptionCancelled`` when the person stops it.
    """
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled

    if safe_mode_on():
        raise CloudFileError(SAFE_MODE_SENTENCE)
    if cancelled():
        raise TranscriptionCancelled("Transcription stopped.")
    model_id = str(job.model)
    found = service_for_model(model_id)
    if found is None or not is_whole_file(model_id) or not supported_model(model_id):
        raise CloudFileError("Choose a supported speech model for this recording.")
    if switched_off(found.id):
        raise CloudFileError(f"Turn {found.name} back on in Set Up Cloud Transcription.")
    path = Path(job.path)
    if not path.is_file():
        raise CloudFileError(f"The recording was not found: {path.name}")
    key = _key_for(found.id)
    if not key:
        raise CloudFileError(
            f"{found.name} has no key saved on this computer. Open Set Up Cloud "
            "Transcription, in the AI menu's Accounts and Usage, and save one."
        )
    if progress is not None:
        progress(0.02, 0.0)
    location = "" if found.id == GEMINI else _azure_location()
    if permitted is not None and not permitted():
        raise CloudFileError("The recording or account changed. Approve it again before sending.")
    try:
        if found.id == GEMINI:
            return _run_gemini(job, path, key, progress, cancelled)
        return _run_azure(job, path, key, progress, cancelled, location)
    except (CloudFileError, TranscriptionCancelled):
        raise
    except Exception as error:  # noqa: BLE001 - every failure becomes a sentence
        if type(error).__name__ == "GeminiCancelled" or cancelled():
            raise TranscriptionCancelled("Transcription stopped.") from None
        raise CloudFileError(failure_sentence(found, error)) from None


def _run_gemini(
    job: Any,
    path: Path,
    key: str,
    progress: Progress | None,
    cancelled: Callable[[], bool],
) -> CloudFileResult:
    from quill.core.speech.gemini_transcribe import transcribe_file
    from quill.core.windows_dictation.gemini_speaker_match import OverlapMatcher

    if path.stat().st_size > _GEMINI_MAX_BYTES:
        raise CloudFileError(
            "This recording is too large for Google Gemini, which takes files of up to "
            "2 GB. Split it, or choose a model on this computer."
        )

    def heard(fraction: float, _message: str) -> None:
        if progress is not None:
            progress(max(0.02, min(0.99, fraction)), 0.0)

    result = transcribe_file(
        path,
        speakers=bool(getattr(job, "find_speakers", False)),
        language=str(getattr(job, "language", "") or ""),
        vocabulary=tuple(getattr(job, "keywords", ()) or ()),
        progress=heard,
        cancelled=cancelled,
        key=key,
        speaker_matcher=OverlapMatcher(cancelled),
    )
    cues = tuple(result.cues)
    end = max((cue.end_ms for cue in cues), default=0)
    return CloudFileResult(cues, end / 1000.0)


class _Cancellation(Event):
    """Let Azure poll a queue callback before uploads and during retry waits."""

    def __init__(self, check: Callable[[], bool]) -> None:
        super().__init__()
        self._check = check

    def is_set(self) -> bool:
        return self._check() or super().is_set()

    def wait(self, timeout: float | None = None) -> bool:
        deadline = None if timeout is None else time.monotonic() + timeout
        while not self.is_set():
            left = 0.1 if deadline is None else deadline - time.monotonic()
            if left <= 0:
                return self.is_set()
            super().wait(min(0.1, left))
        return True


def _run_azure(
    job: Any,
    path: Path,
    key: str,
    progress: Progress | None,
    cancelled: Callable[[], bool],
    location: str,
) -> CloudFileResult:
    from quill.core.speech import azure_fast_transcribe as azure
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled

    if not location:
        raise CloudFileError(
            "Microsoft Azure needs the region or address of your Speech resource. Open "
            "Set Up Cloud Transcription and save it."
        )
    duration_ms: int | None = None
    try:
        from quill.core.windows_dictation.audio_file import duration_of

        seconds = float(duration_of(path))
        duration_ms = int(seconds * 1000) if seconds > 0 else None
    except Exception:  # noqa: BLE001 - Azure says so itself when it is too long
        duration_ms = None
    endpoint = _endpoint(location)
    cancel = _Cancellation(cancelled)
    speakers = bool(getattr(job, "find_speakers", False))
    language = str(getattr(job, "language", "") or "auto")
    if str(job.model).startswith("azure_mai:"):
        phrases: Sequence[str] = tuple(getattr(job, "keywords", ()) or ())[:_MAI_PHRASES]
        cues = azure.transcribe_mai(
            path,
            key,
            endpoint,
            language=language,
            phrases=phrases,
            diarize=speakers,
            duration_ms=duration_ms,
            cancel=cancel,
        )
    else:
        locales = () if language == "auto" else (azure._fast_locale(language),)
        cues = azure.transcribe_fast(
            path,
            key,
            endpoint,
            locales=locales,
            diarize=speakers,
            duration_ms=duration_ms,
            cancel=cancel,
        )
    if cancelled():
        raise TranscriptionCancelled("Transcription stopped.")
    audio = (duration_ms or max((cue.end_ms for cue in cues), default=0)) / 1000.0
    if progress is not None:
        progress(0.99, audio)
    return CloudFileResult(tuple(cues), audio)


def run_whole_file(
    job: Any,
    rewrite: Callable[[str], str] | None,
    whole_file: Callable[..., CloudFileResult] | None,
    clock: Callable[[], float],
    progress: Progress | None,
    cancelled: Callable[[], bool],
) -> FileTranscript:
    """Run *job* through a whole-file engine and write its lines as a transcript.

    The lines go through the same tidying as every other engine's phrases --
    filler removal, My Words and Phrases, the composer -- and become paragraphs
    at a change of speaker, at a pause of two seconds or more, and at the next
    line after two minutes of unbroken talk. Returns a ``FileTranscript``;
    raises ``FileTranscribeError`` with the sentence on failure.
    """
    from quill.core.windows_dictation.file_transcribe import (
        _LONGEST_PARAGRAPH,
        PARAGRAPH_PAUSE,
        FileTranscribeError,
        TranscriptionCancelled,
        _Writer,
        clamp_phrases,
        plain,
    )

    started = clock()
    try:
        result = (whole_file or transcribe_whole)(job, progress, cancelled)
    except CloudFileError as error:
        raise FileTranscribeError(plain(error)) from None
    writer = _Writer(job, rewrite)
    last_end: float | None = None
    paragraph_from = 0.0
    for cue in result.cues:
        if cancelled():
            raise TranscriptionCancelled("Transcription stopped.")
        start, end = cue.start_ms / 1000.0, max(cue.start_ms, cue.end_ms) / 1000.0
        if last_end is None:
            paragraph_from = start
        elif (
            cue.speaker != writer.speaker
            or start - last_end >= PARAGRAPH_PAUSE
            or start - paragraph_from >= _LONGEST_PARAGRAPH
        ):
            writer.break_paragraph()
            paragraph_from = start
        writer.speaker = cue.speaker
        writer.add(cue.text, start, end)
        last_end = end
    writer.break_paragraph()
    audio = result.audio_seconds or (last_end or 0.0)
    paragraphs = clamp_phrases(tuple(writer.paragraphs), audio)
    if progress is not None:
        progress(0.99, audio)
    from quill.core.windows_dictation.file_transcript import FileTranscript as Made
    from quill.core.windows_dictation.file_writer import commands_written_sentence

    said = commands_written_sentence(writer.commands_written)  # #3572
    return Made(paragraphs, audio, clock() - started, said)
