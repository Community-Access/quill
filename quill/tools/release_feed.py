"""Publishing and promoting QuillVille builds through the signed v2 feed.

The engine behind ``scripts/publish_release.py``, ``scripts/promote_release.py``,
``scripts/feed_tool.py`` and ``scripts/dev_build_plan.py`` (release-channels
plan 4). The rules themselves live in :mod:`quill.core.updater.feed_publish`;
this module adds the outside world -- ``gh``, the files on disk, the feed folder
in the site, and the owner's signing key -- each behind something a test can
replace.

**The signing key never leaves the owner's computer.** It is read from
``QUILL_FEED_KEY_FILE`` or ``~/.config/quill/quill-feed-priv.key`` only at the
moment a feed is signed, and only by :func:`read_seed`. In CI (the promote
workflow) the scripts run with ``--no-sign``: the feed change is written
without a signature, the ``.sig`` is removed so GATE-FEED fails, and the owner
signs it locally with ``python scripts/feed_tool.py sign --app <app>`` before
the change can merge.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from quill.core.release_catalog import EXTERNAL_PRODUCTS, PRODUCTS
from quill.core.updater.feed import (
    FeedAsset,
    FeedRelease,
    ReleaseFeed,
    parse_feed,
    verify_feed_bytes,
)
from quill.core.updater.feed_publish import (
    ListedRelease,
    expiry_warnings,
    new_feed,
    sign_bytes,
)
from quill.core.updater.notes_rollup import Rollup
from quill.core.versioning import ReleaseVersion
from quill.tools.plain_notes_audit import require_plain_feed  # GATE-PLAINNOTES
from quill.tools.release_feed_external import (  # noqa: F401 - re-exported
    checksum_digests,
    external_asset_names,
    hosted_page_names_version,
)
from quill.tools.release_pages import (  # noqa: F401 - re-exported for the scripts
    MAX_LISTED_RELEASES,
    ReleaseListingTooLong,
    release_pages,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = "Community-Access/quill"
#: Dev builds are files in ONE rolling prerelease of the main repository, so
#: they take a single slot on the first page of releases that installed
#: Radio 3.0.x and Lite 1.0-1.1 read (``quill.tools.dev_release``).
DEV_TAG = "dev-builds"
KEY_FILE_ENV = "QUILL_FEED_KEY_FILE"
SIGNING_KEY_ENV = "QUILL_FEED_SIGNING_KEY"
DEFAULT_KEY_FILE = Path.home() / ".config" / "quill" / "quill-feed-priv.key"


@dataclass(frozen=True)
class AppRelease:
    key: str
    name: str
    tag_prefix: str
    asset_prefix: str
    changelog: str
    version_file: str
    version_constant: str
    #: The repository its releases are on.
    repo: str = MAIN_REPO
    #: An app whose code and releases live in a repository of its own
    #: (:class:`quill.core.release_catalog.ExternalProduct`): its tags carry no
    #: build, its files are its own repository's, and nothing here uploads to it.
    external: bool = False


APPS: dict[str, AppRelease] = {
    product.key: AppRelease(
        key=product.key,
        name=product.name,
        tag_prefix=product.tag_prefix,
        asset_prefix=product.asset_prefix,
        changelog=product.changelog,
        version_file=product.version_file,
        version_constant=product.version_constant,
    )
    for product in PRODUCTS
    if product.wave != "held"
}

#: Apps released from a repository of their own, listed in the same signed feed.
#: Not in :data:`APPS`: that is the family's own builds (Dev builds, batches,
#: licence files), which these never take part in.
EXTERNAL_APPS: dict[str, AppRelease] = {
    product.key: AppRelease(
        key=product.key,
        name=product.name,
        tag_prefix=product.tag_prefix,
        asset_prefix=product.asset_prefix,
        changelog=f"{product.docs_dir}/{product.changelog}",
        version_file="",
        version_constant="",
        repo=product.repo,
        external=True,
    )
    for product in EXTERNAL_PRODUCTS
    if product.channels_enabled
}

#: Every app the feed tools may list, promote, withdraw or sign.
FEED_APPS: dict[str, AppRelease] = {**APPS, **EXTERNAL_APPS}


def app(key: str) -> AppRelease:
    if key not in FEED_APPS:
        raise SystemExit(f"Unknown app {key!r}; choose one of {', '.join(FEED_APPS)}.")
    return FEED_APPS[key]


def tag_for(app_key: str, version: str) -> str:
    """The tag *version* is released under. A build is spelled the way installed
    copies can read it: ``3.2.0+2`` is tagged ``quill-radio-v3.2.0-build.2``
    (:meth:`ReleaseVersion.tag_version` says why). An external app's tag is its
    own repository's, the plain version (``v2.1.0``): it has no builds."""
    parsed = ReleaseVersion.try_parse(version)
    if app(app_key).external:
        if parsed is not None and parsed.build:
            raise SystemExit(
                f"{app(app_key).name} releases carry no build number; list {parsed.plain()}."
            )
        return app(app_key).tag_prefix + version
    spelled = parsed.tag_version() if parsed is not None and parsed.build else version
    return app(app_key).tag_prefix + spelled


