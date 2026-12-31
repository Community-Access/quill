"""Safety boundary for explicit subscriptions from followed public collections.

These feeds are untrusted collection entries, not addresses chosen as ordinary
subscriptions. Keep the provenance across restarts; never use credentials,
proxy DNS, direct stream engines, or automatic media downloads for them.
"""

from __future__ import annotations

import io
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core import http_client, net_public
from quill.core.podcasts.namespace_tags import NamespaceTags
from quill.core.public_collection import portable_address

if TYPE_CHECKING:
    from quill.core.podcasts.feed_reader import FeedInfo
    from quill.core.podcasts.models import PodcastShow

MAX_FEED_BYTES = 4 * 1024 * 1024
MAX_PUBLIC_AUDIO = 256 * 1024 * 1024
PUBLIC_DOWNLOAD_MESSAGE = (
    "This public collection podcast must be downloaded explicitly before playing. "
    "Choose Download; direct streaming and automatic media downloads stay off."
)


def restricted(show: object) -> bool:
    return bool(getattr(show, "public_collection_only", False))


def require_public_url(url: str) -> None:
    if not portable_address(url):
        raise net_public.RefusedAddress("The public collection address is private or nonportable.")
    parts = net_public.check_url(url)
    if parts.port not in (None, 80 if parts.scheme == "http" else 443):
        raise net_public.RefusedAddress("The public collection address uses a nonstandard port.")


def read_public_collection_feed(address: str, *, safe_mode: bool = False) -> FeedInfo:
    from quill.core.podcasts.feed_reader import FeedReaderError, parse_feed, refuse_in_safe_mode

    refuse_in_safe_mode(safe_mode)
    try:
        require_public_url(address)
        reply = net_public.fetch(
            address,
            max_bytes=MAX_FEED_BYTES + 1,
            timeout=10,
            deadline_seconds=25,
            headers={"User-Agent": http_client.podcast_user_agent()},
            url_policy=require_public_url,
            require_pinned=True,
        )
    except (ValueError, OSError) as error:
        raise FeedReaderError("Could not read this public collection feed.") from error
    if reply.status != 200 or not 0 < len(reply.body) <= MAX_FEED_BYTES:
        raise FeedReaderError("The public collection feed is empty or too large.")
    return _sanitize_feed(parse_feed(reply.body))


def _sanitize_feed(info: FeedInfo) -> FeedInfo:
    from quill.core.podcasts.feed_reader import FeedReaderError

    # Keep only the explicitly eligible main enclosure. Side links, HTML and
    # alternate/live audio can otherwise reach independent engines and callers.
    eligible = []
    from quill.core.podcasts.show_notes import html_to_plain_text

    for episode in info.episodes:
        try:
            require_public_url(episode.audio_url)
        except (OSError, ValueError):
            continue
        episode.description = html_to_plain_text(episode.description)
        episode.chapters_url = episode.transcript_url = episode.transcript_type = ""
        episode.artwork_url = episode.artwork_alt = ""
        episode.tags = NamespaceTags()
        eligible.append(episode)
    if not eligible:
        raise FeedReaderError("The feed contains no eligible public podcast episodes.")
    info.episodes = eligible
    info.homepage = info.artwork_url = info.artwork_alt = ""
    info.tags = NamespaceTags()
    return info


def public_collection_show(
    address: str, title: str, info: FeedInfo, *, collection_url: str
) -> PodcastShow:
    """Construct a subscription after explicit confirmation of this public feed."""
    from quill.core.podcasts.public_collection_release import follow_enabled

    if not follow_enabled():
        raise net_public.RefusedAddress("Following public collection feeds is not enabled yet.")
    require_public_url(address)
    require_public_url(collection_url)
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import new_id

    safe = _sanitize_feed(info)
    return PodcastShow(
        id=new_id(),
        title=safe.title or title,
        feed_url=address,
        episodes=safe.episodes,
        public_collection_only=True,
        public_collection_source_url=collection_url,
    )


def open_public_audio(request: urllib.request.Request, *, timeout: float) -> Any:
    """Pinned public GET per redirect hop, no authorization or proxy fallback."""
    headers = {
        k: v for k, v in request.header_items() if k.lower() in {"user-agent", "range", "if-range"}
    }
    address = request.full_url
    for hop in range(net_public.MAX_REDIRECTS + 1):
        require_public_url(address)
        try:
            return net_public.open_public_once(
                urllib.request.Request(address, headers=headers),
                timeout=timeout,
                require_pinned=True,
            )
        except urllib.error.HTTPError as error:
            location = error.headers.get("Location", "") if error.headers else ""
            if not location or error.code not in {301, 302, 303, 307, 308}:
                raise
            error.close()
            if hop == net_public.MAX_REDIRECTS:
                break
            address = urllib.parse.urljoin(address, location)
    raise net_public.RefusedAddress("The public episode redirected too many times.")


def _mp3_frame_length(data: bytes) -> int:
    """Recognize an MPEG audio frame rather than playlist or container data."""
    if len(data) < 4 or data[0] != 0xFF or data[1] & 0xE0 != 0xE0:
        return 0
    version = (data[1] >> 3) & 3
    layer = (data[1] >> 1) & 3
    bitrate_index = data[2] >> 4
    sample_index = (data[2] >> 2) & 3
    if version == 1 or layer != 1 or bitrate_index in (0, 15) or sample_index == 3:
        return 0
    rates = (44100, 48000, 32000)
    bitrates = (
        (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
        if version == 3
        else (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
    )
    rate = rates[sample_index] // (1 if version == 3 else 2 if version == 2 else 4)
    return (144000 if version == 3 else 72000) * bitrates[bitrate_index] // rate + (
        (data[2] >> 1) & 1
    )


def verified_audio(path: Path, *, partial: bool = False) -> bool:
    """Only local recognizable MPEG audio may enter a generic media engine.

    Reject UNC/network strings, playlist files, arbitrary containers and
    oversized inputs. Inspect before handing a downloaded file to the player.
    """
    raw = os.fspath(path)
    if (
        raw.startswith(("//", "\\\\"))
        or "://" in raw
        or (not partial and path.suffix.lower() != ".mp3")
    ):
        return False
    try:
        if not path.is_absolute() or not 4 <= path.stat().st_size <= MAX_PUBLIC_AUDIO:
            return False
        with path.open("rb") as stream:
            header = stream.read(10)
            if header.startswith(b"ID3"):
                if len(header) != 10 or any(byte & 0x80 for byte in header[6:10]):
                    return False
                size = 0
                for byte in header[6:10]:
                    size = size * 128 + byte
                stream.seek(10 + size + (10 if header[5] & 0x10 else 0), io.SEEK_SET)
                header = stream.read(4)
            else:
                stream.seek(4)
            for _ in range(3):
                length = _mp3_frame_length(header)
                if length < 4:
                    return False
                stream.seek(length - 4, io.SEEK_CUR)
                if stream.tell() > path.stat().st_size:
                    return False
                header = stream.read(4)
            return True
    except (OSError, ValueError):
        return False
