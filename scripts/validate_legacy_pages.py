"""Offline, read-only Pages preflight for the full editor's legacy beta feed.

A release owner must first verify the actual published installer and approve
the exact signed v1 bytes. No download, signing, feed rewrite or deployment.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from quill.core import updates
from quill.core.updater.feed import parse_feed, verify_feed_bytes
from quill.core.versioning import ReleaseVersion

_LEGACY = "updates/.quill-update-feed-v1.json"


def validate(root: Path, approved: str) -> None:
    """Allow just the reviewed manifest and an empty Pages marker."""
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Remove links from the staged site before including hidden files.")
        if path.name.startswith(".") and path.relative_to(root).as_posix() != _LEGACY:
            if path == root / ".nojekyll" and path.is_file() and path.stat().st_size == 0:
                continue
            raise ValueError("Review unexpected hidden content in the staged site.")
    data = (root / _LEGACY).read_bytes()
    if not approved or hashlib.sha256(data).hexdigest() != approved:
        raise ValueError("Obtain approval for the exact signed legacy feed before staging it.")
    manifest = updates.parse_update_manifest(data.decode("utf-8"))
    if updates.verify_manifest_ed25519(manifest) is not True:
        raise ValueError("A verified Ed25519 legacy signature is required.")
    catalog = root / "updates/v2/quill.json"
    raw = catalog.read_bytes()
    if not verify_feed_bytes(raw, catalog.with_suffix(".json.sig").read_text(encoding="utf-8")):
        raise ValueError("Verify the full QUILL release list before staging the legacy feed.")
    listing = parse_feed(raw, app_key="quill")
    current = listing.current("beta")
    if listing.is_expired() or current is None:
        raise ValueError("The full QUILL beta listing is missing or expired.")
    version = ReleaseVersion.parse(manifest.version)
    asset = current.asset("installer")
    if (
        version.stage != "beta"
        or not version.same_release(ReleaseVersion.parse(current.version))
        or not asset
        or asset.size <= 0
        or asset.url != manifest.download_url
    ):
        raise ValueError(
            "Check the full editor beta version and Windows installer against the signed list."
        )


if __name__ == "__main__":
    validate(Path("site-root"), os.environ.get("QUILL_APPROVED_V1_SHA256", ""))
