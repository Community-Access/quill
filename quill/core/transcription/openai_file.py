"""Host-authorised OpenAI files use the recording engine, never a second uploader.

Only the selected key lives in the callback. It never enters a FileJob, a saved
profile or a progress event. Quillins supply a declaration, not an API client.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.error_codes import CodedError

if TYPE_CHECKING:
    from quill.core.transcription.service import Progress
    from quill.core.windows_dictation.file_transcript import FileTranscript


MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024  # 25 MB

SUPPORTED_AUDIO_EXTENSIONS = frozenset({
    ".mp3",
    ".mp4",
    ".m4a",
    ".wav",
    ".webm",
    ".ogg",
    ".flac",
    ".mpeg",
    ".mpga",
})


class TranscriptionError(CodedError):
    code = "QUILL-AI-TRANSCRIBE-FAILED"


class TranscriptionFileTooLargeError(TranscriptionError):
    pass


class TranscriptionFormatError(TranscriptionError):
    pass


class TranscriptionAuthError(TranscriptionError):
    pass


def _validate_file(path: Path) -> None:
    if not path.is_file():
        raise TranscriptionError(f"File not found: {path}")
    if path.stat().st_size > MAX_FILE_SIZE_BYTES:
        size_mb = path.stat().st_size / (1024 * 1024)
        raise TranscriptionFileTooLargeError(
            f"File is {size_mb:.1f} MB, exceeding the 25 MB cloud limit. "
            "Split the file and transcribe each part, or use local transcription."
        )
    if path.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
        raise TranscriptionFormatError(
            f"Unsupported audio format: {path.suffix}. "
            f"Supported: {', '.join(sorted(SUPPORTED_AUDIO_EXTENSIONS))}"
        )


def enabled() -> bool:
    """A profile or extension must respect global and recording-level opt-outs."""
    from quill.core.windows_dictation import cloud_files

    return not cloud_files.safe_mode_on() and not cloud_files.openai_switched_off()


def transcribe_file(
    path: Path,
    api_key: str,
    *,
    language: str | None = None,
    approved: Callable[[], bool] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
    progress: Progress | None = None,
    find_speakers: bool = False,
    translate: bool = False,
) -> FileTranscript:
    """Recognise the approved recording once. Recheck permission on every attempt."""
    from quill.core.transcription import service
    from quill.core.windows_dictation.cloud_file_consent import approval_scope
    from quill.core.windows_dictation.file_transcribe import (
        FileJob,
        Recognize,
        TranscriptionCancelled,
        openai_engine,
    )

    _validate_file(path)
    if translate:
        raise TranscriptionError(
            "To translate into English, choose a multilingual offline Whisper model."
        )
    if not api_key.strip():
        raise TranscriptionAuthError("No OpenAI API key configured.")
    job = FileJob(
        path, "openai:gpt-transcribe", language=language or "", find_speakers=find_speakers
    )
    scope = approval_scope(job, credential=api_key)

    def allowed() -> bool:
        return bool(
            scope
            and not cancelled()
            and enabled()
            and approved is not None
            and approved() is True
            and approval_scope(job, credential=api_key) == scope
        )

    def engine(current: FileJob) -> tuple[Recognize, str]:
        return openai_engine(
            current.model.split(":", 1)[1],
            current.language,
            current.keywords,
            credential=api_key,
            permitted=allowed,
        ), ""

    try:
        if not allowed():
            raise TranscriptionError("Check permission for this recording and the OpenAI settings.")
        return service.recognize(
            job,
            engine=engine,
            progress=progress,
            cancelled=cancelled,
            approval=lambda current: current == job and allowed(),
        )
    except TranscriptionError:
        raise
    except TranscriptionCancelled:
        raise TranscriptionError("Transcription stopped.") from None
    except Exception:
        # A third-party cause or response may contain keys or the user's words.
        if cancelled():
            raise TranscriptionError("Transcription stopped.") from None
        raise TranscriptionError(
            "Could not transcribe this recording. Check the file, OpenAI key and permission."
        ) from None
