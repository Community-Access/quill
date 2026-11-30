"""The SHA-256 GitHub publishes beside a release asset.

Split out of :mod:`quill.core.updates` (GATE-11): both the main release reader
and the sibling-app reader need it, and a download is verified only when this
finds a digest to verify against.
"""

from __future__ import annotations

import re

__all__ = ["asset_digest_for_url", "has_verified_digest", "UNVERIFIED_UPDATE_WARNING"]


def asset_digest_for_url(assets: object, url: str) -> str:
    """SHA-256 hex for the asset at *url* from GitHub's ``digest`` field, or ""."""
    if not url or not isinstance(assets, list):
        return ""
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        if str(asset.get("browser_download_url") or "") != url:
            continue
        digest = str(asset.get("digest") or "").strip().lower()
        if digest.startswith("sha256:"):
            candidate = digest.split(":", 1)[1]
            if re.fullmatch(r"[0-9a-f]{64}", candidate):
                return candidate
        return ""
    return ""


#: Said in the update dialogs when a release carries no digest to check the
#: download against (#2649).
UNVERIFIED_UPDATE_WARNING = (
    "This update could not be verified: the release published no checksum for it, so "
    "QUILL will not run it for you. Select 'Open folder' to find the file, and only run "
    "it if you trust where it came from."
)


def has_verified_digest(release: object) -> bool:
    """True when *release* carries a SHA-256 the download was checked against.

    An empty digest means ``download_release_asset`` skipped hashing, so the file
    is unverified; an installer that runs elevated must never be launched on that
    footing (#2649).
    """
    digest = str(getattr(release, "download_digest", "") or "").strip().lower()
    return re.fullmatch(r"[0-9a-f]{64}", digest) is not None
