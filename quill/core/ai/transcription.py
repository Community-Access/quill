"""Cloud audio transcription with OpenAI's gpt-transcribe (AI > Transcribe Audio File).

Uses multipart/form-data upload (urlopen tracked by GATE-9 egress audit).

**whisper-1 is gone from here** (Jeff, 2026-12-15). OpenAI deprecated it, with
gpt-4o-transcribe and gpt-4o-mini-transcribe, for shutdown on 2027-02-26, and
names gpt-transcribe as the replacement
(developers.openai.com/api/docs/deprecations). Three things whisper-1 did that
gpt-transcribe does not, per OpenAI's speech-to-text guide (read 2026-12-15),
and what this module does instead:

* **Timestamped formats.** ``verbose_json``, ``srt`` and ``vtt`` (and
  ``timestamp_granularities``) are whisper-1 only. gpt-transcribe answers
  ``json`` or ``text``, so a request for a timestamped format is sent as
  ``text`` and comes back as plain text, without times
  (:data:`PLAIN_FORMATS`). No caller in QUILL asks for one today.
* **The language.** gpt-transcribe takes ``languages[]`` in place of
  ``language``, and the guide says not to send both
  (:func:`~quill.core.windows_dictation.openai_models.language_fields`).
* **Translation into English.** ``/v1/audio/translations`` only ever ran
  whisper-1, and OpenAI says changing its model id does not migrate it. So
  :func:`translate_file` transcribes with gpt-transcribe and then translates
  the words into English with the same OpenAI key, through AI Translate's own
  request (:func:`quill.core.ai.translation.translate_text`) -- two requests to
  OpenAI where there was one, and the text, not the audio, is what is
  translated.
"""

from __future__ import annotations

import json
import mimetypes
import uuid
from pathlib import Path
from urllib.error import HTTPError

from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.safe_redirect import Request, urlopen

TRANSCRIPTION_ENDPOINT = "https://api.openai.com/v1/audio/transcriptions"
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

SUPPORTED_LANGUAGES: dict[str, str] = {
    "Auto-detect": "",
    "Afrikaans": "af",
    "Arabic": "ar",
    "Bulgarian": "bg",
    "Catalan": "ca",
    "Chinese": "zh",
    "Croatian": "hr",
    "Czech": "cs",
    "Danish": "da",
    "Dutch": "nl",
    "English": "en",
    "Estonian": "et",
    "Finnish": "fi",
    "French": "fr",
    "German": "de",
    "Greek": "el",
    "Hebrew": "he",
    "Hindi": "hi",
    "Hungarian": "hu",
    "Indonesian": "id",
    "Italian": "it",
    "Japanese": "ja",
    "Korean": "ko",
    "Latvian": "lv",
    "Lithuanian": "lt",
    "Norwegian": "no",
    "Polish": "pl",
    "Portuguese": "pt",
    "Romanian": "ro",
    "Russian": "ru",
    "Slovak": "sk",
    "Slovenian": "sl",
    "Spanish": "es",
    "Swedish": "sv",
    "Thai": "th",
    "Turkish": "tr",
    "Ukrainian": "uk",
    "Vietnamese": "vi",
}


#: OpenAI's replacement for its retired transcription models.
DEFAULT_MODEL = "gpt-transcribe"

#: What gpt-transcribe can answer; anything else is asked for as ``text``.
PLAIN_FORMATS = frozenset({"text", "json"})


class TranscriptionError(CodedError):
    code = "QUILL-AI-TRANSCRIBE-FAILED"


class TranscriptionFileTooLargeError(TranscriptionError):
    pass


class TranscriptionFormatError(TranscriptionError):
    pass


class TranscriptionAuthError(TranscriptionError):
    pass


def transcribe_file(
    path: Path,
    api_key: str,
    language: str | None = None,
    response_format: str = "text",
    model: str = DEFAULT_MODEL,
) -> str:
    """Upload audio file and return transcript text.

    *language*: ISO-639-1 code or None for auto-detect.
    *response_format*: "text" or "json"; a timestamped format (whisper-1's
    "verbose_json", "srt", "vtt") is sent as "text" -- see the module docstring.
    A *model* OpenAI is retiring is sent as gpt-transcribe.

    Raises TranscriptionFileTooLargeError if file > 25 MB.
    Raises TranscriptionFormatError if extension is not supported.
    Raises TranscriptionAuthError on 401.
    """
    from quill.core.windows_dictation.openai_models import current_model, language_fields

    path = Path(path)
    _validate_file(path)
    model = current_model(model)
    fields = [
        ("model", model),
        ("response_format", response_format if response_format in PLAIN_FORMATS else "text"),
        *language_fields(model, language or ""),
    ]
    return _post_audio(TRANSCRIPTION_ENDPOINT, path, api_key, fields)


def translate_file(path: Path, api_key: str) -> str:
    """Audio in any language, as English text: transcribed, then translated.

    Two requests to OpenAI with the same key (see the module docstring for why
    the audio translation endpoint is no longer used). Raises
    TranscriptionFileTooLargeError if file > 25 MB, and TranscriptionError
    (TranscriptionAuthError for a refused key) when either step fails.
    """
    from quill.core.ai.providers import default_host_for_provider, default_model_for_provider
    from quill.core.ai.translation import TranslationAuthError, TranslationError, translate_text
    from quill.core.assistant_ai import AssistantConnectionSettings

    words = transcribe_file(path, api_key)
    if not words.strip():
        return words
    connection = AssistantConnectionSettings(
        provider="openai",
        host=default_host_for_provider("openai"),
        model=default_model_for_provider("openai"),
    )
    try:
        english, _source = translate_text(words, "English", connection, api_key)
    except TranslationAuthError as exc:
        raise TranscriptionAuthError(f"Authentication failed: {exc}") from exc
    except TranslationError as exc:
        raise TranscriptionError(f"The words were heard but not translated: {exc}") from exc
    return english


def _validate_file(path: Path) -> None:
    if not path.exists():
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


def _post_audio(
    endpoint: str,
    path: Path,
    api_key: str,
    fields: list[tuple[str, str]],
) -> str:
    """Build a multipart/form-data request and POST to *endpoint*."""
    boundary = uuid.uuid4().hex
    mime_type = mimetypes.guess_type(str(path))[0] or "audio/mpeg"

    body_parts: list[bytes] = []
    for name, value in fields:
        body_parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode()
        )

    audio_bytes = path.read_bytes()
    body_parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: {mime_type}\r\n\r\n".encode()
        + audio_bytes
        + b"\r\n"
    )
    body_parts.append(f"--{boundary}--\r\n".encode())
    body = b"".join(body_parts)

    req = Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    ctx = verified_ssl_context()
    try:
        with urlopen(req, context=ctx, timeout=300) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except HTTPError as exc:
        if exc.code == 401:
            raise TranscriptionAuthError("Authentication failed (401).") from exc
        body_text = ""
        try:
            body_text = exc.read().decode(errors="replace")
        except Exception:  # noqa: BLE001
            pass
        raise TranscriptionError(f"HTTP {exc.code}: {body_text[:200]}") from exc

    # response_format="text" returns plain text; others return JSON
    raw = raw.strip()
    if raw.startswith("{"):
        try:
            data = json.loads(raw)
            return str(data.get("text", raw))
        except json.JSONDecodeError:
            pass
    return str(raw)
