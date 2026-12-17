"""Transcription watch actions (WATCH-9, QUILL Whisperer consolidation).

The two "turn arriving audio into a transcript" watch actions, split out of
:mod:`quill.core.watch_actions` to keep that module within its size budget
(GATE-11):

- Offline recognition uses local models. An optional AI document needs
  separate permission to share the transcript text.
- :class:`CloudTranscribeAction` -- OpenAI gpt-transcribe cloud; gated by ``future.ai``
  and per-profile consent (no silent network).

Both share the base action plumbing from :mod:`quill.core.watch_actions`; this
module imports from there one-way. ``watch_actions.default_registry`` imports
these back lazily (inside the function) so there is no import-time cycle.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

from .speech.formatters import to_markdown, to_plain_text, to_srt, to_vtt
from .speech.provider import TranscriptionResult
from .storage import write_text_atomic
from .watch_actions import (
    WatchActionOutcome,
    WatchItem,
    _BaseAction,
    _humanize_action_error,
    free_target,
)

logger = logging.getLogger(__name__)

#: Output formats the offline transcribe action can write, mapped to the sibling
#: file extension. "txt"/"md" use the whole result; "srt"/"vtt" need timestamped
#: segments and fall back to plain text when the engine returned none.
_TRANSCRIBE_OUTPUT_FORMATS: dict[str, str] = {
    "txt": ".txt",
    "srt": ".srt",
    "vtt": ".vtt",
    "md": ".md",
}


def transfers(action: str, also_make: bool, ai_details: str = "") -> str:
    """The same disclosure in the profile and its dry run, without reading a key."""
    details = []
    if action == "cloud_transcribe":
        details.append(
            "QUILL sends speech from each matching recording (up to 25 MB) to OpenAI "
            "for transcription. Your account may be billed."
        )
    elif action == "bw_transcribe":
        details.append("Audio stays on this computer.")
    if also_make:
        details.append(
            "Then make sends transcript words to your selected AI for the additional document."
        )
    if (action == "ai" or also_make) and ai_details:
        details.append(ai_details)
    return " ".join(details) or "This action does not use this AI permission."


def _extra_preview(options: Mapping[str, object]) -> str:
    if not options.get("transcript_action"):
        return ""
    if options.get("transcript_consent") is not True:
        return " Only the transcript is saved without permission for Then make."
    return " " + transfers("", True)


def _maybe_make_action_document(
    source_path: Path, transcript: str, options: Mapping[str, object]
) -> str:
    """Optionally run an AI Transcript Action and save a sibling document.

    When ``options["transcript_action"]`` names a Transcript Action (Meeting
    Minutes, Action Items, ...), generate it over the just-made transcript through
    the configured provider and write ``<stem>-<action>.md`` next to the source.
    Returns a short status fragment to append to the outcome message ('' when no
    action is requested). Never raises and never fails the transcript job — the
    transcript already succeeded, so a missing key or provider just skips the
    action with a clear note.
    """
    action_id = str(options.get("transcript_action", "")).strip()
    if not action_id:
        return ""
    try:
        from quill.core.ai.model_manager import load_ai_enabled
        from quill.core.ai.provider_backend import ProviderChatBackend
        from quill.core.ai.transcript_actions import run_action_by_id

        if not load_ai_enabled():
            return " (AI is off — kept just the transcript)"
        from quill.core.windows_dictation.cloud_files import safe_mode_on

        if options.get("transcript_consent") is not True or safe_mode_on():
            return " (check AI permission and Safe Mode to make a document — kept the transcript)"
        backend = ProviderChatBackend()
        ok, _reason = backend.is_available()
        if not ok:
            return " (no AI provider configured — kept just the transcript)"
        text, error = run_action_by_id(transcript, action_id, backend)
        if error or not (text and text.strip()):
            return f" (could not create the {action_id} document)"
        target = free_target(source_path.with_name(f"{source_path.stem}-{action_id}.md"))
        body = text if text.endswith("\n") else text + "\n"
        write_text_atomic(target, body)
    except Exception:  # noqa: BLE001 - never fail the transcript over the action
        logger.exception("Transcript action %r failed for %s", action_id, source_path)
        return " (the AI action failed — kept the transcript)"
    return f"; created {target.name}"


def _render_transcript(result: TranscriptionResult, output_format: str) -> tuple[str, str]:
    """Return ``(body, extension)`` for ``output_format``.

    Unknown formats and caption formats with no segments fall back to plain text,
    so a profile never writes an empty ``.srt``/``.vtt``.
    """
    fmt = (output_format or "txt").strip().lower()
    if fmt in ("srt", "vtt") and not result.segments:
        return to_plain_text(result), ".txt"
    if fmt == "srt":
        return to_srt(result.segments), ".srt"
    if fmt == "vtt":
        return to_vtt(result.segments), ".vtt"
    if fmt in ("md", "markdown"):
        return to_markdown(result), ".md"
    return to_plain_text(result), ".txt"


#: Audio/video containers the offline Whisperer engine accepts (decoded via the
#: bundled ffmpeg). Kept deliberately broad; unknown extensions are skipped, not
#: failed, so a mixed inbox folder is safe to point a transcribe profile at.
_TRANSCRIBE_AUDIO_EXTENSIONS = frozenset({
    ".mp3",
    ".m4a",
    ".aac",
    ".wav",
    ".flac",
    ".ogg",
    ".opus",
    ".wma",
    ".mp4",
    ".m4v",
    ".mov",
    ".mkv",
    ".webm",
    ".avi",
})


@dataclass(slots=True)
class WhispererTranscribeAction(_BaseAction):
    """Watch action: transcribe arriving audio offline with Whisperer (WATCH-9).

    The recording service keeps the offline recognition on this machine.
    The optional AI document has a separate permission. This action carries no ``requires_consent``
    (nothing is uploaded) and is the on-device counterpart to
    :class:`CloudTranscribeAction`. It writes a sibling ``.txt`` transcript next
    to the source file.

    Transcription is delegated to an injected ``on_transcribe`` callback so the
    action stays wx-free and unit-testable without an engine present; when none
    is supplied it routes to :func:`quill.core.speech.transcribe.transcribe_audio_file`.
    The action is left ungated (``required_feature_id=""``) and instead reports
    itself unusable through :meth:`validate` when no offline model is installed,
    so it is discoverable with guidance rather than silently hidden.
    """

    action_id: str = "bw_transcribe"
    label: str = "Transcribe audio (offline)"
    description: str = (
        "Transcribe each arriving audio or video file on your machine with the "
        "offline speech engine and save the transcript next to it (text, SubRip "
        ".srt, WebVTT .vtt, or Markdown)."
    )
    on_transcribe: Callable[[Path, Mapping[str, object]], TranscriptionResult] | None = None

    def _resolve_transcriber(self) -> Callable[[Path, Mapping[str, object]], TranscriptionResult]:
        if self.on_transcribe is not None:
            return self.on_transcribe

        def _default(path: Path, options: Mapping[str, object]) -> TranscriptionResult:
            from quill.core.speech.transcribe import transcribe_audio_file

            model_id = str(options.get("model_id", "")) or None
            language = str(options.get("language") or "") or None
            engine = str(options.get("provider_id") or "") or None
            if engine == "vosk":
                engine = None
            return transcribe_audio_file(
                path,
                model_id=model_id,
                language=language,
                provider_id=engine,
                output_timestamps=str(options.get("output_format", "")).lower() in ("srt", "vtt"),
            )

        return _default

    def validate(self, options: Mapping[str, object]) -> list[str]:
        output_format = str(options.get("output_format", "txt")).strip().lower()
        if output_format and output_format not in _TRANSCRIBE_OUTPUT_FORMATS:
            allowed = ", ".join(sorted(_TRANSCRIBE_OUTPUT_FORMATS))
            return [f"Unknown transcript format '{output_format}'. Choose one of: {allowed}."]
        # An injected transcriber owns its own availability; only the default,
        # engine-backed path needs a model installed to do anything.
        if self.on_transcribe is not None:
            return []
        try:
            from quill.core.speech.transcribe import has_installed_offline_model

            if not has_installed_offline_model():
                return [
                    "No offline speech model is installed. Open Tools > Speech > "
                    "Manage Speech Models to download one."
                ]
        except Exception:  # noqa: BLE001 - missing optional engine, not a crash
            return ["The offline speech engine is not available on this machine."]
        return []

    def preview(self, item: WatchItem, options: Mapping[str, object]) -> str:
        ext = _TRANSCRIBE_OUTPUT_FORMATS.get(
            str(options.get("output_format", "txt")).strip().lower(), ".txt"
        )
        return (
            f"Transcribe {item.source_path.name} on this machine with the offline "
            f"speech engine and save the transcript as {item.source_path.stem}{ext} "
            "next to the audio. Audio stays on this computer." + _extra_preview(options)
        )

    def run(self, item: WatchItem, options: Mapping[str, object]) -> WatchActionOutcome:
        path = item.source_path
        if path.suffix.lower() not in _TRANSCRIBE_AUDIO_EXTENSIONS:
            return WatchActionOutcome.skipped(
                f"{path.name} is not a supported audio or video format. Skipped."
            )
        transcriber = self._resolve_transcriber()
        try:
            result = transcriber(path, options)
        except Exception as error:  # surfaced as a failed outcome
            logger.exception("Offline transcription failed for %s", path)
            return WatchActionOutcome.failed(_humanize_action_error(self.action_id, error))
        body, ext = _render_transcript(result, str(options.get("output_format", "txt")))
        if not body.endswith("\n"):
            body += "\n"
        target = free_target(path.with_suffix(ext))
        try:
            write_text_atomic(target, body)
        except OSError as error:
            return WatchActionOutcome.failed(f"Could not write transcript: {error}")
        extra = _maybe_make_action_document(path, to_plain_text(result), options)
        return WatchActionOutcome.done(
            f"Transcribed {path.name} to {target.name}{extra}", result_path=target
        )


def _cloud_permission(options: Mapping[str, object]) -> bool:
    if options.get("consent") is not True:
        return False
    try:
        from quill.core.ai.model_manager import load_ai_enabled
        from quill.core.transcription.openai_file import enabled

        return enabled() and load_ai_enabled()
    except Exception:
        return False


@dataclass(slots=True)
class CloudTranscribeAction(_BaseAction):
    """Watch action: transcribe arriving audio via OpenAI gpt-transcribe (AI-cloud).

    Gated by ``future.ai`` and requires an OpenAI API key stored in the
    credential manager. The recording engine sends speech in short pieces to
    OpenAI only with this profile's consent. The user must have
    enabled AI and configured an OpenAI API key — no silent transcription.

    The action writes a sibling ``.txt`` file next to the audio file.
    Supported extensions: .mp3, .mp4, .m4a, .wav, .webm, .ogg, .flac.
    Files over 25 MB are skipped with a OUTCOME_SKIPPED outcome.
    """

    action_id: str = "cloud_transcribe"
    label: str = "Transcribe audio (OpenAI)"
    description: str = (
        "Transcribe arriving audio files via OpenAI and save the transcript "
        "as a text file next to the audio. Requires an OpenAI API key."
    )
    required_feature_id: str = "future.ai"
    requires_consent: bool = True
    output_suffix: str = ".txt"

    def describe(self) -> str:
        return self.description

    def preview(self, item: WatchItem, options: Mapping[str, object]) -> str:
        return (
            f"Transcribe {item.source_path.name} via OpenAI and save "
            f"the transcript as {item.source_path.stem}.txt next to the audio file."
            + _extra_preview(options)
        )

    def validate(self, options: Mapping[str, object]) -> list[str]:
        if not _cloud_permission(options):
            return ["Check this profile's consent, Safe Mode, AI and OpenAI recording settings."]
        problems: list[str] = []
        try:
            from quill.core.assistant_ai import load_keyed_provider_api_key

            if not load_keyed_provider_api_key("openai"):
                problems.append(
                    "No OpenAI API key is configured. "
                    "Add one in AI Hub before using cloud transcription."
                )
        except Exception:  # noqa: BLE001
            problems.append("Could not check API key configuration.")
        return problems

    def run(self, item: WatchItem, options: Mapping[str, object]) -> WatchActionOutcome:
        from quill.core.assistant_ai import load_keyed_provider_api_key
        from quill.core.transcription.openai_file import (
            MAX_FILE_SIZE_BYTES,
            SUPPORTED_AUDIO_EXTENSIONS,
            TranscriptionError,
            TranscriptionFileTooLargeError,
            TranscriptionFormatError,
            transcribe_file,
        )

        path = item.source_path
        if path.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
            return WatchActionOutcome.skipped(
                f"{path.name} is not a supported audio format. Skipped."
            )

        size = path.stat().st_size if path.exists() else 0
        if size > MAX_FILE_SIZE_BYTES:
            size_mb = size / (1024 * 1024)
            return WatchActionOutcome.skipped(
                f"{path.name} is {size_mb:.1f} MB, which exceeds the 25 MB cloud limit. Skipped."
            )

        if not _cloud_permission(options):
            return WatchActionOutcome.failed(
                "Check this profile's consent, Safe Mode, AI and OpenAI recording settings."
            )
        try:
            api_key = load_keyed_provider_api_key("openai") or ""
        except Exception:
            return WatchActionOutcome.failed("Could not read the OpenAI key.")
        if not api_key:
            return WatchActionOutcome.failed(
                "No OpenAI API key configured. Add one in AI Hub to use cloud transcription."
            )

        language = str(options.get("language") or "") or None
        try:
            transcript = transcribe_file(
                path, api_key, language=language, approved=lambda: _cloud_permission(options)
            ).text()
        except TranscriptionFileTooLargeError as exc:
            return WatchActionOutcome.skipped(str(exc))
        except TranscriptionFormatError as exc:
            return WatchActionOutcome.skipped(str(exc))
        except TranscriptionError as exc:
            return WatchActionOutcome.failed(f"Transcription failed: {exc}")
        except Exception:
            return WatchActionOutcome.failed("Could not transcribe this file with OpenAI.")

        target = free_target(path.with_suffix(self.output_suffix))
        body = transcript if transcript.endswith("\n") else transcript + "\n"
        try:
            write_text_atomic(target, body)
        except OSError as exc:
            return WatchActionOutcome.failed(f"Could not write transcript: {exc}")

        extra = _maybe_make_action_document(path, transcript, options)
        return WatchActionOutcome.done(
            f"Transcribed {path.name} to {target.name}{extra}", result_path=target
        )


__all__ = [
    "CloudTranscribeAction",
    "WhispererTranscribeAction",
]
