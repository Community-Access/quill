"""FROZEN COPY -- the GitHub-listing update reader of Quill Radio 3.0.1-3.0.4 and
QUILL Lite 1.0.0-1.1.2.

Copied from ``quill/core/updates.py`` and ``quill/core/install_edition.py`` at
tag ``quill-radio-v3.0.4`` (commit 73a20cb83). ``git diff`` shows the reading,
ranking and asset-picking code is byte-identical at every tag from
``quill-radio-v3.0.1`` and ``quill-lite-v1.0.0`` to ``quill-lite-v1.1.2`` (only
a docstring in ``install_edition`` moved). Those copies are installed and can
never be changed, so this file must never be "fixed" either: if today's
releases stop satisfying it, the release is what has to change.

Only the network call is removed: :func:`releases_from_listing` is
``fetch_app_releases`` with the ``urlopen`` replaced by the listing it would
have read. That reader asked GitHub for the default page and nothing else
(no ``per_page``, no ``Link`` header), so it sees the newest **30** releases of
the whole repository: :data:`PAGE_SIZE`.

Used by ``tests/unit/release/test_upgrade_paths.py`` (the upgrade-path
contract, ``docs/release/upgrade-path-contract.md``).
"""

# ruff: noqa
from __future__ import annotations

import re
from dataclasses import dataclass

GITHUB_RELEASES_API = "https://api.github.com/repos/Community-Access/quill/releases"
#: The reader sends no ``per_page`` and follows no ``next`` link.
PAGE_SIZE = 30

_STABLE_PRERELEASE_RANK = (9, 0, 0)

# install_edition @ quill-radio-v3.0.4
PORTABLE = "portable"
COMPANION = "companion"
INSTALLER_LITE = "installer-lite"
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
        return name.endswith(".zip") and "portable" in name
    if edition == COMPANION:
        return name.endswith(".zip") and "companion" in name
    if edition == INSTALLER_LITE:
        return name.endswith(".exe") and "lite" in name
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
) -> str:
    # ``edition`` stands in for ``install_edition.detect()`` (it read the
    # install folder); Radio and QUILL Lite both call with match_edition=False.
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
    installer = portable = ""
    for name, url in candidates:
        if "-portable-" in name and name.endswith(".zip"):
            portable = url
        elif "-setup-" in name and name.endswith(".exe"):
            installer = url
    if prefer_portable and portable:
        return portable
    return installer or portable


def _app_version_from_tag(tag: str) -> str:
    match = re.search(r"(\d+\.\d+(?:\.\d+)?(?:[-.][0-9A-Za-z.]+)?)\s*$", tag or "")
    return match.group(1) if match else (tag or "").strip()


def releases_from_listing(
    raw: list,
    app_prefix: str,
    *,
    prefer_portable: bool,
    match_edition: bool = False,
    edition: str = "",
) -> list[GitHubRelease]:
    """``fetch_app_releases`` over *raw*, already cut to what the reader saw."""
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


def select_latest(
    releases: list[GitHubRelease], include_prereleases: bool = False
) -> GitHubRelease | None:
    candidates = [
        r for r in releases if (include_prereleases or not r.prerelease) and r.has_platform_asset
    ]
    if not candidates:
        return None
    return max(candidates, key=lambda r: _version_tuple(r.version))


def is_newer_version(current: str, available: str) -> bool:
    return _version_tuple(available) > _version_tuple(current)


def _version_tuple(value: str) -> tuple[int, int, int, tuple[int, int, int]]:
    cleaned = value.strip().lstrip("v")
    space_match = re.match(
        r"^(\d+\.\d+(?:\.\d+)?)\s+"
        r"(alpha|beta|release\s+candidate|rc|dev)"
        r"\.?\s*(\d*)([a-z]?)\b",
        cleaned,
        re.I,
    )
    if space_match:
        base, label, number, patch = space_match.groups()
        label_key = label.strip().lower()
        if label_key == "release candidate":
            label_key = "rc"
        cleaned = f"{base}-{label_key}{number}{patch}"
    core, separator, suffix = cleaned.partition("-")
    parts = core.split(".")
    integers: list[int] = []
    for index in range(3):
        if index < len(parts):
            token = "".join(char for char in parts[index] if char.isdigit())
            integers.append(int(token or "0"))
        else:
            integers.append(0)
    prerelease = _prerelease_rank(suffix) if separator else _STABLE_PRERELEASE_RANK
    return integers[0], integers[1], integers[2], prerelease


def _prerelease_rank(suffix: str) -> tuple[int, int, int]:
    lowered = suffix.strip().lower()
    if lowered.startswith("rc"):
        tier = 2
    elif lowered.startswith(("beta", "b")):
        tier = 1
    else:
        tier = 0
    number_match = re.search(r"(\d+)", lowered)
    number = int(number_match.group(1)) if number_match else 0
    post = 0
    letter_match = re.search(r"\d([a-z])", lowered)
    post_match = re.search(r"post(\d+)", lowered)
    if letter_match:
        post = ord(letter_match.group(1)) - ord("a") + 1
    elif post_match:
        post = int(post_match.group(1))
    return tier, number, post
