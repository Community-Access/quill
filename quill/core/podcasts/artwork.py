"""Publisher artwork, loaded only by an explicit Show Artwork command.

The feed keeps only its metadata. Public HTTPS, no query or credentials,
including redirects; the existing public-network fetcher pins DNS answers.
A small session-only thumbnail cache stores re-encoded pixels, never URLs or
source response bytes. No background tracking, AI or disk downloads.
"""

from __future__ import annotations

import hashlib
import io
import threading
import warnings
from collections import OrderedDict
from dataclasses import dataclass
from typing import TYPE_CHECKING

from quill.core import http_client, net_public
from quill.core.error_codes import CodedError
from quill.core.podcasts.show_notes import html_to_plain_text

if TYPE_CHECKING:
    from quill.core.podcasts.models import PodcastEpisode, PodcastShow

MAX_ART_BYTES = 5 * 1024 * 1024
MAX_ART_PIXELS = 12_000_000
MAX_ART_SIDE = 4096
THUMBNAIL_SIDE = 360
CACHE_LIMIT = 12
ARTWORK_PURPOSE = (
    "Review publisher-supplied podcast artwork and the publisher text, if present. "
    "The image loads only because you asked; Close returns without changing playback."
)


class ArtworkError(CodedError, ValueError):
    """User-readable failure with no private address in its message."""

    code = "QUILL-PODCASTS-ARTWORK"


def require_public_art_address(url: str) -> None:
    """Reject sensitive address components before any request or redirect."""
    try:
        parts = net_public.check_url(url)
    except (ValueError, OSError) as error:
        raise ArtworkError("This artwork is not at an eligible public address.") from error
    if parts.scheme != "https" or parts.query or parts.fragment or parts.port not in (None, 443):
        raise ArtworkError("Artwork must use a public HTTPS address without private parameters.")


def eligible_address(url: str) -> bool:
    try:
        require_public_art_address(url)
    except ArtworkError:
        return False
    return True


def publisher_image(owner: object) -> tuple[str, str]:
    """Read a feedparser image's address and publisher text without fetching it."""
    image = getattr(owner, "image", None)
    if not isinstance(image, dict):
        return "", ""
    url = str(image.get("href") or image.get("url") or "").strip()
    if not eligible_address(url):
        return "", ""
    # A title is publisher text, not a visual description invented by QUILL.
    alt = html_to_plain_text(str(image.get("description") or image.get("title") or ""))
    return url, " ".join(alt.split())[:1000]


@dataclass(frozen=True, slots=True)
class Artwork:
    label: str
    url: str
    publisher_text: str = ""

    @property
    def description(self) -> str:
        if self.publisher_text:
            return f"Publisher text: {self.publisher_text}"
        return "The publisher supplied artwork but no text describing it."


def artwork_for(show: PodcastShow, episode: PodcastEpisode) -> Artwork | None:
    """Prefer episode artwork; use show artwork only when it is safe to display."""
    if getattr(show, "feed_username", "") or not eligible_address(getattr(show, "feed_url", "")):
        return None
    episode_image = getattr(episode, "artwork_url", "")
    show_image = getattr(show, "artwork_url", "")
    if eligible_address(episode_image):
        return Artwork(
            f"Episode artwork for {episode.title}",
            episode_image,
            getattr(episode, "artwork_alt", ""),
        )
    if eligible_address(show_image):
        return Artwork(
            f"Podcast artwork for {show.title}", show_image, getattr(show, "artwork_alt", "")
        )
    return None


def _thumbnail(payload: bytes, mime: str) -> bytes:
    from PIL import Image

    if not payload or len(payload) > MAX_ART_BYTES:
        raise ArtworkError("The artwork is empty or too large to display.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(payload)) as source:
                width, height = source.size
                if (
                    source.format
                    != {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}[mime]
                    or getattr(source, "n_frames", 1) != 1
                    or not 0 < width <= MAX_ART_SIDE
                    or not 0 < height <= MAX_ART_SIDE
                    or width * height > MAX_ART_PIXELS
                ):
                    raise ArtworkError("This artwork format or size is not supported.")
                source.thumbnail((THUMBNAIL_SIDE, THUMBNAIL_SIDE), Image.Resampling.LANCZOS)
                picture = source.convert("RGB")
                out = io.BytesIO()
                picture.save(out, format="PNG")
                return out.getvalue()
    except (OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ArtworkError("The publisher's artwork is not a readable image.") from error


class ArtworkCache:
    """A bounded session cache, safe to share across background requests."""

    def __init__(self) -> None:
        self._images: OrderedDict[str, bytes] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, artwork: Artwork, *, safe_mode: bool = False) -> bytes:
        require_public_art_address(artwork.url)
        key = hashlib.sha256(artwork.url.encode()).hexdigest()
        with self._lock:
            cached = self._images.get(key)
            if cached is not None:
                self._images.move_to_end(key)
                return cached
        if safe_mode:
            raise ArtworkError("Artwork is not fetched in Safe Mode.")
        try:
            reply = net_public.fetch(
                artwork.url,
                max_bytes=MAX_ART_BYTES + 1,
                timeout=8.0,
                deadline_seconds=15.0,
                headers={"User-Agent": http_client.podcast_user_agent()},
                url_policy=require_public_art_address,
                require_pinned=True,
            )
        except (OSError, ValueError) as error:
            raise ArtworkError("The publisher's artwork could not be loaded.") from error
        content_type = next(
            (
                value.split(";", 1)[0].strip().lower()
                for name, value in reply.headers.items()
                if name.lower() == "content-type"
            ),
            "",
        )
        if reply.status != 200 or content_type not in {"image/jpeg", "image/png", "image/webp"}:
            raise ArtworkError("The publisher did not return supported artwork.")
        thumbnail = _thumbnail(reply.body, content_type)
        with self._lock:
            self._images[key] = thumbnail
            self._images.move_to_end(key)
            while len(self._images) > CACHE_LIMIT:
                self._images.popitem(last=False)
        return thumbnail
