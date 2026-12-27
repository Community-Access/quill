"""The two things QuillVille reads from the network: the app list and the releases.

``quillville-hub.md`` section 11 names three outbound calls. Two are here; the
third, the asset download, is the self-updater's own
:func:`quill.core.updates.download_release_asset`, called from :mod:`.actions`.

1. **The catalogue** (:func:`fetch_catalogue_bytes`): one HTTPS GET of the
   published file on GitHub Pages, over the verified TLS context, through the
   updater's HTTPS + trusted-host check, read with :func:`read_capped`. The
   address can be redirected by ``QUILL_QUILLVILLE_CATALOG_URL`` **in a
   development build only** (``QUILL_DEV_BUILD=1``); a public build ignores it.
   The signature is what makes the file trustworthy, so the override can only
   change where to look, never what is accepted.
2. **The releases listing** (:func:`fetch_releases_payload`): the shared
   Community-Access/quill GitHub Releases list, fetched **once** through the
   updater's own paged reader (:func:`quill.core.updates._fetch_release_json`)
   and resolved for every app from that one payload (:func:`app_releases`,
   :func:`index_releases`) -- never one API call per row. An app released
   from a repository of its own (``AppEntry.release_repo``) is read from that
   repository's listing, once per repository, through the same reader
   (:func:`fetch_external_releases`); each release is marked with where it came
   from, so no row can take another repository's files.

Both are made only on an explicit Refresh or by the background check when
"Check for Updates Automatically" is on; the caller decides, nothing here
schedules anything.

wx-free and strict-typed.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from quill.core.quillville.catalog import (
    AppEntry,
    CatalogueError,
    MergeResult,
    RemoteCatalogue,
    merge_catalogues,
)
from quill.core.quillville.signature import (
    CatalogueSignatureError,
    PublicKeySource,
    load_cached_catalogue,
    save_cached_catalogue,
    verify_catalogue_text,
)
from quill.core.text_utils import plain_notes

__all__ = [
    "CATALOG_URL_ENV",
    "COULD_NOT_CHECK",
    "DEFAULT_CATALOG_URL",
    "AppRelease",
    "CatalogueCheck",
    "REPO_FIELD",
    "UNREAD_FIELD",
    "app_releases",
    "catalogue_url",
    "check_catalogue",
    "fetch_catalogue_bytes",
    "fetch_external_releases",
    "fetch_releases_payload",
    "find_release_for_version",
    "index_releases",
    "latest_release",
    "load_catalogue",
    "release_notes_since",
    "release_repos",
    "unread_app_keys",
]

DEFAULT_CATALOG_URL = "https://community-access.github.io/quill/updates/quillville-catalog-v1.json"
CATALOG_URL_ENV = "QUILL_QUILLVILLE_CATALOG_URL"
_USER_AGENT = "QuillVille/1"

#: Said in the status bar when a fetched catalogue is refused (section 4.3).
COULD_NOT_CHECK = "The app list could not be checked."

#: ``(url) -> bytes``: the catalogue GET, injectable so tests never touch the network.
Getter = Callable[[str], bytes]


def catalogue_url() -> str:
    """Where the catalogue is read from: the override in a development build only."""
    from quill.core.app_launcher import is_dev_build

    if is_dev_build():
        override = os.environ.get(CATALOG_URL_ENV, "").strip().strip("'\"").strip()
        if override:
            return override
    return DEFAULT_CATALOG_URL


def fetch_catalogue_bytes(url: str | None = None, *, timeout: int = 15) -> bytes:
    """One HTTPS GET of the published catalogue (GATE-9 reviewed site).

    Raises ``ValueError`` for an address that is not HTTPS on a trusted host
    and ``OSError`` (``URLError``) when it cannot be reached.
    """
    from urllib.request import Request, urlopen

    from quill.core.net import verified_ssl_context
    from quill.core.net_read import read_capped
    from quill.core.updates import _validate_remote_url

    target = url or catalogue_url()
    _validate_remote_url(target)
    request = Request(target, headers={"User-Agent": _USER_AGENT})
    with urlopen(request, timeout=timeout, context=verified_ssl_context()) as response:  # noqa: S310 - https and trusted host checked above
        return read_capped(response)


@dataclass(frozen=True, slots=True)
class CatalogueCheck:
    """The outcome of one catalogue check."""

    #: ``ok``: fetched, verified and cached. ``offline``: not reachable.
    #: ``invalid``: fetched but refused (unsigned, forged, malformed, unknown schema).
    status: Literal["ok", "offline", "invalid"]
    remote: RemoteCatalogue | None = None
    #: One sentence for the status bar; "" when ``ok``.
    message: str = ""
    #: The technical reason, for the log and a support report.
    detail: str = ""


def check_catalogue(
    data_dir: Path,
    *,
    getter: Getter | None = None,
    public_key: PublicKeySource | None = None,
) -> CatalogueCheck:
    """Fetch, verify and cache the catalogue. Never raises.

    On anything but success the cache is left exactly as it was, so the
    caller keeps showing what it had (section 4.3 step 2).
    """
    fetch: Getter = getter or (lambda url: fetch_catalogue_bytes(url))
    try:
        data = fetch(catalogue_url())
    except Exception as exc:  # noqa: BLE001 - offline is an answer, not a crash
        return CatalogueCheck(
            "offline",
            message="Could not reach the app list. Showing the apps QuillVille already knows.",
            detail=str(exc),
        )
    try:
        remote, raw = verify_catalogue_text(data, public_key=public_key)
    except (CatalogueError, CatalogueSignatureError) as exc:
        return CatalogueCheck("invalid", message=COULD_NOT_CHECK, detail=str(exc))
    save_cached_catalogue(data_dir, raw)
    return CatalogueCheck("ok", remote=remote)


def load_catalogue(
    data_dir: Path,
    *,
    remote: RemoteCatalogue | None = None,
    public_key: PublicKeySource | None = None,
) -> MergeResult:
    """The catalogue to show: *remote*, else the verified cache, over the built-in one."""
    from quill.core.quillville.builtin import builtin_catalogue

    source = (
        remote if remote is not None else load_cached_catalogue(data_dir, public_key=public_key)
    )
    return merge_catalogues(builtin_catalogue(), source)


# -- releases --------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AppRelease:
    """One release of one app, resolved from the shared listing."""

    app_key: str
    version: str
    tag: str
    published_at: str
    notes: str
    prerelease: bool
    #: ``installer`` or ``portable``.
    kind: str
    asset_name: str
    url: str
    #: SHA-256 hex GitHub published for the asset; "" when it published none.
    digest: str


def fetch_releases_payload(api_url: str | None = None, *, timeout: int = 10) -> list[object]:
    """The shared releases listing, once, through the updater's paged reader.

    Raises on network or parse failure; the caller says "could not check for
    updates" and keeps every installed app openable (section 2, promise 4).
    """
    from quill.core import updates

    return updates._fetch_release_json(api_url or updates.resolve_releases_api_url(), timeout)


#: Each release read from an app's own repository carries the repository here.
REPO_FIELD = "quillville_repo"
#: A repository whose listing could not be read is one row with this set.
UNREAD_FIELD = "quillville_unread"

_REPO_RE = re.compile(r"^Community-Access/[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")


def release_repos(apps: Iterable[AppEntry]) -> tuple[str, ...]:
    """Every repository other than QUILL's that an app in *apps* is released from."""
    return tuple(sorted({app.release_repo for app in apps if app.release_repo}))


