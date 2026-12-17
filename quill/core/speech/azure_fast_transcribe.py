"""Synchronous Azure Speech file transcription for a consenting host.

The host supplies its Speech resource address and key for this call. Both engines
use the versioned Fast Transcription operation. Fast returns timed phrases and
words by default. MAI needs an explicit request for timestamps.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC
from email.utils import parsedate_to_datetime
from pathlib import Path
from threading import Event
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request

from quill.core.podcasts.transcripts import TranscriptCue
from quill.core.speech.cloud_transcribers import (
    AZURE_MAX_BYTES,
    CloudTranscribeError,
    _multipart_parts,
    azure_mai_definition,
    azure_mai_url,
)
from quill.core.windows_dictation.cloud import transport


class AzureKeyError(CloudTranscribeError):
    code = "QUILL-SPEECH-AZURE-KEY"


class AzureRegionError(CloudTranscribeError):
    code = "QUILL-SPEECH-AZURE-REGION"


class AzureSizeError(CloudTranscribeError):
    code = "QUILL-SPEECH-AZURE-SIZE"


class AzureRateError(CloudTranscribeError):
    code = "QUILL-SPEECH-AZURE-RATE"


class AzureTimeoutError(CloudTranscribeError):
    code = "QUILL-SPEECH-AZURE-TIMEOUT"


def _url(endpoint: str) -> str:
    message = "Check the secure HTTPS address and region of your own Azure Speech resource."
    try:
        parts = urlsplit(endpoint)
        host = parts.hostname or ""
        valid = (
            parts.scheme == "https"
            and parts.netloc.lower() == host
            and re.fullmatch(
                r"[a-z0-9-]+\.(?:cognitiveservices\.azure\.com|api\.cognitive\.microsoft\.com)",
                host,
            )
        )
    except ValueError:
        raise AzureRegionError(message) from None
    if valid:
        base = f"https://{host}"
        url = azure_mai_url(base)
        if endpoint.rstrip("/") == base or endpoint == url:
            return url
    raise AzureRegionError(message)


# Microsoft Speech language-support, Fast transcription column. Preferred
# regional forms come first for callers supplying just a language.
_FAST_LOCALES = (
    "en-US es-ES pt-BR fr-FR de-DE it-IT nl-NL ar-SA zh-CN af-ZA am-ET ar-AE ar-BH ar-DZ "
    "ar-EG ar-IL ar-IQ ar-JO ar-KW ar-LB ar-LY ar-MA ar-OM ar-PS ar-QA ar-SY ar-TN ar-YE "
    "as-IN az-AZ bg-BG bho-IN bn-IN bs-BA ca-ES cs-CZ cy-GB da-DK de-AT de-CH el-GR en-AU "
    "en-CA en-GB en-GH en-HK en-IE en-IN en-KE en-NG en-NZ en-PH en-SG en-TZ en-ZA es-AR "
    "es-BO es-CL es-CO es-CR es-CU es-DO es-EC es-GQ es-GT es-HN es-MX es-NI es-PA es-PE "
    "es-PR es-PY es-SV es-US es-UY es-VE et-EE eu-ES fa-IR fi-FI fil-PH fr-BE fr-CA fr-CH "
    "ga-IE gl-ES gu-IN he-IL hi-IN hr-HR hu-HU hy-AM id-ID is-IS it-CH ja-JP jv-ID ka-GE "
    "kk-KZ km-KH kn-IN ko-KR lo-LA lt-LT lv-LV mk-MK ml-IN mn-MN mr-IN ms-MY mt-MT my-MM "
    "nb-NO ne-NP nl-BE or-IN pa-IN pl-PL ps-AF pt-PT ro-RO ru-RU si-LK sk-SK sl-SI so-SO "
    "sq-AL sr-RS sv-SE sw-KE ta-IN te-IN th-TH tr-TR uk-UA ur-IN uz-UZ vi-VN wuu-CN yue-CN "
    "zh-CN-sichuan zh-HK zh-TW zu-ZA"
).split()


def _fast_locale(tag: str) -> str:
    value = tag.strip().lower()
    aliases = {
        "zh-hans": "zh-cn",
        "zh-hant": "zh-tw",
        "zh-hans-cn": "zh-cn",
        "zh-hant-hk": "zh-hk",
        "zh-hant-tw": "zh-tw",
    }
    value = aliases.get(value, value)
    for locale in _FAST_LOCALES:
        if value in (locale.lower(), locale.partition("-")[0]):
            return locale
    raise CloudTranscribeError(f"Azure Fast Transcription does not support the language {tag!r}.")


def _delay(header: str | None, attempt: int) -> float:
    fallback = 2 ** (attempt + 1)
    if not header:
        return float(fallback)
    value = header.strip()
    if value.isascii() and value.isdecimal():
        return min(60.0, float(value))
    try:
        deadline = parsedate_to_datetime(value)
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=UTC)
        return min(60.0, max(0.0, deadline.timestamp() - time.time()))
    except (ValueError, OverflowError, OSError, TypeError):
        return float(fallback)


@dataclass(frozen=True)
class _Upload:
    """urllib re-iterates this body on retry, starting at byte zero."""

    path: Path
    size: int
    prefix: bytes
    suffix: bytes

    def __iter__(self) -> Iterator[bytes]:
        with self.path.open("rb") as stream:
            if os.fstat(stream.fileno()).st_size != self.size:
                raise CloudTranscribeError("The audio file changed. Select it again.")
            yield self.prefix
            remaining = self.size
            while remaining:
                chunk = stream.read(min(remaining, 64 * 1024))
                if not chunk:
                    raise CloudTranscribeError("The audio file changed. Select it again.")
                remaining -= len(chunk)
                yield chunk
            yield self.suffix


def _send(request: Request, cancel: Event | None) -> dict[str, Any]:
    for attempt in range(6):
        if cancel is not None and cancel.is_set():
            raise CloudTranscribeError("Transcription was cancelled.")
        try:
            with transport.urlopen(request, timeout=300) as response:
                payload = json.load(response)
        except HTTPError as exc:
            status = exc.code
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            exc.close()
            if status in (429, 503):
                if attempt == 5:
                    raise AzureRateError("Azure is busy or unavailable. Try again later.") from None
                delay = _delay(retry_after, attempt)
                if cancel is None:
                    time.sleep(delay)
                elif cancel.wait(delay):
                    raise CloudTranscribeError("Transcription was cancelled.") from None
                continue
            if status in (401, 403):
                raise AzureKeyError(
                    "Azure refused the key. Check that the key and resource region match."
                ) from None
            if status == 404:
                raise AzureRegionError(
                    "Azure could not find the endpoint. Check the resource and region."
                ) from None
            if status == 413:
                raise AzureSizeError("The audio file must be smaller than 250 MB.") from None
            if status in (408, 504):
                raise AzureTimeoutError("Azure timed out while transcribing the file.") from None
            raise CloudTranscribeError(
                f"Azure refused the transcription request (HTTP {status})."
            ) from None
        except (TimeoutError, URLError, OSError) as exc:
            if isinstance(getattr(exc, "reason", exc), TimeoutError):
                raise AzureTimeoutError("Azure timed out while transcribing the file.") from None
            raise CloudTranscribeError(
                "Azure could not be reached. Check your connection."
            ) from None
        except (ValueError, UnicodeError):
            raise CloudTranscribeError("Azure returned unreadable transcription data.") from None
        if not isinstance(payload, dict):
            raise CloudTranscribeError("Azure returned unreadable transcription data.")
        return payload
    raise AssertionError("Retry loop ended without a response.")


def _transcribe(
    path: Path,
    key: str,
    endpoint: str,
    definition: str,
    duration_ms: int | None,
    cancel: Event | None,
) -> dict[str, Any]:
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise CloudTranscribeError("Safe Mode disables cloud transcription.")
    url = _url(endpoint)
    if not key.strip() or "\r" in key or "\n" in key:
        raise AzureKeyError("Provide a valid Azure Speech resource key.")
    if duration_ms is not None and duration_ms >= 7_200_000:
        raise AzureSizeError("The recording must be shorter than two hours.")
    if path.stat().st_size >= AZURE_MAX_BYTES:
        raise AzureSizeError("The audio file must be smaller than 250 MB.")
    with path.open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
    if size >= AZURE_MAX_BYTES:
        raise AzureSizeError("The audio file must be smaller than 250 MB.")
    prefix, suffix, content_type = _multipart_parts(
        path, "audio", (), (("definition", definition),)
    )
    body = _Upload(path, size, prefix, suffix)
    headers = {
        "Content-Type": content_type,
        "Content-Length": str(len(prefix) + size + len(suffix)),
    }
    request = Request(url, data=body, headers=headers, method="POST")
    request.add_unredirected_header("Ocp-Apim-Subscription-Key", key)
    return _send(request, cancel)


def _cues(result: dict[str, Any], word_level: bool) -> list[TranscriptCue]:
    phrases = result.get("phrases")
    if not isinstance(phrases, list):
        raise CloudTranscribeError("Azure returned no list of timed phrases.")
    cues = []
    # Azure's speaker numbers are arbitrary ids (its examples start at 0);
    # name them Speaker 1, 2, ... in order of first appearance, as QUILL does.
    order: dict[object, int] = {}
    for phrase in phrases:
        if not isinstance(phrase, dict):
            raise CloudTranscribeError("Azure returned an unreadable phrase.")
        number = phrase.get("speaker")
        if number is not None:
            order.setdefault(number, len(order) + 1)
        speaker = f"Speaker {order[number]}" if number is not None else ""
        pieces = phrase.get("words") if word_level else None
        if pieces is not None and not isinstance(pieces, list):
            raise CloudTranscribeError("Azure returned unreadable word timings.")
        for piece in pieces or [phrase]:
            if not isinstance(piece, dict):
                raise CloudTranscribeError("Azure returned unreadable word timings.")
            start, duration = piece.get("offsetMilliseconds"), piece.get("durationMilliseconds")
            text = piece.get("text")
            if (
                not isinstance(text, str)
                or type(start) is not int
                or type(duration) is not int
                or min(start, duration) < 0
            ):
                raise CloudTranscribeError("Azure returned invalid transcription text or timings.")
            if text.strip():
                cues.append(TranscriptCue(start, start + duration, text.strip(), speaker))
    return cues


def transcribe_fast(
    path: Path,
    key: str,
    endpoint: str,
    *,
    locales: Sequence[str] = (),
    diarize: bool = True,
    max_speakers: int = 35,
    word_level: bool = False,
    duration_ms: int | None = None,
    cancel: Event | None = None,
) -> list[TranscriptCue]:
    """Return phrase cues, or individual timed words with their phrase's speaker."""
    definition: dict[str, Any] = {"profanityFilterMode": "None"}
    if locales:
        hints = [locales] if isinstance(locales, str) else locales
        definition["locales"] = [_fast_locale(tag) for tag in hints]
    if diarize:
        if not 2 <= max_speakers <= 35:
            raise CloudTranscribeError("Choose a maximum of 2 to 35 speakers.")
        definition["diarization"] = {"enabled": True, "maxSpeakers": max_speakers}
    return _cues(
        _transcribe(path, key, endpoint, json.dumps(definition), duration_ms, cancel), word_level
    )


