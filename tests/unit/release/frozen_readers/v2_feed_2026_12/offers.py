"""FROZEN EXCERPT of ``quill/core/updater/feed_fetch.py`` at tag
``quill-weather-v3.0.0-build.2``: :class:`FeedOffer` and
:func:`offers_from_feed`, unchanged through ``quill-weather-v3.1.1-build.1``. The network half is left out.
Never edit to make a test pass (see ``__init__``)."""

# ruff: noqa
from __future__ import annotations

from dataclasses import dataclass

from .feed import ReleaseFeed


@dataclass(frozen=True)
class FeedOffer:
    """A feed build shaped like ``updates.GitHubRelease``, plus its channels.

    The download, the update dialog and the installer helper read only
    ``version``, ``download_url``, ``notes``, ``published_at``, ``prerelease``
    and ``download_digest``, so a feed build travels through every app's
    existing flow unchanged -- with the hash from the *signed list*, not from
    GitHub.
    """

    version: str
    download_url: str
    published_at: str
    notes: str
    prerelease: bool
    channels: tuple[str, ...]
    download_digest: str
    size: int = 0
    tag: str = ""
    has_platform_asset: bool = True
    revoked: bool = False


def offers_from_feed(feed: ReleaseFeed, *, portable: bool) -> list[FeedOffer]:
    """Every listed, not-withdrawn build with a file this copy can install."""
    wanted = "portable" if portable else "installer"
    offers: list[FeedOffer] = []
    for release in feed.releases:
        if release.revoked or not release.channels:
            continue
        asset = release.asset(wanted)
        if asset is None:
            continue
        offers.append(
            FeedOffer(
                version=release.version,
                download_url=asset.url,
                published_at=release.published_at,
                notes=release.notes_summary,
                prerelease="stable" not in release.channels,
                channels=release.channels,
                download_digest=asset.sha256,
                size=asset.size,
                tag=release.tag,
            )
        )
    return offers
