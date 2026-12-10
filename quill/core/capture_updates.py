"""Capture-only input to QUILL's existing signed updater and install flow."""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import unquote, urlsplit

from quill.core.updater.feed_fetch import (
    FeedCheckFailed,
    FeedOffer,
    FeedResult,
    fetch_feed,
    offers_from_feed,
)

APP_KEY = "capture"
REPOSITORY = "Community-Access/quill"
TAG_PREFIX = "quill-capture-v"
ASSET_PREFIX = "QuillCapture"
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_TAG = re.compile(r"^quill-capture-v[0-9][0-9a-z.+-]*$", re.IGNORECASE)
# These are the Windows x64 artifact identities reserved for Capture. An
# installer is gated until it produces the same names and a signed feed.
_ARTIFACT = {
    False: re.compile(r"^QuillCapture-Setup-[0-9][0-9a-z.+-]*-x64os\.exe$", re.IGNORECASE),
    True: re.compile(r"^QuillCapture-Portable-[0-9][0-9a-z.+-]*-amd64\.zip$", re.IGNORECASE),
}


def capture_offer(offer: FeedOffer, *, portable: bool) -> bool:
    """Accept only this product's full signed artifact, never a sibling."""
    if (
        not _TAG.fullmatch(offer.tag)
        or not _SHA256.fullmatch(offer.download_digest)
        or offer.size <= 0
        or offer.tag.removeprefix(TAG_PREFIX).replace("-", "")
        != offer.version.lstrip("v").replace("-", "")
    ):
        return False
    try:
        url = urlsplit(offer.download_url)
    except ValueError:
        return False
    if url.scheme != "https" or url.netloc.casefold() != "github.com" or url.query or url.fragment:
        return False
    parts = [unquote(part) for part in url.path.split("/")]
    if len(parts) != 7 or parts[0] or "/".join(parts[1:3]).casefold() != REPOSITORY.casefold():
        return False
    if parts[3:5] != ["releases", "download"] or parts[5] != offer.tag:
        return False
    return bool(_ARTIFACT[portable].fullmatch(parts[6]))


def load_capture_releases(
    portable: bool,
    *,
    fetch: Callable[[str], FeedResult] = fetch_feed,
) -> list[FeedOffer]:
    """Retrieve Capture's own signed feed, with no legacy or unsigned path."""
    result = fetch(APP_KEY)
    if result.status == "missing":
        raise FeedCheckFailed("No signed QUILL Capture release has been published.")
    if result.status == "offline":
        raise FeedCheckFailed("You're offline. QUILL Capture could not check for current updates.")
    if result.status != "ok" or result.feed is None:
        raise FeedCheckFailed(
            result.reason or "The signed Capture release list could not be verified."
        )
    if result.feed.app != APP_KEY:
        raise FeedCheckFailed("The signed feed belongs to a different app. Nothing was offered.")
    if not result.feed.releases:
        raise FeedCheckFailed("No signed QUILL Capture release has been published.")
    offers = offers_from_feed(result.feed, portable=portable)
    safe = [
        offer
        for offer in offers
        if capture_offer(offer, portable=portable) and "stable" in offer.channels
    ]
    if not safe:
        raise FeedCheckFailed("The signed list has no compatible stable QUILL Capture package.")
    return safe
