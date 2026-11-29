"""Attach audio to a Mastodon post (Podcast PR 9). Pure, wx-free.

* :func:`media_limits` -- what the server accepts (``/api/v2/instance``
  ``configuration.media_attachments``), so a clip that is too big is shortened
  *before* it is uploaded, not refused after.
* :func:`upload_media` -- ``POST /api/v2/media`` as a multipart form, with the
  clip's words as the ``description`` (alt text), cut to the server's limit.
* :func:`wait_for_media` -- Mastodon processes audio after it accepts it (``202``
  with no URL); poll ``GET /api/v1/media/:id`` until the file has one.

Every request goes through ``client._http_payload``, so there is still exactly one
reviewed network egress site. Nothing here posts: that is ``client.post_status``,
which the compose dialog calls only when the person presses Post.
"""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.mastodon import client
from quill.core.mastodon.client import MastodonError

__all__ = [
    "AUDIO_BYTES_PER_SECOND",
    "MediaLimits",
    "cut_alt_text",
    "fits",
    "longest_clip_ms",
    "media_limits",
    "needs_media_scope",
    "upload_media",
    "wait_for_media",
]

#: A clip is saved as MP3 at libmp3lame ``-q:a 2`` (about 190 kbit/s): the size
#: estimate used to warn before cutting and uploading anything.
AUDIO_BYTES_PER_SECOND = 24_000
_DEFAULT_ALT_LIMIT = 1500
_DEFAULT_SIZE = 40 * 1024 * 1024
_MP3 = "audio/mpeg"


@dataclass(frozen=True, slots=True)
class MediaLimits:
    """What the server will take for an audio attachment."""

    max_bytes: int = _DEFAULT_SIZE
    alt_limit: int = _DEFAULT_ALT_LIMIT
    accepts_mp3: bool = True


def media_limits(instance_url: str) -> MediaLimits:
    """The server's audio limits; the defaults when it will not say."""
    base = client.normalize_instance_url(instance_url)
    try:
        info = client._http_json("GET", f"{base}/api/v2/instance")
    except MastodonError:
        return MediaLimits()
    config = info.get("configuration")
    media = config.get("media_attachments") if isinstance(config, dict) else None
    if not isinstance(media, dict):
        return MediaLimits()
    mimes = media.get("supported_mime_types")
    return MediaLimits(
        max_bytes=_positive(media.get("video_size_limit"), _DEFAULT_SIZE),
        alt_limit=_positive(media.get("description_limit"), _DEFAULT_ALT_LIMIT),
        accepts_mp3=_MP3 in mimes if isinstance(mimes, list) and mimes else True,
    )


def _positive(value: object, default: int) -> int:
    try:
        number = int(str(value))
    except (TypeError, ValueError):
        return default
    return number if number > 0 else default


def fits(length_ms: int, limits: MediaLimits) -> bool:
    """Whether a clip of *length_ms* is expected to be small enough."""
    return length_ms / 1000 * AUDIO_BYTES_PER_SECOND <= limits.max_bytes


def longest_clip_ms(limits: MediaLimits) -> int:
    """The longest clip that is expected to fit, with a tenth to spare."""
    return int(limits.max_bytes * 0.9 / AUDIO_BYTES_PER_SECOND * 1000)


def cut_alt_text(text: str, limit: int) -> str:
    """The clip's words as alt text, cut at a word boundary within *limit*."""
    flat = " ".join(text.split())
    if len(flat) <= limit:
        return flat
    cut = flat[: max(0, limit - 1)].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "…"


def needs_media_scope(scopes: str) -> bool:
    """True when an account's recorded scopes lack ``write:media`` (an old sign-in)."""
    return "write:media" not in scopes.split()


def _multipart(path: Path, description: str) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts: list[bytes] = []
    if description:
        parts.append(
            (
                f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="description"\r\n\r\n{description}\r\n'
            ).encode()
        )
    parts.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
            f'filename="{path.name.replace(chr(34), "")}"\r\nContent-Type: {_MP3}\r\n\r\n'
        ).encode()
    )
    parts.append(path.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def upload_media(instance_url: str, token: str, path: Path, description: str = "") -> str:
    """Upload *path* and return the new media id. Raises :class:`MastodonError`."""
    base = client.normalize_instance_url(instance_url)
    if not path.is_file():
        raise MastodonError("The clip's audio file is missing.")
    body, content_type = _multipart(path, description)
    payload = client._http_payload(
        "POST", f"{base}/api/v2/media", token=token, body=body, content_type=content_type
    )
    try:
        media = json.loads(payload) if payload else {}
    except ValueError as error:
        raise MastodonError("The server returned an unexpected response.") from error
    media_id = str(media.get("id", "")) if isinstance(media, dict) else ""
    if not media_id:
        raise MastodonError("The server did not accept the audio.")
    return media_id


def wait_for_media(
    instance_url: str,
    token: str,
    media_id: str,
    *,
    attempts: int = 30,
    delay: float = 2.0,
    cancelled: Callable[[], bool] = lambda: False,
    sleep: Callable[[float], None] = time.sleep,
) -> None:
    """Poll until the server has finished processing the upload.

    Returns once the attachment has a URL. Raises :class:`MastodonError` on
    cancel or when it is still processing after ``attempts`` polls.
    """
    base = client.normalize_instance_url(instance_url)
    for _ in range(attempts):
        if cancelled():
            raise MastodonError("Cancelled.")
        info = client._http_json("GET", f"{base}/api/v1/media/{media_id}", token=token)
        if info.get("url"):
            return
        sleep(delay)
    raise MastodonError("The server is still processing the audio. Try again in a minute.")
