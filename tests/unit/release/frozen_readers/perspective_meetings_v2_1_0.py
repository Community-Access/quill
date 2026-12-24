# fmt: off
# ruff: noqa
"""FROZEN COPY -- the update reader of Perspective Meetings for Windows 2.1.0.

Copied from ``perspective_meetings/updater.py`` at tag ``v2.1.0`` of
``Community-Access/perspective-meetings-windows`` (commit ebb278f). From
"Manual update checking" on, the file is byte for byte that file: nothing
was taken out and no import changed, because the reader imports only the
standard library and ``cryptography``. Its network methods (``check``,
``_get``, ``stage_artifact``) and build hooks (``build_checker``,
``write_check_report``) are here but never called: the gate drives the
offline half, ``UpdateChecker._validate`` over bytes and a signature, which
is what ``check`` runs on what it fetched.

What the build was configured with is ``perspective_meetings/update_config.py``
at the same tag, recorded at the end as :data:`FROZEN_CONFIG` (data, not a
copy): the list ``.../quill/updates/v2/perspectivemeetings.json`` on
``community-access.github.io``, the app ``perspectivemeetings``, the channel
``stable`` (fixed in the build) and the one pinned key ``quill-feed-2026``.

Perspective Meetings 2.0.0, and 2.1.0 copies downloaded before that release
was refreshed on 2026-12-24, have no update reader at all (its release notes
say so). Installed copies cannot be changed, so neither may this: if a feed
today's publisher writes stops passing it, the publisher is what is wrong
(``docs/release/upgrade-path-contract.md``). Used by
``tests/unit/release/test_upgrade_paths.py``.

----

Manual update checking against the family's signed release list.

**The list.** QUILL publishes one signed release list per app, the
``quillville-release-feed/2`` format, at ``updates/v2/<app>.json`` on its site
with a detached minisign-shaped signature beside it (``<app>.json.sig``).
Perspective Meetings is the app ``perspectivemeetings``. Reading the same list
QUILL's own apps read means there is one publisher, one signing key and one
place a release is promoted or withdrawn, instead of a second private format
that nobody else would sign.

**What is trusted, in order** (the same rules QUILL's client applies):

1. The Ed25519 signature over the exact bytes served, against a key pinned in
   this build (:mod:`perspective_meetings.update_config`). Nothing unsigned is
   ever used, and a bad signature is a failed check, never a fallback.
2. ``app`` must be ``perspectivemeetings`` and ``format`` the v2 format.
3. ``sequence`` only goes up: the highest one seen is remembered beside the
   local data, so an older signed list served again (a replay) is refused.
4. ``expires_at``: a list past its date is refused, so a list frozen in time
   cannot keep anyone on an old version forever.

**Where requests may go.** Every URL must be HTTPS on port 443 with no user
information. Redirects are followed only to hosts on an explicit allowlist for
that request, never to anywhere else, at most :data:`MAX_REDIRECTS` times:

* the list: :data:`FEED_HOSTS` (the GitHub Pages host, which redirects to the
  family's own domain);
* a download: the artifact URL in the signed list must be a release download
  of this app's own repository on ``github.com``, which GitHub answers with a
  redirect to its release-asset storage (:data:`DOWNLOAD_REDIRECT_HOSTS`).

The signature protects the list wherever it is served from; the size and
SHA-256 in the signed list protect a download wherever GitHub stores it. The
host rules are defence in depth, not the trust anchor.

Constructing a checker never contacts the network. Call ``check`` only after
the user asks. ``stage_artifact`` is a separate, explicit download into a new
file; its destination must be in a caller-controlled private directory and must
not be used before the method succeeds. A matching hash does not establish
Authenticode validity; Windows checks the publisher signature when Setup runs.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import http.client
import json
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

FEED_FORMAT = "quillville-release-feed/2"
MAX_METADATA_BYTES = 1024 * 1024
MAX_SIGNATURE_BYTES = 4096
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024
MAX_REDIRECTS = 3
NETWORK_TIMEOUT_SECONDS = 10
NETWORK_DEADLINE_SECONDS = 30
DOWNLOAD_DEADLINE_SECONDS = 15 * 60

#: Where the signed list may be served from (QUILL's GitHub Pages site, which
#: redirects to the family's own domain).
FEED_HOSTS = frozenset({"community-access.github.io", "quillforall.org"})
#: The only place a download may start from: this app's own release downloads.
DOWNLOAD_HOST = "github.com"
DOWNLOAD_PATH_PREFIX = "/Community-Access/perspective-meetings-windows/releases/download/"
#: Where GitHub sends a release download (checked live on 2026-12-23:
#: github.com answers 302 to release-assets.githubusercontent.com; older
#: releases used objects.githubusercontent.com).
DOWNLOAD_REDIRECT_HOSTS = frozenset({
    "release-assets.githubusercontent.com", "objects.githubusercontent.com",
})
RELEASES_PAGE = "https://github.com/Community-Access/perspective-meetings-windows/releases"
USER_AGENT = "PerspectiveMeetings-Updater/2"

_STAGES = {"dev": 0, "alpha": 1, "beta": 2, "rc": 3}
_VERSION = re.compile(
    r"v?(\d{1,5})\.(\d{1,5})\.(\d{1,5})"
    r"(?:-(dev|alpha|beta|rc)(?:\.(\d{1,9}))?)?"
    r"(?:\+(\d{1,9}))?"
)
_TAG = re.compile(r"v\d{1,5}\.\d{1,5}\.\d{1,5}(?:-[a-z]+(?:\.\d{1,9})*)?")
_EDITION_KINDS = {"installer": "installer", "portable": "portable"}


class UpdateError(Exception):
    """A safe, non-sensitive message suitable for an update error dialog."""


class UpdateNotConfigured(UpdateError):
    """The build does not provide both an update feed and its pinned key."""


class UpdateNotPublished(UpdateError):
    """The family site has no release list for this app yet (HTTP 404)."""


def version_key(text: object) -> tuple[int, ...] | None:
    """A sort key for ``2.1.0``, ``2.2.0-beta.1`` or ``2.1.0+2``; None if unreadable.

    The order is QUILL's: dev < alpha < beta < rc < final within one number,
    and a build number after ``+`` breaks a tie (``2.1.0 < 2.1.0+1``).
    """
    match = _VERSION.fullmatch(text.strip()) if isinstance(text, str) else None
    if match is None:
        return None
    major, minor, patch, stage, stage_number, build = match.groups()
    rank = _STAGES[stage] if stage else len(_STAGES)
    return (int(major), int(minor), int(patch), rank, int(stage_number or 0), int(build or 0))


@dataclass(frozen=True)
class Release:
    """The newest listed build for this edition and channel."""

    edition: str
    channel: str
    version: str
    tag: str
    notes: str
    published_at: str
    current_version: str
    artifact_name: str = ""
    artifact_url: str = field(default="", repr=False)
    artifact_size: int = 0
    artifact_sha256: str = ""
    _feed: bytes = field(default=b"", repr=False, compare=False)
    _signature: str = field(default="", repr=False, compare=False)

    @property
    def is_newer(self) -> bool:
        """True when this build is newer than the running one."""
        mine = version_key(self.current_version)
        theirs = version_key(self.version)
        return mine is not None and theirs is not None and theirs > mine

    @property
    def page_url(self) -> str:
        """The release's page on GitHub, built from its checked tag."""
        return f"{RELEASES_PAGE}/tag/{self.tag}"