def file_version_text(version: str) -> str:
    """The version as release file names spell it: no build (``3.2.0`` for
    ``3.2.0+2``). Every build of a version ships under the same file names, in
    its own release."""
    parsed = ReleaseVersion.try_parse(version)
    return parsed.plain() if parsed is not None and parsed.build else version


def app_for_tag(tag: str) -> tuple[str, str] | None:
    """``("radio", "3.3.0")`` for ``quill-radio-v3.3.0``; ``None`` for anything else."""
    for spec in sorted(APPS.values(), key=lambda a: -len(a.tag_prefix)):
        if tag.startswith(spec.tag_prefix):
            version = tag[len(spec.tag_prefix) :]
            if spec.key == "quill" and not re.match(r"\d", version):
                continue
            return spec.key, version
    return None


def source_version(app_key: str, root: Path = REPO_ROOT) -> str:
    spec = app(app_key)
    if spec.external:
        from quill.core.release_catalog import EXTERNAL_BY_KEY

        return EXTERNAL_BY_KEY[app_key].version
    text = (root / spec.version_file).read_text(encoding="utf-8")
    match = re.search(
        rf'^{re.escape(spec.version_constant)}\s*(?::\s*str\s*)?=\s*"([^"]+)"', text, re.M
    )
    return match.group(1) if match else ""


# -- gh ---------------------------------------------------------------------------


class Gh(Protocol):
    def __call__(self, args: Sequence[str]) -> str: ...


