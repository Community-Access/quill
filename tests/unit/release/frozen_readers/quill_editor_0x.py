"""FROZEN COPY -- the GitHub-listing half of QUILL 0.7.0 Beta 1 to 0.9.0 Beta 3's
update check (the full editor, before release channels).

Copied from ``quill/core/updates.py`` at tag ``v0.9.0-beta.3``; ``select_latest``
is byte-identical at ``v0.7.0-beta.1``, ``v0.8.0-beta.1`` and ``v0.9.0-beta.1``,
and ``_version_tuple`` is byte-identical to the one in :mod:`.legacy_github_v1`
(imported from there rather than copied twice). Windows only, so
``_platform_asset_suffixes`` is its Windows branch.

What it does, unlike every sibling's reader: it reads the first page (30) of
the **whole** repository with no app filter, takes the highest
``_version_tuple(tag_name)`` and picks that release's first ``.exe``. A
sibling's tag (``quill-weather-v3.1.1-build.1``) splits at its first hyphen into
the core ``quill`` and reads as 0.0.0, which is why it never outranks QUILL --
and why **no other app may ever take a bare ``v<number>`` tag here**. Every
0.x copy is a pre-release, so it is on the beta path (``include_prereleases``).

Before this, it tries ``updates/.quill-update-feed-v1.json`` (HMAC/Ed25519
manifest). That file is 404 on the live site today (GitHub Pages leaves out
dot-files), which those copies treat as "no manifest" and fall through to here.

Never edit this to make a test pass: installed copies run it.
"""

# ruff: noqa
from __future__ import annotations

from dataclasses import dataclass

from .legacy_github_v1 import _version_tuple, is_newer_version  # identical at v0.9.0-beta.3

PAGE_SIZE = 30

_SKIP_ASSET_SUFFIXES = (
    ".json",
    ".sig",
    ".asc",
    ".pem",
    ".sha256",
    ".sha512",
    ".txt",
    ".sbom",
    ".sbom.json",
)
_SKIP_ASSET_KEYWORDS = ("provenance", "checksum", "sbom", "signature")


@dataclass(frozen=True, slots=True)
class GitHubRelease:
    version: str
    download_url: str
    published_at: str
    notes: str
    prerelease: bool


def _platform_asset_suffixes() -> tuple[str, ...]:
    return (".exe", ".msi", ".zip")


def _pick_asset(assets: list, *, prefer_portable: bool = False) -> str:
    usable: list[tuple[str, str]] = []
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        url = asset.get("browser_download_url")
        name = str(asset.get("name") or "").lower()
        if not url:
            continue
        if name.endswith(_SKIP_ASSET_SUFFIXES):
            continue
        if any(keyword in name for keyword in _SKIP_ASSET_KEYWORDS):
            continue
        usable.append((name, str(url)))
    if prefer_portable:
        for name, url in usable:
            if name.endswith(".zip") and "portable" in name:
                return url
    for suffix in _platform_asset_suffixes():
        for name, url in usable:
            if name.endswith(suffix):
                return url
    return usable[0][1] if usable else ""


def _release_from_json(data: dict, *, prefer_portable: bool = False) -> GitHubRelease:
    download_url = _pick_asset(data.get("assets") or [], prefer_portable=prefer_portable)
    if not download_url:
        download_url = str(data.get("html_url") or "")
    return GitHubRelease(
        version=str(data.get("tag_name") or data.get("name") or "").strip(),
        download_url=download_url,
        published_at=str(data.get("published_at") or "").strip(),
        notes=str(data.get("body") or "").strip(),
        prerelease=bool(data.get("prerelease")),
    )


def releases_from_listing(raw: list, *, prefer_portable: bool = False) -> list[GitHubRelease]:
    """``fetch_releases`` over *raw*, already cut to the first page."""
    return [
        _release_from_json(r, prefer_portable=prefer_portable)
        for r in raw
        if isinstance(r, dict) and not r.get("draft")
    ]


def select_latest(
    releases: list[GitHubRelease], include_prereleases: bool = False
) -> GitHubRelease | None:
    candidates = [r for r in releases if include_prereleases or not r.prerelease]
    if not candidates:
        return None
    return max(candidates, key=lambda r: _version_tuple(r.version))