def _checked_url(url: object, hosts: frozenset[str] | None = None) -> str:
    """Return *url* if it is a plain HTTPS URL (on one of *hosts*, when given)."""
    try:
        if not isinstance(url, str) or len(url) > 4096 or any(
            ord(c) <= 32 or ord(c) >= 127 or c == "\\" for c in url
        ):
            raise ValueError
        parsed = urlsplit(url)
        host = parsed.hostname
        if (
            parsed.scheme != "https"
            or not host
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or not re.fullmatch(r"[a-zA-Z0-9.-]+", host)
            or host.startswith(".")
            or host.endswith(".")
            or ".." in host
            or (parsed.port is not None and parsed.port != 443)
        ):
            raise ValueError
        if hosts is not None and host.lower() not in hosts:
            raise ValueError
        return url
    except (ValueError, TypeError):
        raise UpdateError("Invalid or untrusted update URL.") from None


def _download_url(url: object) -> str:
    """A release download of this app's own repository on github.com, nothing else."""
    try:
        checked = _checked_url(url, frozenset({DOWNLOAD_HOST}))
    except UpdateError:
        raise UpdateError("Update artifact origin is not trusted.") from None
    parsed = urlsplit(checked)
    rest = parsed.path[len(DOWNLOAD_PATH_PREFIX):]
    if (not parsed.path.startswith(DOWNLOAD_PATH_PREFIX) or parsed.query
            or not re.fullmatch(r"[A-Za-z0-9._+-]+/[A-Za-z0-9._+-]+", rest)
            or ".." in rest):
        raise UpdateError("Update artifact origin is not trusted.")
    return checked


