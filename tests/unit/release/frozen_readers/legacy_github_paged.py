"""FROZEN COPY -- the paged GitHub-listing reader of QUILL Scan 1.1.1-1.2.0.

Copied from ``quill/core/updates.py`` and ``quill/core/install_edition.py`` at
tag ``quill-quillscan-v1.2.0-build.1`` (``quill-quillscan-v1.1.1-build.1`` is
byte-identical in both files and in ``quill/apps/scan_help_commands.py``;
Scan 1.0.0-1.1.0 have no update check at all). Scan calls it directly and never
reads a v2 feed. It is also the fallback a Quill Weather build
(:mod:`.v2_feed_2026_12`) takes if ``weather.json`` answers HTTP 404.

Network calls are removed: :func:`releases_from_listing` is
``fetch_app_releases`` over the listing ``_fetch_release_json`` would have
read -- ``per_page=100``, at most :data:`MAX_PAGES` pages, so the newest
:data:`REACH` releases of the whole repository. ``preserve_edition`` is a
parameter instead of a ``release_catalog`` lookup (it was True for Radio, Cast
and Weather only). Version order is ``quill.core.versioning.sort_key``, frozen
in :mod:`.v2_feed_2026_12.versioning` (byte-identical at this tag).

Never edit this to make a test pass: installed copies run it.
"""

# ruff: noqa
from __future__ import annotations

import re
from dataclasses import dataclass

from .v2_feed_2026_12 import versioning as _versioning

PER_PAGE = 100
MAX_PAGES = 3
REACH = PER_PAGE * MAX_PAGES

PORTABLE = "portable"
INSTALLER_FULL = "installer-full"


@dataclass(frozen=True, slots=True)
class GitHubRelease:
    version: str
    download_url: str
    published_at: str
    notes: str
    prerelease: bool
    has_platform_asset: bool = True
    download_digest: str = ""


def matches_asset(edition: str, asset_name: str, *, app_prefix: str = "") -> bool:
    name = asset_name.lower()
    prefix = app_prefix.lower()
    if prefix and name.startswith(prefix):
        name = name[len(prefix) :].lstrip("-_. ")
    if edition == PORTABLE:
        return name.endswith(".zip") and "portable" in name and "companion" not in name
    if edition == INSTALLER_FULL:
        return name.endswith(".exe") and "lite" not in name
    return False


def _app_asset_url(
    assets: object,
    app_prefix: str,
    *,
    prefer_portable: bool,
    match_edition: bool = True,
    edition: str = "",
    preserve_edition: bool = False,
) -> str:
    if not isinstance(assets, list):
        return ""
    low = app_prefix.lower()
    candidates: list[tuple[str, str]] = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        url = str(asset.get("browser_download_url") or "")
        name = str(asset.get("name") or "").lower()
        if not url.lower().startswith("https://") or not name.startswith(low):
            continue
        candidates.append((name, url))
    if match_edition:
        if edition:
            for name, url in candidates:
                if matches_asset(edition, name, app_prefix=app_prefix):
                    return url
            if preserve_edition and edition == PORTABLE:
                return ""
    installer = portable = ""
    for name, url in candidates:
        if "-portable-" in name and matches_asset(PORTABLE, name, app_prefix=app_prefix):
            portable = url
        elif "-setup-" in name and matches_asset(INSTALLER_FULL, name, app_prefix=app_prefix):
            installer = url
    if prefer_portable and (portable or preserve_edition):
        return portable
    return installer or portable


def _app_version_from_tag(tag: str) -> str:
    match = re.search(
        r"(\d+\.\d+(?:\.\d+)?(?:[-.][0-9A-Za-z.]+)?(?:\+[0-9A-Za-z.]+)?)\s*$", tag or ""
    )
    return match.group(1) if match else (tag or "").strip()


def releases_from_listing(
    raw: list,
    app_prefix: str,
    *,
    prefer_portable: bool,
    match_edition: bool = False,
    edition: str = "",
    preserve_edition: bool = False,
) -> list[GitHubRelease]:
    """``fetch_app_releases`` over *raw*, already cut to :data:`REACH`."""
    releases: list[GitHubRelease] = []
    for r in raw:
        if not isinstance(r, dict) or r.get("draft"):
            continue
        url = _app_asset_url(
            r.get("assets"),
            app_prefix,
            prefer_portable=bool(prefer_portable),
            match_edition=match_edition,
            edition=edition,
            preserve_edition=preserve_edition,
        )
        if not url:
            continue
        releases.append(
            GitHubRelease(
                version=_app_version_from_tag(str(r.get("tag_name") or r.get("name") or "")),
                download_url=url,
                published_at=str(r.get("published_at") or "").strip(),
                notes=str(r.get("body") or "").strip(),
                prerelease=bool(r.get("prerelease")),
            )
        )
    return releases


def is_newer_version(current: str, available: str) -> bool:
    return _version_tuple(available) > _version_tuple(current)


def _version_tuple(value: str) -> _versioning.VersionKey:
    return _versioning.sort_key(value)