def transcribe_mai(
    path: Path,
    key: str,
    endpoint: str,
    *,
    language: str = "auto",
    style: str = "clean",
    phrases: Sequence[str] = (),
    diarize: bool = True,
    word_level: bool = False,
    duration_ms: int | None = None,
    cancel: Event | None = None,
) -> list[TranscriptCue]:
    """Transcribe with MAI-Transcribe-2 and return timed speaker-labelled cues."""
    definition = azure_mai_definition(
        language=language, style=style, phrases=phrases, diarize=diarize, word_timestamps=word_level
    )
    return _cues(_transcribe(path, key, endpoint, definition, duration_ms, cancel), word_level)


def mai_text(
    path: Path, key: str, endpoint: str, definition: str, cancel: Event | None = None
) -> str:
    """Keep the existing host-only REST adapter's combined-text return contract."""
    try:
        fields = json.loads(definition)
        enhanced = fields["enhancedMode"]
        valid = enhanced["enabled"] is True and enhanced["model"] == "MAI-Transcribe-2"
    except (ValueError, KeyError, TypeError):
        valid = False
    if not valid:
        raise CloudTranscribeError("The MAI route requires an enabled MAI-Transcribe-2 definition.")
    result = _transcribe(path, key, endpoint, definition, None, cancel)
    combined = result.get("combinedPhrases")
    if not isinstance(combined, list):
        raise CloudTranscribeError("Azure returned no combined transcript.")
    return " ".join(
        item["text"].strip()
        for item in combined
        if isinstance(item, dict) and isinstance(item.get("text"), str)
    ).strip()
