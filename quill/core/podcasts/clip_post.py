"""Posting a clip to Mastodon (Podcast PR 9): the words, and the sequence.

The sequence is fixed and nothing here runs until the person presses Post in the
compose dialog: upload the audio (the clip's words go along as its alt text),
wait while the server processes it, then post the status with the attachment.
The three network steps are parameters, so a test proves the order, the
cancellation and the failure messages without a server.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core.mastodon import client, media
from quill.core.mastodon.client import MastodonError
from quill.core.podcasts.clips import Clip, clip_link, clip_quote

__all__ = ["PostRequest", "post_text", "publish_clip"]

_ELLIPSIS = "…"


def post_text(
    clip: Clip, podcast: str, episode: str, words: str, episode_url: str, limit: int
) -> str:
    """The suggested post: the quote with credit, then the link at that time.

    Cut (at a word) so the whole fits *limit*; the person edits it before posting.
    """
    link = clip_link(episode_url, clip)
    credit_only = clip_quote(clip, podcast, episode, "")
    room = limit - len(link) - 1 if link else limit
    quote = clip_quote(clip, podcast, episode, words)
    if len(quote) > room:
        overhead = len(clip_quote(clip, podcast, episode, "x")) - 1
        keep = max(0, room - overhead - 1)
        cut = " ".join(words.split())[:keep].rsplit(" ", 1)[0].rstrip(" ,;:")
        quote = clip_quote(clip, podcast, episode, cut + _ELLIPSIS) if cut else credit_only
    return f"{quote}\n{link}" if link else quote


@dataclass(frozen=True, slots=True)
class PostRequest:
    instance_url: str
    token: str
    audio: Path
    text: str
    alt_text: str
    visibility: str = "public"
    language: str | None = None
    content_warning: str = ""


def publish_clip(
    request: PostRequest,
    *,
    progress: Callable[[str], None] = lambda _t: None,
    cancelled: Callable[[], bool] = lambda: False,
    upload: Callable[..., str] = media.upload_media,
    wait: Callable[..., None] = media.wait_for_media,
    post: Callable[..., str] = client.post_status,
) -> str:
    """Upload, wait, post; returns the post's URL. Raises :class:`MastodonError`."""
    limits = media.media_limits(request.instance_url) if upload is media.upload_media else None
    alt = media.cut_alt_text(request.alt_text, limits.alt_limit if limits else 1500)
    progress("Uploading the audio.")
    media_id = upload(request.instance_url, request.token, request.audio, alt)
    if cancelled():
        raise MastodonError(
            "Cancelled before posting. The audio was uploaded but nothing was posted."
        )
    progress("The server is processing the audio.")
    wait(request.instance_url, request.token, media_id, cancelled=cancelled)
    if cancelled():
        raise MastodonError(
            "Cancelled before posting. The audio was uploaded but nothing was posted."
        )
    progress("Posting.")
    return post(
        request.instance_url,
        request.token,
        request.text,
        request.visibility,
        language=request.language,
        media_ids=[media_id],
        spoiler_text=request.content_warning,
    )
