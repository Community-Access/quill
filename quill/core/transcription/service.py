"""One recording pipeline. Audio stays local unless a caller proves a cloud choice.

The queue retains its FileTranscript for the private copy and progress history.
Callers needing a document can use transcribe directly. Both paths recognize once,
and both use the same builder. Provider adapters live outside the engine so a
shared model cannot select the provider that called it.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import TYPE_CHECKING, Any

from quill.core.transcription.provider_bridge import chapter_pass as chapter_pass
from quill.core.transcription.provider_bridge import offline_file as offline_file
from quill.core.transcription.provider_bridge import select_local as select_local
from quill.core.transcription.provider_bridge import transcribe_provider as transcribe_provider

if TYPE_CHECKING:
    from pathlib import Path

    from quill.core.speech.provider import TranscriptionResult
    from quill.core.transcription.document import TranscriptDocument
    from quill.core.windows_dictation.audio_file import AudioSource
    from quill.core.windows_dictation.file_transcribe import FileJob, Recognize
    from quill.core.windows_dictation.file_transcript import FileTranscript


Progress = Callable[[float | None, float], None]
Cancel = Callable[[], bool]
Approval = Callable[["FileJob"], bool]


def _running() -> bool:
    return False


def recognize(
    job: FileJob,
    *,
    progress: Progress | None = None,
    cancelled: Cancel | None = None,
    stage: Callable[[str], None] | None = None,
    rewrite: Callable[[str], str] | None = None,
    opener: Callable[[Path], AudioSource] | None = None,
    approval: Approval | None = None,
    engine: Callable[[FileJob], tuple[Recognize, str]] | None = None,
) -> FileTranscript:
    """Keep the caller's job, cancellation and cloud authority local to this invocation."""
    from quill.core.windows_dictation.cloud_files import (
        SAFE_MODE_SENTENCE,
        is_cloud_model,
        safe_mode_on,
        supported_model,
    )
    from quill.core.windows_dictation.file_transcribe import (
        FileTranscribeError,
        FileTranscriber,
        TranscriptionCancelled,
    )

    stop = cancelled or _running
    if stop():
        raise TranscriptionCancelled("Transcription stopped.")
    if is_cloud_model(job.model):
        if safe_mode_on():
            raise FileTranscribeError(SAFE_MODE_SENTENCE)
        if not supported_model(job.model):
            raise FileTranscribeError("This cloud model is unavailable. Choose another model.")
        if approval is None or not approval(job):
            raise FileTranscribeError("This recording needs your permission.")

    worker = FileTranscriber(job, rewrite=rewrite)
    if opener is not None:
        worker.opener = opener
    if engine is not None:
        worker.engine = engine
    elif approval is not None and is_cloud_model(job.model):
        # Preparing a chapter can take time. Verify the original source and
        # account again at send time, never the temporary chapter WAV.
        from quill.core.windows_dictation.cloud_files_run import transcribe_whole
        from quill.core.windows_dictation.file_transcribe import _real_engine

        permitted = partial(approval, job)
        worker.whole_file = partial(transcribe_whole, permitted=permitted)
        worker.engine = partial(_real_engine, permitted=permitted)
    if progress is None and cancelled is None and stage is None:
        return worker.run()
    result: FileTranscript = run_transcriber(worker, progress, stop, stage)
    if stop():
        raise TranscriptionCancelled("Transcription stopped.")
    return result


def transcribe(
    job: FileJob,
    *,
    progress: Progress | None = None,
    cancelled: Cancel | None = None,
    stage: Callable[[str], None] | None = None,
    rewrite: Callable[[str], str] | None = None,
    approval: Approval | None = None,
) -> TranscriptDocument:
    """Turn a recording into timed turns and chapters, without writing a result file."""
    from quill.core.transcription.recording_result import structure

    raw = recognize(
        job, progress=progress, cancelled=cancelled, stage=stage, rewrite=rewrite, approval=approval
    )
    document, _cues = structure(raw, job.path.stem, job)
    return document


def local_result(job: FileJob) -> TranscriptionResult:
    """Feed local media review the original phrases, including pauses and labels."""
    from quill.core.windows_dictation.cloud_files import is_cloud_model

    if is_cloud_model(job.model):
        raise ValueError("Select an offline model for this recording.")
    return provider_result(
        recognize(job), "sherpa", job.model, "en" if job.translate else job.language
    )


def provider_result(
    transcript: FileTranscript, provider: str, model: str, language: str
) -> TranscriptionResult:
    """Keep timed, speaker-aware phrases when returning through an older adapter."""
    from quill.core.speech.provider import TranscriptionResult, TranscriptionSegment

    return TranscriptionResult(
        full_text=transcript.text(),
        segments=tuple(
            TranscriptionSegment(c.start_ms / 1000, c.end_ms / 1000, c.text, c.speaker)
            for c in transcript.cues()
        ),
        provider_id=provider,
        model_id=model,
        language=language,
        duration_seconds=transcript.audio_seconds,
        warnings=(transcript.notice,) if transcript.notice else (),
    )


def run_transcriber(
    transcriber: Any,
    progress: Callable[[float | None, float], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    stage: Callable[[str], None] | None = None,
) -> Any:
    """``transcriber.run(progress, cancelled, stage=stage)``, where *run* takes a stage.

    ``FileTranscriber.run`` gained ``stage`` with speaker finding; a build
    without it is asked the old way, and simply never reports a stage.
    """
    if stage is not None:
        import inspect

        try:
            takes_stage = "stage" in inspect.signature(transcriber.run).parameters
        except (TypeError, ValueError):
            takes_stage = False
        if takes_stage:
            return transcriber.run(progress, cancelled, stage=stage)
    return transcriber.run(progress, cancelled)