def fetch_external_releases(
    repos: Iterable[str],
    *,
    fetch: Callable[[str], list[object]] | None = None,
    timeout: int = 10,
) -> list[object]:
    """Each repository's releases, every one marked with :data:`REPO_FIELD`. Never raises.

    One listing per repository, through the updater's paged reader. A
    repository that cannot be read is one row marked :data:`UNREAD_FIELD`, so
    its apps are "not checked" rather than "nothing published"
    (:func:`unread_app_keys`) and every other app is unaffected.
    """
    from quill.core import updates

    reader = fetch or (lambda url: updates._fetch_release_json(url, timeout))
    rows: list[object] = []
    for repo in repos:
        if not _REPO_RE.fullmatch(repo) or ".." in repo:
            continue  # the catalogue refuses such a name; never build a URL from one
        try:
            listing = reader(f"https://api.github.com/repos/{repo}/releases")
        except Exception:  # noqa: BLE001 - an unreadable repository is an answer
            rows.append({REPO_FIELD: repo, UNREAD_FIELD: True})
            continue
        rows.extend({**item, REPO_FIELD: repo} for item in listing if isinstance(item, dict))
    return rows


def unread_app_keys(apps: Iterable[AppEntry], payload: object) -> frozenset[str]:
    """The apps whose own repository's listing could not be read on this check."""
    if not isinstance(payload, list):
        return frozenset()
    unread = {
        str(item.get(REPO_FIELD))
        for item in payload
        if isinstance(item, dict) and item.get(UNREAD_FIELD)
    }
    return frozenset(app.key for app in apps if app.release_repo and app.release_repo in unread)


def _external_releases(app: AppEntry, payload: list[object], *, portable: bool) -> list[AppRelease]:
    """*app*'s releases from its own repository: each file named exactly by its pattern."""
    from quill.core.update_digest import asset_digest_for_url
    from quill.core.updates import _app_version_from_tag
    from quill.core.versioning import ReleaseVersion

    kind = "portable.zip" if portable else "setup.exe"
    found: list[AppRelease] = []
    for release in payload:
        if not isinstance(release, dict) or release.get("draft") or release.get(UNREAD_FIELD):
            continue
        if release.get(REPO_FIELD) != app.release_repo:
            continue
        assets = release.get("assets")
        if not isinstance(assets, list):
            continue
        tag = str(release.get("tag_name") or "")
        version = _app_version_from_tag(tag)
        parsed = ReleaseVersion.try_parse(version)
        if parsed is None or parsed.build:
            continue
        wanted = app.asset_pattern.format(version=version, kind=kind)
        prefix = f"https://github.com/{app.release_repo}/releases/download/".lower()
        for asset in assets:
            if not isinstance(asset, dict) or str(asset.get("name") or "") != wanted:
                continue
            url = str(asset.get("browser_download_url") or "")
            if not url.lower().startswith(prefix):
                continue
            found.append(
                AppRelease(
                    app_key=app.key,
                    version=version,
                    tag=tag,
                    published_at=str(release.get("published_at") or "").strip(),
                    notes=plain_notes(str(release.get("body") or "")),
                    prerelease=bool(release.get("prerelease")),
                    kind="portable" if portable else "installer",
                    asset_name=wanted,
                    url=url,
                    digest=asset_digest_for_url(assets, url),
                )
            )
            break
    return found


