"""Speech audio from an immutable editor snapshot, independent of any GUI.

The caller owns voice selection, permission to send text, and overwrite approval.
The worker uses QUILL's existing local and cloud synthesizers, never falls back
to a different provider, and only publishes a completed audio file.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import wave
from collections.abc import Callable
from pathlib import Path

from quill.core.ai.tts import TTSCancelledError
from quill.core.speech.document_speech import (
    CLOUD_ENGINES,
    SUPPORTED_ENGINES,
    SynthesisSpec,
    engine_chunk_chars,
    make_synthesizer,
)
from quill.core.speech.text_polish import DocumentSection, polish_for_tts
from quill.core.speech_text import html_to_speech_text, strip_markdown_for_speech

PREVIEW_MAX_CHARS = 400

FORMATS = ("wav", "mp3", "m4a", "m4b", "ogg", "opus", "flac")


def prepare_editor_text(text: str, language: str) -> str:
    """Strip markup only when the editor says it is markup, never guess."""
    if language == "markdown":
        text = strip_markdown_for_speech(text)
    elif language == "html":
        text = html_to_speech_text(text)
    return polish_for_tts(text)


def document_preview_text(text: str) -> str:
    """Bound a prepared document/selection to a short representative passage.

    Cut at a word boundary when possible, and never exceed the cap (including
    documents with very long unbroken strings). Preview approval covers only
    this exact passage rather than the entire document.
    """
    text = text.strip()
    if len(text) <= PREVIEW_MAX_CHARS:
        return text
    sample = text[: PREVIEW_MAX_CHARS + 1]
    boundary = max(sample.rfind(" "), sample.rfind("\n"), sample.rfind("\t"))
    return sample[: boundary if boundary >= PREVIEW_MAX_CHARS // 2 else PREVIEW_MAX_CHARS].rstrip()


def prepare_spoken_text(
    text: str,
    engine: str,
    *,
    cleanup: bool,
    pronunciations: bool,
    family_settings: object,
    project_dir: Path | None = None,
) -> str:
    """Apply shared normalization and dictionary respellings before consent and export."""
    if cleanup:
        from quill.core.speech.text_normalize import TextNormalizationOptions, normalize_for_tts

        text = normalize_for_tts(
            text,
            TextNormalizationOptions.from_dict(getattr(family_settings, "tts_normalization", {})),
        )
    if pronunciations:
        from quill.core.speech.pronunciation import active_dictionaries, apply_pronunciations

        ids = getattr(family_settings, "pronunciation_enabled_dictionary_ids", []) or []
        dictionaries = active_dictionaries(
            engine, project_dir=project_dir, enabled_ids=set(ids) if ids else None
        )
        # Use the shared plain fallback; the chapter assembler chunks plain text
        # and must never cut an SSML element in half.
        text = apply_pronunciations(text, "", dictionaries).text
    return text.strip()


def available_formats(engine: str, *, ffmpeg: bool) -> tuple[str, ...]:
    """Do not expose a format the selected voice cannot produce."""
    if engine not in SUPPORTED_ENGINES + CLOUD_ENGINES:
        return ()
    if ffmpeg:
        return FORMATS
    return ("mp3",) if engine == "elevenlabs" else ("wav",)


def _cancel_if_requested(cancel: threading.Event) -> None:
    if cancel.is_set():
        raise TTSCancelledError("Speech export cancelled.")


def _validate_wav(path: Path) -> None:
    with wave.open(str(path), "rb") as audio:
        if audio.getnframes() <= 0:
            raise ValueError("The voice produced no audio frames.")


def export_editor_audio(
    text: str,
    output: Path,
    spec: SynthesisSpec,
    *,
    cancel: threading.Event,
    cloud_approved: bool = False,
    overwrite: bool = False,
    progress: Callable[[int, int], None] | None = None,
) -> Path:
    """Render prepared text to an explicitly chosen path, or leave it unchanged."""
    from quill.core.speech.ffmpeg import conform_wav, ffmpeg_available, transcode_audio

    if not text.strip():
        raise ValueError("There is nothing to export.")
    engine = spec.engine
    fmt = output.suffix.lower().lstrip(".")
    if output.exists() and not overwrite:
        raise FileExistsError("The selected audio file already exists.")
    if fmt not in available_formats(engine, ffmpeg=ffmpeg_available()):
        raise ValueError("This voice cannot export the selected audio format.")
    if engine in CLOUD_ENGINES:
        from quill.core.windows_dictation.cloud_files import safe_mode_on

        if safe_mode_on() or not cloud_approved or not spec.api_key:
            raise PermissionError(
                "Cloud audio requires an account key and explicit approval outside Safe Mode."
            )

    def cancel_check() -> None:
        _cancel_if_requested(cancel)

    cancel_check()
    with tempfile.TemporaryDirectory(prefix="quill-editor-audio-") as work_name:
        work = Path(work_name)
        wav = work / "speech.wav"
        native = wav
        if engine in CLOUD_ENGINES:
            from quill.core.ai import cloud_tts

            native = cloud_tts.export_audio(
                engine,
                text,
                work / ("speech.mp3" if engine == "elevenlabs" else "speech.wav"),
                spec.api_key,
                model=spec.model or cloud_tts.default_model(engine),
                voice=spec.voice or cloud_tts.default_voice(engine),
                speed=spec.speed,
                cancel_event=cancel,
                on_progress=progress,
            )
        else:
            from quill.core.speech.chapter_assemble import (
                ChapterAssembleOptions,
                assemble_chaptered_audio,
            )

            synth = make_synthesizer(spec)

            def checked_synth(piece: str, target: Path) -> None:
                cancel_check()
                synth(piece, target)
                cancel_check()
                _validate_wav(target)

            assemble_chaptered_audio(
                [DocumentSection("", text)],
                wav,
                checked_synth,
                ChapterAssembleOptions(
                    output_format="wav",
                    article_gap_ms=0,
                    speak_headings=False,
                    max_chunk_chars=engine_chunk_chars(engine),
                    sentence_gap_ms=spec.sentence_pause_ms,
                ),
                work_dir=work / "parts",
                on_progress=progress,
            )
        cancel_check()
        if native.suffix.lower() == ".wav":
            _validate_wav(native)
        if not native.is_file() or not native.stat().st_size:
            raise ValueError("The voice did not produce an audio file.")
        with tempfile.TemporaryDirectory(prefix=".quill-audio-", dir=output.parent) as staging_dir:
            staging = Path(staging_dir) / output.name
            if native.suffix.lower() == output.suffix.lower():
                shutil.copyfile(native, staging)
            else:
                if native.suffix.lower() != ".wav":
                    conform_wav(native, wav)
                    _validate_wav(wav)
                if fmt == "wav":
                    shutil.copyfile(wav, staging)
                else:
                    transcode_audio(wav, staging, fmt)
            cancel_check()
            if not staging.is_file() or not staging.stat().st_size:
                raise ValueError("No audio file was written.")
            if overwrite:
                os.replace(staging, output)
            elif os.name == "nt":
                # Windows rename does not replace an existing destination.
                os.rename(staging, output)
            else:
                # Atomic no-replace publish on POSIX; fail closed if unsupported.
                os.link(staging, output)
    return output