class _AllowlistRedirect(HTTPRedirectHandler):
    """Follow a redirect only to an HTTPS host on the allowlist, a few times."""

    max_redirections = MAX_REDIRECTS
    max_repeats = 1

    def __init__(self, hosts: frozenset[str]):
        super().__init__()
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            _checked_url(newurl, self.hosts)
        except UpdateError:
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _opener(redirect_hosts: frozenset[str]):
    return build_opener(ProxyHandler({}), _AllowlistRedirect(redirect_hosts))


def _read_limited(response, limit: int, deadline: float) -> bytes:
    too_large = "Update metadata is too large or invalid."
    length = response.headers.get("Content-Length")
    if length is not None and (not length.isascii() or not length.isdecimal()
                               or int(length) > limit):
        raise UpdateError(too_large)
    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
        raise UpdateError("Unsupported update response encoding.")
    chunks = []
    total = 0
    while True:
        if time.monotonic() > deadline:
            raise UpdateError("Update check timed out.")
        chunk = response.read1(min(65536, limit + 1 - total))
        if not chunk:
            break
        total += len(chunk)
        if total > limit:
            raise UpdateError(too_large)
        chunks.append(chunk)
    return b"".join(chunks)


def _signatures(text: str) -> list[bytes]:
    """Every 64-byte ``sig:`` line of a minisign-shaped sidecar (two in a key rotation)."""
    found = []
    for line in text.splitlines():
        if line.startswith("sig:"):
            try:
                raw = base64.b64decode(line.split(":", 1)[1].strip(), validate=True)
            except (ValueError, binascii.Error):
                continue
            if len(raw) == 64:
                found.append(raw)
    return found


def _text(value: object, limit: int, *, empty: bool = False) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise UpdateError("Invalid update metadata.")
    value = value[:limit]
    if any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise UpdateError("Invalid update metadata.")
    return value


def _moment(text: object) -> datetime:
    if not isinstance(text, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", text):
        raise UpdateError("Invalid update metadata expiration.")
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise UpdateError("Invalid update metadata expiration.") from None


def _json_object(data: bytes) -> dict:
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError
            result[key] = value
        return result

    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=unique_pairs,
                            parse_constant=lambda value: (_ for _ in ()).throw(ValueError()))
        if not isinstance(result, dict):
            raise TypeError
        return result
    except (UnicodeError, ValueError, TypeError, RecursionError):
        raise UpdateError("Invalid update metadata.") from None


