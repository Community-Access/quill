"""Offline, read-only Pages preflight for the full editor's 1.0 feed.

A release owner must first verify the actual published installer and approve
the exact signed v1 bytes. No download, signing, feed rewrite or deployment.
"""

from __future__ import annotations

import argparse
import hashlib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from quill.core import updates
from quill.core.updater.feed import FeedError, parse_feed, verify_feed_bytes
from quill.core.versioning import ReleaseVersion

_LEGACY = "updates/.quill-update-feed-v1.json"


@dataclass(frozen=True)
class Approval:
    version: str
    channel: str
    url: str
    installer_sha256: str
    manifest_sha256: str


def validate(root: Path, installer: Path, approved: Approval) -> None:
    """Allow just the reviewed manifest and an empty Pages marker."""
    if approved.version not in ("1.0", "1.0.0") or approved.channel not in ("stable", "beta"):
        raise ValueError("Supply the approved full-editor 1.0 version and release channel.")
    if root.is_symlink() or installer.is_symlink() or not installer.is_file():
        raise ValueError("Provide a local staged site and the approved installer file.")
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("Remove links from the staged site before including hidden files.")
        if path.name.startswith(".") and path.relative_to(root).as_posix() != _LEGACY:
            if path == root / ".nojekyll" and path.is_file() and path.stat().st_size == 0:
                continue
            raise ValueError("Review unexpected hidden content in the staged site.")
    data = (root / _LEGACY).read_bytes()
    if hashlib.sha256(data).hexdigest() != approved.manifest_sha256:
        raise ValueError("Obtain approval for the exact signed legacy feed before staging it.")
    manifest = updates.parse_update_manifest(data.decode("utf-8"))
    if updates.verify_manifest_ed25519(manifest) is not True:
        raise ValueError("A verified Ed25519 legacy signature is required.")
    catalog = root / "updates/v2/quill.json"
    raw = catalog.read_bytes()
    if not verify_feed_bytes(raw, catalog.with_suffix(".json.sig").read_text(encoding="utf-8")):
        raise ValueError("Verify the full QUILL release list before staging the legacy feed.")
    try:
        listing = parse_feed(raw, app_key="quill")
    except FeedError as exc:
        raise ValueError("Supply the signed release list for the full editor.") from exc
    current = listing.current(approved.channel)
    if listing.is_expired() or current is None:
        raise ValueError("The approved channel is missing or its release list has expired.")
    version = ReleaseVersion.parse(approved.version)
    asset = current.asset("installer")
    url = urlsplit(approved.url)
    parts = url.path.split("/")
    if (
        not version.same_release(ReleaseVersion.parse(manifest.version))
        or not version.same_release(ReleaseVersion.parse(current.version))
        or asset is None
        or asset.url != approved.url
        or manifest.download_url != approved.url
        or url.scheme != "https"
        or url.netloc != "github.com"
        or url.query
        or url.fragment
        or len(parts) != 7
        or parts[1:5] != ["Community-Access", "quill", "releases", "download"]
        or not parts[5]
        or parts[6] != asset.name
        or asset.name != f"Quill-for-All-Setup-{approved.version}.exe"
        or asset.size <= 0
        or asset.size != installer.stat().st_size
        or asset.sha256 != approved.installer_sha256
    ):
        raise ValueError("Check the approved version, channel and full-editor Windows installer.")
    with installer.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != approved.installer_sha256:
            raise ValueError("The local installer differs from the approved signed listing.")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("installer", type=Path)
    for field in ("version", "channel", "url", "installer-sha256", "manifest-sha256"):
        parser.add_argument("--" + field, required=True)
    args = parser.parse_args(argv)
    approved = Approval(
        args.version, args.channel, args.url, args.installer_sha256, args.manifest_sha256
    )
    try:
        validate(args.site, args.installer, approved)
    except (ValueError, OSError, FeedError) as error:
        parser.error(str(error))
    print("The signed feeds and local installer match the approved QUILL 1.0 candidate.")
    print("Publisher identity, live availability and installed-client checks remain separate.")


if __name__ == "__main__":
    main()
