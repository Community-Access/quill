"""The HTTP half of Gemini Transcribe 1: requests, retries, uploads and polling.

Shapes verified on 2026-12-15 against Google's guide
(https://aistudio.google.com/docs/transcribe) and the Interactions API
reference (https://aistudio.google.com/api-reference/interactions-api):

* **Create:** ``POST /v1beta/interactions`` with ``model``, ``input`` (an
  ``audio`` part carrying either a Files API ``uri`` or base64 ``data``, plus
  ``mime_type``) and ``generation_config.transcription_config``:
  ``language_codes`` (BCP-47; empty means detect), ``custom_vocabulary`` (up to
  1,000 terms) and ``mode`` -- here always the object
  ``{"type": "verbatim", "timestamp_granularities": ["word"]}``, with
  ``"diarization_mode": "speaker"`` added only when speakers are wanted
  (``smart`` mode cannot be combined with either). ``background: true`` runs
  it as a job, which needs ``store: true``.
* **Poll:** ``GET /v1beta/interactions/{id}`` until ``status`` is
  ``completed``; ``failed``, ``cancelled``, ``incomplete``, ``requires_action``
  and ``requires_continuation`` are all failures here. **Stop:**
  ``POST /v1beta/interactions/{id}/cancel``. A stored interaction is deleted
  once read (``DELETE /v1beta/interactions/{id}``), and so is an uploaded file
  (``DELETE /v1beta/files/{name}``): the recording is not left on Google's
  side any longer than the transcription needs.
* **Upload:** the Files API's resumable protocol: a ``start`` request to
  ``/upload/v1beta/files`` returns an ``X-Goog-Upload-URL``; one
  ``upload, finalize`` request to it sends the bytes and returns the file's
  ``name``, ``uri`` and ``state``, which is polled until ``ACTIVE``.

Every request carries the key in the ``x-goog-api-key`` header and never in an
address (the upload session address Google returns is used as given and is
sent no key at all), over certificate-checked HTTPS, refused in Safe Mode, and
stoppable between any two requests and during any wait. Every request leaves
through one function, :func:`_exchange`, the single reviewed egress site.

Busy answers (429 ``RESOURCE_EXHAUSTED``, and 500/502/503/504) are asked again
with exponential back-off -- 2, 4, 8, 16, 32 seconds, never more than 60, or
the ``Retry-After`` Google gives -- up to six attempts; Google's launch day saw
four in fourteen requests refused this way and all succeed on a retry. Every
other failure becomes one plain sentence that never repeats the key.
"""

from __future__ import annotations

import base64
import json
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlparse

from quill.core.error_codes import CodedError

__all__ = [
    "GEMINI_HOST",
    "MAX_VOCABULARY_TERMS",
    "MODEL",
    "GeminiBusy",
    "GeminiCancelled",
    "GeminiEmptyAnswer",
    "GeminiKeyRejected",
    "GeminiSafeMode",
    "GeminiTimeout",
    "GeminiTranscribeClient",
    "GeminiTranscribeError",
    "HttpReply",
    "build_interaction_body",
    "build_transcription_config",
    "check_allowed",
    "failure_for",
]

GEMINI_HOST = "https://generativelanguage.googleapis.com"
MODEL = "gemini-transcribe-1"
MAX_VOCABULARY_TERMS = 1000
_INTERACTIONS = "/v1beta/interactions"
_UPLOAD = "/upload/v1beta/files"
_RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
_FAILED_STATES = frozenset({
    "failed",
    "cancelled",
    "incomplete",
    "requires_action",
    "requires_continuation",
})

Progress = Callable[[float, str], None]


# -- Errors (GATE-EC) ----------------------------------------------------------


class GeminiTranscribeError(CodedError):
    """A Gemini transcription failed; the message is one plain sentence."""

    code = "QUILL-SPEECH-GEMINI-TRANSCRIBE"

    @property
    def sentence(self) -> str:
        """The sentence for a person, without the support code."""
        return str(self.args[0]) if self.args else ""