def gh_cli(args: Sequence[str]) -> str:
    """Run ``gh`` with an argument list (never a shell) and return its output."""
    result = subprocess.run(  # noqa: S603 - fixed executable, argument list
        ["gh", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    )
    return result.stdout


def release_listing(gh: Gh, repo: str = MAIN_REPO) -> list[ListedRelease]:
    """Every published release on *repo*'s listing, newest first (:func:`release_pages`).

    The whole list, not its first page: :func:`page_budget_problems` works out
    from it what installed copies can see, and a new build number is chosen
    past every tag on it.
    """
    listing = []
    for item in release_pages(gh, repo):
        tag = str(item.get("tag_name") or "")
        found = app_for_tag(tag)
        listing.append(
            ListedRelease(
                tag=tag,
                version=found[1] if found else "",
                app=found[0] if found else "",
                prerelease=bool(item.get("prerelease")),
                created_at=str(item.get("created_at") or ""),
            )
        )
    return listing


# -- files -----------------------------------------------------------------------


def asset_kind(name: str) -> str:
    lower = name.lower()
    if lower == "app-build.json" or lower.endswith("-build.json"):
        return "build-info"
    if ("-setup-" in lower or lower.endswith("-setup.exe")) and lower.endswith(".exe"):
        return "installer"
    if "portable" in lower and lower.endswith(".zip"):
        return "portable"
    return ""


def hash_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return path.stat().st_size, digest.hexdigest()


def assets_from_files(files: Sequence[Path], *, repo: str, tag: str) -> list[FeedAsset]:
    assets = []
    for path in sorted(files):
        kind = asset_kind(path.name)
        if not kind:
            continue
        size, sha = hash_file(path)
        url = f"https://github.com/{repo}/releases/download/{tag}/{path.name}"
        assets.append(FeedAsset(kind=kind, name=path.name, url=url, size=size, sha256=sha))
    return assets


def dist_files(folder: Path, app_key: str, version: str) -> list[Path]:
    """The release files a local build left in *folder* for this app and version."""
    prefix = app(app_key).asset_prefix.lower()
    # Some products share the start of their names. Reserve longer prefixes
    # even for products that build separately from the release feed.
    others = tuple(
        product.asset_prefix.lower() + "-"
        for product in PRODUCTS
        if len(product.asset_prefix) > len(prefix)
        and product.asset_prefix.lower().startswith(prefix)
    )
    # Build numbers stay in the tag. The complete channel spelling stays in
    # the filename, so a Stable selection cannot collect a Beta or Dev file.
    suffix = "-" + file_version_text(version).lower()
    # Scan names the machine after it (-x64os.exe): copies look for that (upgrade contract).
    stems = (suffix, *(f"{suffix}-{a}" for a in ("x64os", "amd64", "arm64")))
    endings = (*(s + e for s in stems for e in (".exe", ".zip")), suffix + "-build.json")
    return [
        p
        for p in sorted(folder.iterdir())
        if p.is_file()
        and (name := p.name.lower()).startswith(prefix + "-")
        and not name.startswith(others)
        and name.endswith(endings)
        and asset_kind(name)
    ]


# -- the feed folder --------------------------------------------------------------


def feed_dir(root: Path = REPO_ROOT) -> Path:
    return root / "docs" / "site" / "updates" / "v2"


def load_feed(app_key: str, root: Path = REPO_ROOT) -> ReleaseFeed:
    path = feed_dir(root) / f"{app_key}.json"
    if not path.exists():
        return new_feed(app_key, app(app_key).name)
    return parse_feed(path.read_bytes(), app_key=app_key)


def all_feeds(root: Path = REPO_ROOT) -> list[ReleaseFeed]:
    folder = feed_dir(root)
    if not folder.is_dir():
        return []
    return [
        parse_feed(p.read_bytes()) for p in sorted(folder.glob("*.json")) if p.name != "index.json"
    ]


def read_seed(path: Path | None = None) -> bytes:
    """The feed-signing seed, from a protected Actions secret or local file.

    Ordinary jobs never receive ``QUILL_FEED_SIGNING_KEY``. The only workflows
    that name it are release/signing workflows, which are restricted to this
    repository and run in an owner-approved GitHub Environment. The value is
    consumed in process memory and never printed or written to disk here.
    """
    from quill.core.updater.feed_publish import load_seed

    if path is not None:
        target = path
    else:
        protected_secret = os.environ.get(SIGNING_KEY_ENV, "").strip()
        if protected_secret:
            return load_seed(protected_secret)
        target = Path(os.environ.get(KEY_FILE_ENV, "") or DEFAULT_KEY_FILE)
    if not target.is_file():
        raise SystemExit(
            f"No feed signing key at {target}. Use a protected signing workflow, "
            f"or set {KEY_FILE_ENV} on the owner's computer."
        )
    return load_seed(target.read_text(encoding="utf-8"))


def write_feed(feed: ReleaseFeed, *, seed: bytes | None, root: Path = REPO_ROOT) -> Path:
    """Write ``<app>.json`` (LF bytes) and its ``.sig`` -- or remove a stale ``.sig``."""
    feed = require_plain_feed(feed)  # its notes as plain text, or nothing is written
    folder = feed_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{feed.app}.json"
    data = feed.to_bytes()
    path.write_bytes(data)
    sig = path.with_name(path.name + ".sig")
    if seed is None:
        sig.unlink(missing_ok=True)
    else:
        sig.write_bytes(sign_bytes(data, seed).encode("ascii"))
    write_index(root=root, seed=seed)
    return path


def write_index(*, root: Path = REPO_ROOT, seed: bytes | None) -> Path:
    folder = feed_dir(root)
    entries = [
        {"app": f.app, "app_name": f.app_name, "path": f"{f.app}.json", "sequence": f.sequence}
        for f in all_feeds(root)
    ]
    path = folder / "index.json"
    data = (
        json.dumps({"format": "quillville-release-index/1", "apps": entries}, indent=2) + "\n"
    ).encode()
    path.write_bytes(data)
    sig = path.with_name("index.json.sig")
    if seed is None:
        sig.unlink(missing_ok=True)
    else:
        sig.write_bytes(sign_bytes(data, seed).encode("ascii"))
    return path


def repo_of(feed: ReleaseFeed, version: str) -> str:
    """The repository a listed build's files live in (main, or the dev-builds one)."""
    release = feed.release(version)
    if release is not None:
        for asset in release.assets:
            parts = asset.url.split("/")
            if len(parts) > 4 and parts[2] == "github.com":
                return f"{parts[3]}/{parts[4]}"
    return MAIN_REPO


WITHDRAWN = " (withdrawn)"


def _newest_build_of(feed: ReleaseFeed, version: str) -> FeedRelease | None:
    """The newest listed build of *version* when it was given with no build.

    Beta and Stable list every release with its build (``3.4.0-beta.1+1``), and
    a person withdrawing it types the release number they know.
    """
    wanted = ReleaseVersion.try_parse(version)
    if wanted is None or wanted.build:
        return None
    builds = [
        release
        for release in feed.releases
        if (listed := ReleaseVersion.try_parse(release.version)) is not None
        and listed.same_number(wanted)
    ]
    return max(builds, key=lambda r: ReleaseVersion.parse(r.version).build, default=None)


def withdraw(
    app_key: str,
    version: str,
    *,
    reason: str,
    replacement: str = "",
    gh: Gh,
    root: Path = REPO_ROOT,
    now: datetime,
    seed: bytes | None,
    dry_run: bool = False,
    out: Callable[[str], None] = print,
) -> int:
    """Withdraw a listed build: the one implementation behind ``revoke_release.py``
    and ``feed_tool.py revoke`` (plan 4.2).

    Marks it revoked in the feed (each channel then falls back to its previous
    build, because :meth:`ReleaseFeed.current` never answers a withdrawn one),
    adds "(withdrawn)" to its GitHub release title, and deletes nothing: people
    who have the build can still move forward or back from it.
    """
    from quill.core.updater.feed_publish import revoke

    feed = load_feed(app_key, root)
    release = feed.release(version) or _newest_build_of(feed, version)
    if release is None:
        out(f"{version} is not in the {app_key} feed. Nothing to withdraw.")
        return 1
    # "3.4.0-beta.1" names the release; the feed lists its build ("+1"), and
    # every step below has to speak about the build that is actually listed.
    version = release.version
    if release.revoked:
        out(f"{version} is already withdrawn ({release.revoked_reason}). Nothing to do.")
        return 1
    if replacement:
        other = feed.release(replacement)
        if other is None or other.revoked:
            out(f"The replacement {replacement} is not a listed, current build. Not withdrawn.")
            return 1
    before = {c: feed.current(c) for c in ("stable", "beta", "dev")}
    updated = revoke(feed, version, reason=reason, replacement=replacement, now=now)
    for channel, was in before.items():
        if was is None or was.version != version:
            continue
        now_current = updated.current(channel)
        shown = now_current.version if now_current else "nothing"
        out(f"{channel.capitalize()} now offers {shown} instead of {version}.")
    tag = tag_for(app_key, version)
    repo = repo_of(feed, version)
    if dry_run:
        out(f"Dry run: {app_key} {version} would be withdrawn: {reason}")
        return 0
    try:
        info = json.loads(gh(["release", "view", tag, "--repo", repo, "--json", "name"]) or "{}")
        title = str(info.get("name") or "") if isinstance(info, dict) else ""
        if not title.endswith(WITHDRAWN):
            title = (title or f"{app(app_key).name} {version}") + WITHDRAWN
            gh(["release", "edit", tag, "--repo", repo, "--title", title])
    except (subprocess.CalledProcessError, OSError, ValueError) as error:
        out(
            f"Warning: the GitHub release title was not changed ({error}). Add (withdrawn) by hand."
        )
    write_feed(updated, seed=seed, root=root)
    out(f"Withdrew {app_key} {version} (feed sequence {updated.sequence}). Its files stay.")
    if seed is None:
        out(f"Unsigned: run python scripts/feed_tool.py sign --app {app_key}")
    return 0


def feed_signature_ok(path: Path, keys: Sequence[bytes] | None = None) -> bool:
    sig = path.with_name(path.name + ".sig")
    if not sig.is_file():
        return False
    return verify_feed_bytes(path.read_bytes(), sig.read_text(encoding="utf-8"), keys)


def index_signature_ok(path: Path, keys: Sequence[bytes] | None = None) -> bool:
    """Whether the release-index bytes and sidecar verify as one signed unit."""
    return path.is_file() and feed_signature_ok(path, keys)


def warnings_now(root: Path = REPO_ROOT, now: datetime | None = None) -> list[str]:
    return expiry_warnings(all_feeds(root), now=now or datetime.now(UTC))


# -- Dev builds -------------------------------------------------------------------


@dataclass(frozen=True)
class DevPlan:
    build: bool
    reason: str
    number: int = 1
    versions: dict[str, str] = field(default_factory=dict)


def dev_base(source: str, published: Sequence[str]) -> str:
    """The base a Dev build carries: the source version, or the next patch once
    that version has been published, so a Dev build always sorts above it."""
    parsed = ReleaseVersion.try_parse(source)
    if parsed is None:
        return source
    base = parsed.base_text
    for text in published:
        other = ReleaseVersion.try_parse(text)
        if other is not None and other.base == parsed.base and other.stage == "final":
            major, minor, patch = parsed.base
            return f"{major}.{minor}.{patch + 1}"
    return base


def dev_build_plan(
    *,
    head_sha: str,
    dev_releases: Sequence[dict[str, object]],
    today: str,
    sources: dict[str, str],
    published: dict[str, Sequence[str]],
    force: bool = False,
) -> DevPlan:
    """Whether today's Dev build should run, and the versions it would carry.

    At most once a day, and only when ``main`` changed since the last one.
    *dev_releases* is the dev-builds repository's release list; each body
    names the commit it was built from (``Built from Community-Access/quill@<sha>``).
    """
    bodies = [str(r.get("body") or "") for r in dev_releases]
    tags = [str(r.get("tag_name") or "") for r in dev_releases]
    todays = {t for t in tags if f"-dev.{today}." in t}
    if head_sha and any(head_sha in body for body in bodies) and not force:
        return DevPlan(False, f"main has not changed since the last Dev build ({head_sha[:7]})")
    numbers = [int(t.rsplit(".", 1)[-1]) for t in todays if t.rsplit(".", 1)[-1].isdigit()]
    if numbers and not force:
        return DevPlan(False, f"a Dev build was already made today ({today})")
    number = max(numbers, default=0) + 1
    versions = {
        key: f"{dev_base(sources[key], published.get(key, ()))}-dev.{today}.{number}"
        for key in sorted(sources)
    }
    return DevPlan(True, "main changed since the last Dev build", number, versions)


# -- reports ----------------------------------------------------------------------


def changelog_has(app_key: str, version: str, root: Path = REPO_ROOT) -> bool:
    from quill.core.release_notes import extract_version_section

    path = root / app(app_key).changelog
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return False
    if app(app_key).external:
        # The copy QUILL hosts is rendered HTML: a heading that names the version.
        return hosted_page_names_version(text, version)
    return bool(extract_version_section(text, version).strip())


def rolled_up_notes(
    app_key: str,
    to_version: str,
    *,
    from_version: str = "",
    feed: ReleaseFeed | None = None,
    root: Path = REPO_ROOT,
) -> tuple[Rollup, list[str]]:
    """The Stable notes for *to_version* (plan 4.5), and any notes for the owner.

    *from_version* defaults to the feed's current Stable build. The formats
    come from the feed: the older build's ``reads_formats`` against the newer
    one's ``data_formats`` (or, before it is listed, what this source tree
    writes).
    """
    from quill.core.updater.feed_publish import formats_for_build
    from quill.core.updater.notes_rollup import rollup

    notes: list[str] = []
    listed = feed if feed is not None else load_feed(app_key, root)
    if not from_version:
        stable = listed.current("stable")
        from_version = stable.version if stable is not None and stable.version != to_version else ""
    older = listed.release(from_version) if from_version else None
    newer = listed.release(to_version)
    after = dict(newer.data_formats) if newer is not None else formats_for_build(app_key)[0]
    before: dict[str, int] | None = None
    if older is not None and (older.reads_formats or older.data_formats):
        before = dict(older.reads_formats or older.data_formats)
    elif from_version:
        notes.append(
            f"{from_version} is not in the {app_key} feed with its data formats, so whether "
            "a data format moved "
            "could not be checked. Look at quill/core/data_formats.py yourself."
        )
    if app(app_key).external:
        text = ""
        notes.append(
            f"{app(app_key).name}'s changelog is in its own repository; its Stable notes are "
            "its GitHub release's own."
        )
    else:
        try:
            text = (root / app(app_key).changelog).read_text(encoding="utf-8")
        except OSError:
            text = ""
            notes.append(f"No changelog at {app(app_key).changelog}.")
    result = rollup(
        text,
        app_name=app(app_key).name,
        from_version=from_version,
        to_version=to_version,
        formats_before=before,
        formats_after=after,
    )
    if not result.merged:
        notes.append(
            f"The changelog has no section after {from_version or 'the start'} up to {to_version}."
        )
    return result, notes


def signoff_problems(app_key: str, version: str, root: Path = REPO_ROOT) -> list[str]:
    """What a Stable promotion's screen-reader sign-off sheet is missing (P9).

    The same reading QuillVille's guest-book sign uses
    (:func:`quill.core.quillville.signs.signoff_problems`), so the two never differ.
    """
    from quill.core.quillville.signs import signoff_problems as read_sheet

    return read_sheet(app_key, version, root)


def append_promotion_log(
    line: str, *, root: Path = REPO_ROOT, now: Callable[[], datetime] | None = None
) -> Path:
    path = root / "docs" / "release" / "promotions.log"
    stamp = (now or (lambda: datetime.now(UTC)))().strftime("%Y-%m-%d %H:%M UTC")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(
            b"Promotions log: every listing change made by scripts/promote_release.py, "
            b"newest last.\n\n"
        )
    with path.open("ab") as handle:
        handle.write(f"{stamp}  {line}\n".encode())
    return path