class UpdateChecker:
    """A checker configured with a build-supplied feed URL and pinned Ed25519 keys."""

    def __init__(self, *, feed_url: str | None, edition: str | None, channel: str | None,
                 pinned_key: bytes | None = None, pinned_keys: tuple[bytes, ...] = (),
                 app_key: str = "perspectivemeetings", current_version: str = "",
                 state_path: Path | None = None):
        self._feed_url = feed_url
        self._pinned_keys = tuple(pinned_keys) + ((pinned_key,) if pinned_key is not None else ())
        self._edition = edition
        self._channel = channel
        self._app_key = app_key
        self._current_version = current_version
        self._state_path = Path(state_path) if state_path is not None else None

    # -- configuration -----------------------------------------------------------

    def _configuration(self) -> None:
        if not self._feed_url or not self._pinned_keys:
            raise UpdateNotConfigured("Updates are not configured for this build.")
        if any(not isinstance(key, bytes) or len(key) != 32 for key in self._pinned_keys):
            raise UpdateNotConfigured("Update trust is not configured correctly for this build.")
        if self._edition not in _EDITION_KINDS or not isinstance(self._channel, str) \
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", self._channel) \
                or not isinstance(self._app_key, str) \
                or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", self._app_key):
            raise UpdateNotConfigured("Update edition or channel is not configured correctly.")
        try:
            _checked_url(self._feed_url, FEED_HOSTS)
        except UpdateError:
            raise UpdateNotConfigured("The update address for this build is not trusted.") from None

    def check_configuration(self) -> None:
        """Check build-supplied update configuration without network access."""
        self._configuration()
        self._public_keys()

    def _public_keys(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        except ImportError:
            raise UpdateNotConfigured("Update verification support is not installed.") from None
        try:
            return [Ed25519PublicKey.from_public_bytes(key) for key in self._pinned_keys]
        except (ValueError, TypeError):
            raise UpdateNotConfigured(
                "Update trust is not configured correctly for this build.") from None

    # -- the check ---------------------------------------------------------------

    def _get(self, url: str, limit: int, deadline: float) -> bytes:
        request = Request(url, headers={"Accept": "*/*", "Accept-Encoding": "identity",
                                        "User-Agent": USER_AGENT})
        with _opener(FEED_HOSTS).open(request, timeout=NETWORK_TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise UpdateError("Update check failed.")
            return _read_limited(response, limit, deadline)

    def check(self) -> Release:
        """Fetch and verify the signed list; return the newest build for this copy.

        Two HTTPS requests (the list and its signature), only when called.
        """
        self.check_configuration()
        deadline = time.monotonic() + NETWORK_DEADLINE_SECONDS
        try:
            data = self._get(self._feed_url, MAX_METADATA_BYTES, deadline)
            signature = self._get(self._feed_url + ".sig", MAX_SIGNATURE_BYTES, deadline)
        except UpdateError:
            raise
        except HTTPError as error:
            if error.code == 404:
                raise UpdateNotPublished(
                    "No update list has been published for Perspective Meetings yet. "
                    "Try again later, or open the project releases page.") from None
            raise UpdateError("Update check failed; try again later.") from None
        except (URLError, OSError, ValueError, http.client.HTTPException):
            raise UpdateError("Update check failed; try again later.") from None
        release = self._validate(data, signature.decode("utf-8", "replace"))
        self._remember(_json_object(data)["sequence"])
        return release

    def _high_water(self) -> int:
        if self._state_path is None:
            return 0
        try:
            raw = json.loads(self._state_path.read_text(encoding="utf-8"))
            value = raw.get(self._app_key, {}).get("sequence", 0)
            return value if type(value) is int and value >= 0 else 0
        except (OSError, ValueError, AttributeError, RecursionError):
            return 0

    def _remember(self, sequence: int) -> None:
        if self._state_path is None or sequence <= self._high_water():
            return
        try:
            self._state_path.parent.mkdir(parents=True, exist_ok=True)
            payload = json.dumps({self._app_key: {"sequence": sequence}}, indent=2) + "\n"
            handle, temporary = tempfile.mkstemp(dir=self._state_path.parent,
                                                 prefix=".update-state-", suffix=".tmp")
            try:
                with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as stream:
                    stream.write(payload)
                os.replace(temporary, self._state_path)
            except BaseException:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass
                raise
        except OSError:
            return  # Remembering protects against replay; failing to is not an error.

    def _validate(self, data: bytes, signature_text: str) -> Release:
        self._configuration()
        if not isinstance(data, bytes) or len(data) > MAX_METADATA_BYTES:
            raise UpdateError("Invalid update metadata.")
        keys = self._public_keys()
        from cryptography.exceptions import InvalidSignature

        def signed_by_us() -> bool:
            for signature in _signatures(signature_text if isinstance(signature_text, str)
                                         else ""):
                for key in keys:
                    try:
                        key.verify(signature, data)
                    except InvalidSignature:
                        continue
                    return True
            return False

        if not signed_by_us():
            raise UpdateError("Update metadata signature verification failed.")
        feed = _json_object(data)
        if feed.get("format") != FEED_FORMAT or feed.get("app") != self._app_key:
            raise UpdateError("Unsupported or invalid update metadata.")
        sequence = feed.get("sequence")
        if type(sequence) is not int or sequence < 0:
            raise UpdateError("Invalid update metadata.")
        if sequence < self._high_water():
            raise UpdateError("The update list is older than one already seen on this "
                              "computer, so it was not used.")
        if _moment(feed.get("expires_at")) <= datetime.now(timezone.utc):
            raise UpdateError("Update metadata has expired.")
        releases = feed.get("releases")
        if not isinstance(releases, list):
            raise UpdateError("Invalid update metadata.")
        wanted = _EDITION_KINDS[self._edition]
        best = None
        for entry in releases:
            if not isinstance(entry, dict) or entry.get("revoked") is not False:
                continue
            channels = entry.get("channels")
            if not isinstance(channels, list) or self._channel not in channels:
                continue
            key = version_key(entry.get("version"))
            assets = entry.get("assets")
            if key is None or not isinstance(assets, list):
                continue
            asset = next((a for a in assets if isinstance(a, dict)
                          and a.get("kind") == wanted), None)
            if asset is not None and (best is None or key > best[0]):
                best = (key, entry, asset)
        if best is None:
            raise UpdateError("The update list has no release for this edition yet.")
        _key, entry, asset = best
        tag = entry.get("tag")
        if not isinstance(tag, str) or not _TAG.fullmatch(tag):
            raise UpdateError("Invalid update metadata.")
        url = _download_url(asset.get("url"))
        size = asset.get("size")
        digest = asset.get("sha256")
        name = _text(asset.get("name"), 255)
        if type(size) is not int or not 0 < size <= MAX_ARTIFACT_BYTES \
                or not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest) \
                or not re.fullmatch(r"[A-Za-z0-9._+-]+", name) \
                or not url.endswith(f"/{tag}/{name}"):
            raise UpdateError("Invalid update artifact metadata.")
        return Release(
            edition=self._edition, channel=self._channel, version=entry["version"], tag=tag,
            notes=_text(entry.get("notes_summary", ""), 16384, empty=True),
            published_at=_text(entry.get("published_at", ""), 40, empty=True),
            current_version=self._current_version, artifact_name=name, artifact_url=url,
            artifact_size=size, artifact_sha256=digest, _feed=data,
            _signature=signature_text,
        )

    def _validated_release(self, release: Release) -> Release:
        if not isinstance(release, Release):
            raise UpdateError("Invalid update metadata.")
        verified = self._validate(release._feed, release._signature)
        if release != verified:
            raise UpdateError("Update metadata has changed.")
        return verified

    # -- downloads ---------------------------------------------------------------

    def stage_artifact(self, release: Release, destination) -> None:
        """Explicitly download to a new file in a private staging directory.

        Call only after the user has approved the download. Success means size
        and hash match the signed list, not that the file is safe to execute.
        """
        verified = self._validated_release(release)
        try:
            stream = open(destination, "xb")  # noqa: SIM115
        except (OSError, ValueError, TypeError):
            raise UpdateError("Could not create a new update staging file.") from None

        complete = False
        try:
            with stream:
                request = Request(verified.artifact_url, headers={
                    "Accept": "application/octet-stream", "Accept-Encoding": "identity",
                    "User-Agent": USER_AGENT,
                })
                opener = _opener(DOWNLOAD_REDIRECT_HOSTS)
                deadline = time.monotonic() + DOWNLOAD_DEADLINE_SECONDS
                digest = hashlib.sha256()
                size = 0
                with opener.open(request, timeout=NETWORK_TIMEOUT_SECONDS) as response:
                    if response.status != 200:
                        raise UpdateError("Update download failed.")
                    length = response.headers.get("Content-Length")
                    if length is not None and (
                        not length.isascii() or not length.isdecimal()
                        or int(length) != verified.artifact_size
                    ):
                        raise UpdateError("Update artifact size verification failed.")
                    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
                        raise UpdateError("Unsupported update response encoding.")
                    while True:
                        if time.monotonic() > deadline:
                            raise UpdateError("Update download timed out.")
                        chunk = response.read1(min(1024 * 1024, verified.artifact_size + 1 - size))
                        if not chunk:
                            break
                        size += len(chunk)
                        if size > verified.artifact_size:
                            raise UpdateError("Update artifact size verification failed.")
                        digest.update(chunk)
                        stream.write(chunk)
                if size != verified.artifact_size or digest.hexdigest() != verified.artifact_sha256:
                    raise UpdateError("Update artifact integrity verification failed.")
                self._validated_release(release)
            complete = True
        except UpdateError:
            raise
        except (HTTPError, URLError, OSError, ValueError, http.client.HTTPException):
            raise UpdateError("Update download failed; try again later.") from None
        finally:
            if not complete:
                try:
                    os.unlink(destination)
                except FileNotFoundError:
                    pass
                except OSError:
                    raise UpdateError(
                        "Could not remove the incomplete update staging file.") from None

    def verify_artifact(self, release: Release, path) -> None:
        """Verify a local file against fresh signature, expiry, size and digest."""
        verified = self._validated_release(release)
        digest = hashlib.sha256()
        size = 0
        try:
            with open(path, "rb") as stream:
                while True:
                    chunk = stream.read(min(1024 * 1024, verified.artifact_size + 1 - size))
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > verified.artifact_size:
                        raise UpdateError("Update artifact size verification failed.")
                    digest.update(chunk)
        except (OSError, ValueError, TypeError):
            raise UpdateError("Could not read the update artifact.") from None
        if size != verified.artifact_size or digest.hexdigest() != verified.artifact_sha256:
            raise UpdateError("Update artifact integrity verification failed.")


def build_checker(state_dir: Path | None = None) -> UpdateChecker:
    """The checker this build is configured with (no network until ``check``)."""
    from . import __version__, update_config
    from .runtime_paths import edition

    return UpdateChecker(
        feed_url=update_config.feed_url(),
        pinned_keys=update_config.pinned_keys(),
        edition="portable" if edition() == "portable" else "installer",
        channel=update_config.CHANNEL,
        app_key=update_config.APP_KEY,
        current_version=__version__,
        state_path=(Path(state_dir) / "update-feed-state.json") if state_dir else None,
    )


def write_check_report(target: Path) -> int:
    """Run one update check and write its outcome as JSON to *target* (support aid).

    ``Perspective Meetings.exe --update-check-report <file>`` runs this without
    opening a window: it makes the same two HTTPS requests as Check now, stores
    nothing in the data folder, and downloads nothing.
    """
    from . import __version__

    report: dict[str, object] = {"app_version": __version__}
    try:
        release = build_checker().check()
    except UpdateError as error:
        report.update(status=type(error).__name__, message=str(error))
        code = 1
    else:
        report.update(status="ok", newer=release.is_newer, version=release.version,
                      tag=release.tag, edition=release.edition,
                      artifact=release.artifact_name, size=release.artifact_size,
                      sha256=release.artifact_sha256)
        code = 0
    Path(target).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return code


# -- not part of the copy: update_config.py at v2.1.0, as data --
FROZEN_CONFIG = {
    "app_key": "perspectivemeetings",
    "channel": "stable",
    "feed_url": "https://community-access.github.io/quill/updates/v2/perspectivemeetings.json",
    "pinned_keys": ("qg3CgfxIDONxMjjPz4d/kZK44zFBf2t/BoyzYv2ywLY=",),
    "key_id": "quill-feed-2026",
    "current_version": "2.1.0",
}