class GeminiKeyRejected(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-KEY-REJECTED"


class GeminiBusy(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-BUSY"


class GeminiEmptyAnswer(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-EMPTY-ANSWER"


class GeminiTimeout(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-TIMEOUT"


class GeminiCancelled(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-CANCELLED"


class GeminiSafeMode(GeminiTranscribeError):
    code = "QUILL-SPEECH-GEMINI-SAFE-MODE"


_STOPPED = "Stopped. Google Gemini was told to stop, and nothing more will arrive."
_SAFE_MODE = "Cloud transcription is switched off in Safe Mode. Nothing was sent."


def _scrub(text: str, key: str) -> str:
    from quill.core.ai.own_key import scrub

    return scrub(text, key)


def _detail(body: bytes, key: str) -> str:
    """Google's own words from an error body, without the key, or ""."""
    try:
        parsed = json.loads(body.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeDecodeError):
        return ""
    error = parsed.get("error") if isinstance(parsed, dict) else None
    if not isinstance(error, dict):
        return ""
    parts = [str(error.get("message", "") or ""), str(error.get("status", "") or "")]
    for detail in error.get("details") or []:
        if isinstance(detail, dict):
            parts.append(str(detail.get("reason", "") or ""))
    return _scrub(" ".join(p for p in parts if p).strip(), key)[:300]


def failure_for(status: int, body: bytes, key: str) -> GeminiTranscribeError:
    """One sentence for what an HTTP failure means, and what to do about it."""
    detail = _detail(body, key)
    lowered = detail.lower()
    if (
        status == 401
        or "api_key_invalid" in lowered
        or "api key not valid" in lowered
        or (status == 403 and "key" in lowered)
    ):
        return GeminiKeyRejected(
            "Google Gemini did not accept the saved key. It may be mistyped, revoked, "
            "or not allowed to use the Gemini API. Check it in Choose Your AI. "
            "Nothing was transcribed."
        )
    if status == 404:
        return GeminiTranscribeError(
            f"Google Gemini does not offer {MODEL} to this key. Nothing was transcribed."
        )
    if status == 413:
        return GeminiTranscribeError(
            "This recording is too large for Google Gemini to accept in one request."
        )
    if status == 429:
        return GeminiBusy(
            "Google Gemini says this key has reached its rate limit or its daily quota "
            "(a free key allows 300 requests a day). Wait and try again, or check the "
            "key's plan in Google AI Studio."
        )
    if status >= 500:
        return GeminiBusy(
            "Google Gemini is busy or not answering right now. Try again in a moment."
        )
    said = f" Google said: {detail}" if detail else ""
    return GeminiTranscribeError(f"Google Gemini refused the recording (HTTP {status}).{said}")


# -- Request shapes (pure) -----------------------------------------------------


def build_transcription_config(
    *,
    speakers: bool,
    language_codes: tuple[str, ...] = (),
    vocabulary: tuple[str, ...] = (),
) -> dict[str, Any]:
    """``generation_config.transcription_config``: verbatim, word times, and
    speakers only when asked (one voice with speakers on comes back as several)."""
    mode: dict[str, Any] = {"type": "verbatim", "timestamp_granularities": ["word"]}
    if speakers:
        mode["diarization_mode"] = "speaker"
    config: dict[str, Any] = {"mode": mode}
    languages = [code.strip() for code in language_codes if code and code.strip()]
    if languages:
        config["language_codes"] = languages
    terms: list[str] = []
    seen: set[str] = set()
    for term in vocabulary:
        cleaned = " ".join(str(term).split())
        if cleaned and cleaned.casefold() not in seen:
            seen.add(cleaned.casefold())
            terms.append(cleaned)
    if terms:
        config["custom_vocabulary"] = terms[:MAX_VOCABULARY_TERMS]
    return config


def build_interaction_body(
    audio: Mapping[str, Any],
    *,
    speakers: bool,
    language_codes: tuple[str, ...] = (),
    vocabulary: tuple[str, ...] = (),
    background: bool = False,
) -> dict[str, Any]:
    """The whole ``POST /v1beta/interactions`` body for one recording or piece."""
    body: dict[str, Any] = {
        "model": MODEL,
        "input": [dict(audio)],
        "generation_config": {
            "transcription_config": build_transcription_config(
                speakers=speakers, language_codes=language_codes, vocabulary=vocabulary
            )
        },
    }
    if background:
        body["background"] = True
        body["store"] = True  # Google: background needs a stored interaction
    else:
        body["store"] = False
    return body


def audio_part_inline(data: bytes, mime_type: str) -> dict[str, Any]:
    return {"type": "audio", "data": base64.b64encode(data).decode("ascii"), "mime_type": mime_type}


def audio_part_uri(uri: str, mime_type: str) -> dict[str, Any]:
    return {"type": "audio", "uri": uri, "mime_type": mime_type}


# -- The one egress site -------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HttpReply:
    status: int
    headers: Mapping[str, str] = field(default_factory=dict)
    body: bytes = b""

    def json(self) -> dict[str, Any]:
        try:
            parsed = json.loads(self.body.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def header(self, name: str) -> str:
        wanted = name.lower()
        for key, value in self.headers.items():
            if key.lower() == wanted:
                return str(value)
        return ""


#: ``(method, url, headers, body, timeout) -> HttpReply``; tests pass their own.
Opener = Callable[[str, str, Mapping[str, str], "bytes | Path | None", float], HttpReply]


def _exchange(
    method: str, url: str, headers: Mapping[str, str], body: bytes | Path | None, timeout: float
) -> HttpReply:
    """Send one request and read the whole reply. The one egress site.

    An HTTP error status is returned, not raised, so the caller's retry and
    sentence logic sees every answer the same way.
    """
    from quill.core.net import verified_ssl_context
    from quill.core.safe_redirect import Request, urlopen

    if urlparse(url).scheme != "https":
        raise GeminiTranscribeError(
            "Google Gemini can only be reached over HTTPS. Nothing was sent."
        )
    sent = dict(headers)
    handle = None
    data: Any = body
    if isinstance(body, Path):
        sent["Content-Length"] = str(body.stat().st_size)
        handle = body.open("rb")
        data = handle
    try:
        request = Request(url, data=data, headers=sent, method=method)
        try:
            with urlopen(request, timeout=timeout, context=verified_ssl_context()) as response:
                return HttpReply(response.status, dict(response.headers.items()), response.read())
        except HTTPError as error:
            payload = error.read() if error.fp is not None else b""
            return HttpReply(error.code, dict((error.headers or {}).items()), payload)
    finally:
        if handle is not None:
            handle.close()


# -- The client ------------------------------------------------------------------


def _safe_mode() -> bool:
    from quill.core.assistant_ai import _safe_mode_active

    return bool(_safe_mode_active())


def check_allowed(cancelled: Callable[[], bool] | None = None) -> None:
    """Refuse in Safe Mode, and stop if the person asked to."""
    if _safe_mode():
        raise GeminiSafeMode(_SAFE_MODE)
    if cancelled is not None and cancelled():
        raise GeminiCancelled(_STOPPED)


def _file_info(reply: dict[str, Any]) -> dict[str, Any]:
    """A Files API answer's file: wrapped in ``file`` on upload, bare on get."""
    inner = reply.get("file")
    return inner if isinstance(inner, dict) else reply


class GeminiTranscribeClient:
    """Talks to Gemini Transcribe 1 on one key. Blocking; run it off the UI thread.

    *cancelled* is asked before every request and during every wait; once it
    answers True the work stops with :class:`GeminiCancelled` (and a running
    job is told to stop). *opener*, *sleep* and *clock* are for tests.
    """

    def __init__(
        self,
        key: str,
        *,
        host: str = GEMINI_HOST,
        opener: Opener | None = None,
        sleep: Callable[[float], None] | None = None,
        clock: Callable[[], float] | None = None,
        cancelled: Callable[[], bool] | None = None,
        max_attempts: int = 6,
        first_wait_s: float = 2.0,
        longest_wait_s: float = 60.0,
        timeout_s: float = 300.0,
    ) -> None:
        if not (key or "").strip():
            raise GeminiTranscribeError(
                "No Google Gemini key is saved on this computer. Add one in Choose Your AI. "
                "Nothing was sent."
            )
        self._key = key.strip()
        self._host = host.rstrip("/")
        self._opener: Opener = opener or _exchange
        self._sleep = sleep or time.sleep
        self._clock = clock or time.monotonic
        self._cancelled = cancelled or (lambda: False)
        self._max_attempts = max(1, max_attempts)
        self._first_wait = first_wait_s
        self._longest_wait = longest_wait_s
        self._timeout = timeout_s

    # -- plumbing --
    def check(self) -> None:
        """Refuse in Safe Mode, and stop if the person asked to."""
        check_allowed(self._cancelled)

    def pause(self, seconds: float) -> None:
        """Wait, a quarter second at a time, but never past a Stop."""
        remaining = max(0.0, seconds)
        while remaining > 0:
            if self._cancelled():
                raise GeminiCancelled(_STOPPED)
            step = min(0.25, remaining)
            self._sleep(step)
            remaining -= step

    def _backoff(self, reply: HttpReply, attempt: int) -> float:
        asked = reply.header("retry-after").strip()
        try:
            if asked:
                return min(self._longest_wait, max(0.0, float(asked)))
        except ValueError:
            pass
        return float(min(self._longest_wait, self._first_wait * (2 ** (attempt - 1))))

    def _url(self, path_or_url: str) -> str:
        return path_or_url if "://" in path_or_url else self._host + path_or_url

    def send(
        self,
        method: str,
        path_or_url: str,
        *,
        payload: Mapping[str, Any] | None = None,
        raw: bytes | Path | None = None,
        headers: Mapping[str, str] | None = None,
        with_key: bool = True,
    ) -> HttpReply:
        """One request, asked again while Google is busy; a sentence on failure."""
        sent: dict[str, str] = dict(headers or {})
        if with_key:
            sent["x-goog-api-key"] = self._key
        body: bytes | Path | None = raw
        if payload is not None:
            sent.setdefault("Content-Type", "application/json")
            body = json.dumps(payload).encode("utf-8")
        attempt = 0
        while True:
            self.check()
            attempt += 1
            try:
                reply = self._opener(method, self._url(path_or_url), sent, body, self._timeout)
            except GeminiTranscribeError:
                raise
            except TimeoutError:
                raise GeminiTimeout(
                    "Google Gemini did not answer in time. Check the internet connection "
                    "and try again."
                ) from None
            except (URLError, OSError) as error:
                if isinstance(getattr(error, "reason", None), TimeoutError):
                    raise GeminiTimeout(
                        "Google Gemini did not answer in time. Check the internet "
                        "connection and try again."
                    ) from None
                raise GeminiTranscribeError(
                    "Google Gemini could not be reached. Check the internet connection "
                    "and try again."
                ) from None
            if 200 <= reply.status < 300:
                return reply
            if reply.status in _RETRY_STATUSES and attempt < self._max_attempts:
                self.pause(self._backoff(reply, attempt))
                continue
            raise failure_for(reply.status, reply.body, self._key)

    def _quietly(self, method: str, path: str) -> None:
        """Tidying up (delete, cancel): one try, and a failure is not the story."""
        try:
            if not _safe_mode():
                self._opener(method, self._url(path), {"x-goog-api-key": self._key}, None, 30.0)
        except Exception:  # noqa: BLE001 - Google expires both on its own
            pass

    # -- Files API --
    def upload(self, path: Path, mime_type: str) -> tuple[str, str]:
        """Upload *path*; returns ``(name, uri)`` once the file is ready."""
        size = path.stat().st_size
        start = self.send(
            "POST",
            _UPLOAD,
            payload={"file": {"display_name": "QUILL recording"}},
            headers={
                "X-Goog-Upload-Protocol": "resumable",
                "X-Goog-Upload-Command": "start",
                "X-Goog-Upload-Header-Content-Length": str(size),
                "X-Goog-Upload-Header-Content-Type": mime_type,
            },
        )
        session = start.header("x-goog-upload-url")
        parsed = urlparse(session)
        if parsed.scheme != "https" or not (parsed.hostname or "").endswith("googleapis.com"):
            raise GeminiTranscribeError(
                "Google Gemini did not give a place to upload the recording. Nothing was sent."
            )
        done = self.send(
            "POST",
            session,
            raw=path,
            headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"},
            with_key=False,
        ).json()
        info = _file_info(done)
        name, uri = str(info.get("name") or ""), str(info.get("uri") or "")
        if not name or not uri:
            raise GeminiTranscribeError("Google Gemini did not accept the uploaded recording.")
        state = str(info.get("state") or "ACTIVE")
        waited = 0.0
        while state == "PROCESSING":
            if waited > 600:
                self.delete_file(name)
                raise GeminiTimeout(
                    "Google Gemini took too long to prepare the uploaded recording."
                )
            self.pause(2.0)
            waited += 2.0
            polled = _file_info(self.send("GET", f"/v1beta/{name}").json())
            state = str(polled.get("state") or "ACTIVE")
        if state == "FAILED":
            self.delete_file(name)
            raise GeminiTranscribeError("Google Gemini could not read the uploaded recording.")
        return name, uri

    def delete_file(self, name: str) -> None:
        self._quietly("DELETE", f"/v1beta/{name}")

    # -- Interactions API --
    @staticmethod
    def _path(interaction_id: str) -> str:
        bare = interaction_id.split("interactions/", 1)[-1]
        return f"{_INTERACTIONS}/{quote(bare, safe='')}"

    def run(
        self,
        body: Mapping[str, Any],
        *,
        on_wait: Callable[[float], None] | None = None,
        give_up_after_s: float = 3600.0,
    ) -> dict[str, Any]:
        """Create an interaction and, in background mode, poll it to the end.

        *on_wait* hears the seconds waited so far after each poll. A stored
        interaction is deleted once its answer is read.
        """
        reply = self.send("POST", _INTERACTIONS, payload=body).json()
        ident = str(reply.get("id") or "")
        stored = bool(body.get("store")) and bool(ident)
        try:
            started = self._clock()
            interval = 2.0
            while True:
                status = str(reply.get("status") or "completed")
                if status == "completed":
                    return reply
                if status in _FAILED_STATES:
                    raise self._job_failure(status, reply)
                if not ident:
                    raise GeminiTranscribeError(
                        "Google Gemini started the transcription but gave no way to collect it."
                    )
                waited = self._clock() - started
                if waited > give_up_after_s:
                    self._quietly("POST", self._path(ident) + "/cancel")
                    raise GeminiTimeout(
                        "Google Gemini has not finished this recording after "
                        f"{int(waited // 60)} minutes, so QUILL stopped waiting."
                    )
                try:
                    self.pause(interval)
                except GeminiCancelled:
                    self._quietly("POST", self._path(ident) + "/cancel")
                    raise
                interval = min(15.0, interval * 1.5)
                reply = self.send("GET", self._path(ident)).json()
                if on_wait is not None:
                    on_wait(self._clock() - started)
        finally:
            if stored:
                self._quietly("DELETE", self._path(ident))

    def _job_failure(self, status: str, reply: Mapping[str, Any]) -> GeminiTranscribeError:
        error = reply.get("error")
        said = ""
        if isinstance(error, dict) and error.get("message"):
            said = " Google said: " + _scrub(str(error["message"]), self._key)[:300]
        if status == "cancelled":
            return GeminiCancelled(_STOPPED)
        if status == "incomplete":
            return GeminiTranscribeError(
                "Google Gemini stopped before finishing this recording, so the transcript "
                f"would be missing a part. Nothing was saved.{said}"
            )
        return GeminiTranscribeError(f"Google Gemini could not transcribe this recording.{said}")