def _kind_markers(portable: bool) -> tuple[str, str]:
    return ("-portable-", ".zip") if portable else ("-setup-", ".exe")


def app_releases(
    app: AppEntry,
    apps: Iterable[AppEntry],
    payload: object,
    *,
    portable: bool,
) -> tuple[AppRelease, ...]:
    """Every release in *payload* with an asset for *app* in this edition, newest first.

    *apps* is the whole catalogue: an asset belongs to the app with the
    **longest** matching prefix, because ``Quill`` (QUILL's own) is a prefix
    of every sibling's ``Quill-Radio``. Drafts, non-HTTPS assets and the
    retired thin and Companion editions are never offered.
    """
    from quill.core.install_edition import INSTALLER_FULL, PORTABLE, matches_asset
    from quill.core.update_digest import asset_digest_for_url
    from quill.core.updates import _app_version_from_tag
    from quill.core.versioning import sort_key

    if not isinstance(payload, list):
        return ()
    if app.release_repo:
        external = _external_releases(app, payload, portable=portable)
        external.sort(key=lambda item: sort_key(item.version), reverse=True)
        return tuple(external)
    prefix = app.asset_prefix.lower()
    rivals = [
        other.asset_prefix.lower()
        for other in apps
        if other.key != app.key and len(other.asset_prefix) > len(app.asset_prefix)
    ]
    needle, ext = _kind_markers(portable)
    edition = PORTABLE if portable else INSTALLER_FULL
    found: list[AppRelease] = []
    for release in payload:
        if not isinstance(release, dict) or release.get("draft"):
            continue
        if release.get(REPO_FIELD):
            continue  # another repository's release: only its own app reads it
        assets = release.get("assets")
        if not isinstance(assets, list):
            continue
        for asset in assets:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name") or "")
            url = str(asset.get("browser_download_url") or "")
            low = name.lower()
            if not low.startswith(prefix) or any(low.startswith(rival) for rival in rivals):
                continue
            if not url.lower().startswith("https://") or needle not in low or not low.endswith(ext):
                continue
            if not matches_asset(edition, name, app_prefix=app.asset_prefix):
                continue
            tag = str(release.get("tag_name") or release.get("name") or "")
            found.append(
                AppRelease(
                    app_key=app.key,
                    version=_app_version_from_tag(tag),
                    tag=tag,
                    published_at=str(release.get("published_at") or "").strip(),
                    notes=plain_notes(str(release.get("body") or "")),
                    prerelease=bool(release.get("prerelease")),
                    kind="portable" if portable else "installer",
                    asset_name=name,
                    url=url,
                    digest=asset_digest_for_url(assets, url),
                )
            )
            break
    found.sort(key=lambda item: sort_key(item.version), reverse=True)
    return tuple(found)


def index_releases(
    apps: Sequence[AppEntry], payload: object, *, portable: bool
) -> dict[str, tuple[AppRelease, ...]]:
    """:func:`app_releases` for every app, from the one shared *payload*."""
    return {app.key: app_releases(app, apps, payload, portable=portable) for app in apps}


def latest_release(
    releases: Iterable[AppRelease], *, include_prereleases: bool = False
) -> AppRelease | None:
    """The newest release a person on this channel is offered, by version."""
    from quill.core.versioning import sort_key

    eligible = [item for item in releases if include_prereleases or not item.prerelease]
    if not eligible:
        return None
    return max(eligible, key=lambda item: sort_key(item.version))


def find_release_for_version(releases: Iterable[AppRelease], version: str) -> AppRelease | None:
    """The release of exactly *version* (what Repair reinstalls), or None."""
    from quill.core.versioning import sort_key

    wanted = sort_key(version)
    return next((item for item in releases if sort_key(item.version) == wanted), None)


def release_notes_since(
    releases: Iterable[AppRelease],
    installed_version: str,
    *,
    include_prereleases: bool = False,
) -> tuple[AppRelease, ...]:
    """What's New: every release newer than *installed_version*, newest first.

    With nothing installed (``""``), every release is new.
    """
    from quill.core.versioning import is_newer, sort_key

    newer = [
        item
        for item in releases
        if (include_prereleases or not item.prerelease)
        and (not installed_version or is_newer(installed_version, item.version))
    ]
    newer.sort(key=lambda item: sort_key(item.version), reverse=True)
    return tuple(newer)
