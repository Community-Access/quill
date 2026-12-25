"""List a new build on Beta or Dev, in the signed v2 release feed (plan 4.2).

Two ways in:

* **A local build** (Quill Radio, QUILL Lite, QUILL Cast are built on the
  owner's computer): ``--dist <folder>`` hashes the files the build left there,
  creates the GitHub release (always a prerelease, never "Latest"), uploads
  them, and lists the build::

      python scripts/publish_release.py --app radio --version 3.3.0-beta.1 \\
          --channel beta --dist standalone/radio/dist --notes-file notes.md

* **A release that already exists on GitHub** -- QUILL's own, made by
  ``windows-release.yml``, or a Dev build made by ``dev-builds.yml``, which
  is a few files in the one rolling ``dev-builds`` release of this repository
  (``quill/tools/dev_release.py``) -- with ``--existing``: the files are
  downloaded and hashed here, never taken from GitHub's word::

      python scripts/publish_release.py --app quill --version 1.0.0-rc.1 \\
          --channel beta --existing
      python scripts/publish_release.py --app radio --version 3.3.0-dev.20261003.1 \\
          --channel dev --existing

**Build numbers.** A Beta or Stable-candidate build carries one: the same
version can ship more than once, and a rebuild must be offered to everyone on
the earlier build (docs/release/RELEASE.md, "Build numbers"). ``--build N``
names it; left out, it is the next build after the newest tag published for
this version, so ``--version 3.2.0`` lists ``3.2.0+2`` under the tag
``quill-radio-v3.2.0-build.2`` when build 1 is out. ``--version 3.2.0+2`` says
the same thing. A Dev build has no build number (its version is unique).

**Code signing (owner decision, 2026-10-04).** Beta and Dev builds are never
Authenticode-signed, and Stable always is. A build's number decides which it
is: a final-numbered build (``3.2.0``) is a Stable candidate, built with
``-Sign``, and every installer and every program in its portable zip must be
signed; a ``-dev``, ``-alpha``, ``-beta`` or ``-rc`` build's installer must not
be. Either mismatch is refused here, before anything is created, so a
candidate that could never reach Stable does not spend a week on Beta first.

Before anything is created it reads every page of the release listing and
checks the **page budget**: installed Quill Radio 3.0.x and QUILL Lite 1.0-1.1
read only the first 30 releases, so the main repository may not hold more than
20 newer than *those apps'* newest Stable one; every other app's copies read
pages of 100, and their newest Stable may sit as deep as 290
(``quill.core.updater.feed_publish.page_budget_problems``).
When a newer Beta supersedes older ones, their GitHub release objects are
deleted (the tags stay) and they leave the feed; ``--keep-superseded`` keeps
them.

**Licence files (licensing review, 2026-11-01).** Every release carries,
beside its binaries, the app's ``LICENSE.txt``, its ``THIRD-PARTY-NOTICES.txt``
and the copyleft source manifest (``copyleft-sources.json`` and ``.txt``, from
``scripts/collect_copyleft_sources.py``). With ``--dist`` they are staged into
that folder and uploaded with the release; a manifest ``build-quill-apps.ps1``
already wrote there (with versions read from the build) is kept, and otherwise
one is made from the notice catalogue, offline. With ``--existing`` any of them
the release lacks is uploaded to it. Nothing is downloaded either way.

The feed is signed here with the existing protected Actions secret
(``QUILL_FEED_SIGNING_KEY``) or the owner's local key (``QUILL_FEED_KEY_FILE``
or ``~/.config/quill/quill-feed-priv.key``); ``--no-sign`` writes it unsigned
only for explicit diagnostics. Every run ends with a warning for any app's
feed that expires within 14 days. Nothing is committed: review
``docs/site/updates/v2`` and land it through a pull request.

**An app released from its own repository** (``EXTERNAL_PRODUCTS`` in
``quill/core/release_catalog.py``: Perspective Meetings) is listed only with
``--existing``, from the release its own repository already published::

    python scripts/publish_release.py --app perspectivemeetings --version 2.1.0 \\
        --channel beta --existing

Its files are named by its ``asset_pattern`` (``Perspective-Meetings-2.1.0-setup.exe``
and ``-portable.zip``), downloaded and hashed here, and each must match the
release's own checksum file (``SHA256SUMS.txt``) and the digest GitHub
publishes. The signing rule is the family's. Its tag is its own (``v2.1.0``,
no build number), and nothing is uploaded to, edited on or deleted from its
repository: QUILL only lists what that repository released.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from quill.core.release_tags import next_build  # noqa: E402
from quill.core.updater.feed import FeedAsset, ReleaseFeed  # noqa: E402
from quill.core.updater.feed_publish import (  # noqa: E402
    formats_for_build,
    list_release,
    page_budget_problems,
    refresh,
    superseded_prereleases,
)
from quill.core.versioning import ReleaseVersion  # noqa: E402
from quill.tools import dev_release  # noqa: E402
from quill.tools import release_feed as rf  # noqa: E402

#: Is this release file Authenticode-signed throughout? (code_signing.asset_is_signed)
Authenticode = Callable[[Path], bool]
FeedPreview = Callable[[ReleaseFeed], None]


def _asset_is_signed(path: Path, app_key: str = "") -> bool:
    from scripts.code_signing import asset_is_signed

    return asset_is_signed(path, app_key)


def _check_for(app_key: str, authenticode: Authenticode | None) -> Authenticode:
    """The check a caller passed, else the shared rule told whose files these are."""
    if authenticode is not None:
        return authenticode
    return lambda path: _asset_is_signed(path, app_key)


def signing_problems(files: list[Path], version: ReleaseVersion, signed: Authenticode) -> list[str]:
    """Why these files may not be listed as *version*, by the signing rule; [] when fine.

    A final-numbered build is a Stable candidate: its installer and portable
    files must all be signed. Any other build is Beta or Dev: its installer
    must not be. (A portable zip of a Beta build is not checked: it carries
    Python's own signed python.exe whoever built it.)
    """
    shown = version.semver()
    if not version.is_prerelease:
        unsigned = [p.name for p in _kinds(files) if not signed(p)]
        if unsigned:
            return [
                f"{shown} is a Stable candidate, so it must be code-signed when it is built, "
                f"and these are not: {', '.join(unsigned)}. Rebuild it with -Sign and list "
                "that build instead."
            ]
        return []
    stray = [p.name for p in files if rf.asset_kind(p.name) == "installer" and signed(p)]
    if stray:
        return [
            f"{shown} is a Beta or Dev build, and Beta and Dev builds are never code-signed, "
            f"but these are: {', '.join(stray)}. Rebuild it without -Sign."
        ]
    return []


def _kinds(files: list[Path]) -> list[Path]:
    return [p for p in files if rf.asset_kind(p.name) in ("installer", "portable")]


#: The licence and source-offer files every release carries beside its binaries.
COMPLIANCE_NAMES = (
    "LICENSE.txt",
    "THIRD-PARTY-NOTICES.txt",
    "copyleft-sources.json",
    "copyleft-sources.txt",
)


def licence_sources(app_key: str) -> dict[str, Path]:
    """The release name of each licence file, and the committed file it comes from."""
    if app_key == "quill":
        return {
            "LICENSE.txt": REPO_ROOT / "LICENSE",
            "THIRD-PARTY-NOTICES.txt": REPO_ROOT
            / "docs"
            / "legal"
            / "THIRD-PARTY-NOTICES-QUILL.txt",
        }
    folder = REPO_ROOT / "standalone" / app_key
    return {
        "LICENSE.txt": folder / "LICENSE.txt",
        "THIRD-PARTY-NOTICES.txt": folder / "THIRD-PARTY-NOTICES.txt",
    }


def stage_compliance_files(app_key: str, folder: Path) -> list[Path]:
    """Put the licence, notices and copyleft manifest in *folder*; return their paths.

    A manifest already in *folder* is kept: ``build-quill-apps.ps1`` writes it
    from the build folder, with exact versions. Otherwise one is made from the
    notice catalogue. Offline either way.
    """
    folder.mkdir(parents=True, exist_ok=True)
    for name, source in licence_sources(app_key).items():
        shutil.copyfile(source, folder / name)
    if not (folder / "copyleft-sources.json").is_file():
        from scripts import collect_copyleft_sources as collector

        entries = collector.collect(collector.load_catalogue(), app_key)
        data = collector.manifest(
            entries, product=app_key, commit=collector.release_commit(), build_dir=None
        )
        collector.write(data, folder)
    return [folder / name for name in COMPLIANCE_NAMES]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app", required=True, choices=sorted(rf.FEED_APPS))
    parser.add_argument("--version", required=True)
    parser.add_argument(
        "--build",
        type=int,
        default=0,
        help="the build number (default: the next after the newest published tag)",
    )
    parser.add_argument("--channel", required=True, choices=("beta", "dev"))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dist", type=Path, help="folder holding this build's files")
    source.add_argument("--existing", action="store_true", help="the release is on GitHub")
    parser.add_argument("--repo", default="", help="override the repository")
    parser.add_argument("--notes-file", type=Path)
    parser.add_argument("--keep-superseded", action="store_true")
    parser.add_argument("--no-sign", action="store_true")
    parser.add_argument("--key-file", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    return parser


def run(
    argv: list[str] | None = None,
    *,
    gh: rf.Gh = rf.gh_cli,
    root: Path = rf.REPO_ROOT,
    now: datetime | None = None,
    seed_reader: Callable[[Path | None], bytes] = rf.read_seed,
    out: Callable[[str], None] = print,
    authenticode: Authenticode | None = None,
    feed_preview: FeedPreview | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    signed = _check_for(args.app, authenticode)
    moment = now or datetime.now(UTC)
    parsed = ReleaseVersion.try_parse(args.version)
    if parsed is None:
        out(f"{args.version!r} is not a version.")
        return 2
    if rf.app(args.app).external:
        return _list_external(
            args,
            parsed,
            gh=gh,
            root=root,
            now=moment,
            seed_reader=seed_reader,
            out=out,
            authenticode=signed,
            feed_preview=feed_preview,
        )
    repo = args.repo or rf.MAIN_REPO
    # A Dev build (3.3.0-dev.20261003.1) is a few files in the one rolling
    # release. The Dev *channel* also lists ordinary numbered candidates, which
    # are releases of their own like any other.
    rolling = dev_release.DEV_VERSION_RE.fullmatch(args.version) is not None
    if rolling and not args.existing:
        out(
            "Dev builds are made by dev-builds.yml and kept in the one rolling "
            f"{dev_release.DEV_TAG} release. List one with --existing; a release of its own "
            "would take a place on the page of releases that installed copies read."
        )
        return 2
    if args.build and parsed.build and args.build != parsed.build:
        out(f"{args.version} is build {parsed.build}, not build {args.build}.")
        return 2
    version = args.version
    feed = rf.load_feed(args.app, root)
    wants_build = parsed.stage != "dev" and args.channel != "dev"
    listing = (
        rf.release_listing(gh, repo)
        if repo == rf.MAIN_REPO or (wants_build and not (parsed.build or args.build))
        else []
    )
    # Where the files are: the build's own release, or the rolling Dev one.
    source_tag = dev_release.DEV_TAG if rolling else None
    if wants_build:
        build = parsed.build or args.build
        if not build:
            # Every tag on GitHub (every page) and the builds already in the
            # feed, so a build whose release object was deleted still counts.
            known = [listed.tag for listed in listing]
            known += [rf.tag_for(args.app, r.version) for r in feed.releases]
            build = next_build(known, args.app, parsed.plain())
            if args.existing:  # the release is already made: list the newest build of it
                build -= 1
        version = parsed.with_build(build).semver()
    tag = rf.tag_for(args.app, version)
    source_tag = source_tag or tag
    if feed.release(version) is not None:
        out(f"{version} is already in the {args.app} feed. Nothing to do.")
        return 1

    if repo == rf.MAIN_REPO:
        problems = page_budget_problems(listing, adding=0 if args.existing else 1)
        if problems:
            for line in problems:
                out(f"Refused: {line}")
            return 1

    on_release: set[str] = set()
    with tempfile.TemporaryDirectory() as scratch:
        if args.existing:
            names: list[str] = []
            if rolling:
                names = dev_release.asset_names(
                    dev_release.get_release(gh, repo), args.app, version
                )
                if not names:
                    out(f"No Dev build {version} of {args.app} is in the {source_tag} release.")
                    return 1
            gh(dev_release.download_command(source_tag, repo, scratch, names))
            on_release = {p.name for p in Path(scratch).iterdir()}
            files = [p for p in Path(scratch).iterdir() if rf.asset_kind(p.name)]
        else:
            files = rf.dist_files(args.dist, args.app, version)
        assets = rf.assets_from_files(files, repo=repo, tag=source_tag)
        refused = signing_problems(list(files), ReleaseVersion.parse(version), signed)
    if refused:
        for line in refused:
            out(f"Refused: {line}")
        return 1
    if not any(a.kind in ("installer", "portable") for a in assets):
        out(f"No installer or portable file for {args.app} {version} was found.")
        return 1
    for asset in assets:
        out(f"{asset.kind:10} {asset.name}  {asset.size} bytes  sha256 {asset.sha256}")

    # The signing key is read BEFORE any irreversible GitHub change: a missing key
    # used to abort after the release was created (so a retry failed on the tag)
    # and after superseded Betas were deleted (#2323).
    seed = None if (args.no_sign or args.dry_run) else seed_reader(args.key_file)

    if args.existing:
        # In the rolling release every build's licence files carry its tag, so
        # they cannot collide with another build's.
        def named(name: str) -> str:
            return f"{tag}.{name}" if rolling else name

        missing = [name for name in COMPLIANCE_NAMES if named(name) not in on_release]
        if not missing:
            out("Licence files: already on the release.")
        elif args.dry_run:
            out(f"Licence files: would add {', '.join(missing)}.")
        else:
            with tempfile.TemporaryDirectory() as staging:
                staged = stage_compliance_files(args.app, Path(staging))
                upload = []
                for path in staged:
                    if path.name in missing:
                        target = path.with_name(named(path.name))
                        if target != path:
                            path.replace(target)
                        upload.append(str(target))
                gh(["release", "upload", source_tag, "--repo", repo, *upload])
            out(f"Licence files: added {', '.join(missing)}.")
    elif args.dry_run:
        out(f"Licence files: would add {', '.join(COMPLIANCE_NAMES)}.")
    else:
        compliance = stage_compliance_files(args.app, args.dist)
        out(f"Licence files: {', '.join(p.name for p in compliance)}.")
        title = f"{rf.app(args.app).name} {ReleaseVersion.parse(version).display()}"
        command = ["release", "create", tag, "--repo", repo, "--title", title]
        command += ["--prerelease", "--latest=false"]
        command += ["--notes-file", str(args.notes_file)] if args.notes_file else ["--notes", ""]
        command += [str(p) for p in rf.dist_files(args.dist, args.app, version)]
        command += [str(p) for p in compliance]
        gh(command)

    writes, reads, lossy = formats_for_build(args.app)
    notes = args.notes_file.read_text(encoding="utf-8") if args.notes_file else ""
    feed = list_release(
        feed,
        version=version,
        tag=tag,
        channel=args.channel,
        assets=assets,
        now=moment,
        notes_url=f"https://github.com/{repo}/releases/tag/{source_tag}",
        notes_summary=notes,
        data_formats=writes,
        reads_formats=reads,
        lossy_formats=lossy,
    )
    superseded_now: list = []
    if not args.keep_superseded and args.channel == "beta":
        old = [
            r
            for r in superseded_prereleases(feed, "beta")
            # A build in the rolling Dev release has no release object of its own.
            if any(f"/{rf.MAIN_REPO}/" in a.url for a in r.assets)
            and not any(f"/download/{dev_release.DEV_TAG}/" in a.url for a in r.assets)
        ]
        superseded_now = old
        for release in old:
            out(f"Superseded: {release.version} (its release object goes; the tag stays)")
        if old:
            keep = tuple(r for r in feed.releases if r not in old)
            feed = refresh(replace(feed, releases=keep), moment)

    if args.dry_run:
        if feed_preview is not None:
            feed_preview(feed)
        out(f"Dry run: {args.app} {version} would be listed on {args.channel}.")
        return 0
    path = rf.write_feed(feed, seed=seed, root=root)
    # Superseded Betas are deleted only now that the new feed is written, never
    # before: the live feed still lists them until its PR merges, and deleting
    # first made their download URLs 404 for the whole review window (#2323).
    for release in superseded_now:
        gh(["release", "delete", release.tag, "--repo", rf.MAIN_REPO, "--yes"])
    out(f"Listed {args.app} {version} on {args.channel}: {path} (sequence {feed.sequence})")
    if seed is None:
        out("Unsigned: run python scripts/feed_tool.py sign --app " + args.app)
    for warning in rf.warnings_now(root, moment):
        out(f"Warning: {warning}")
    return 0


def _release_view(gh: rf.Gh, tag: str, repo: str) -> dict[str, object]:
    import json

    raw = gh(["release", "view", tag, "--repo", repo, "--json", "isDraft,body,assets"])
    data = json.loads(raw or "{}")
    return data if isinstance(data, dict) else {}


def _published_digests(view: dict[str, object]) -> dict[str, str]:
    """``{name: sha256}`` GitHub publishes for the release's files, where it does."""
    found: dict[str, str] = {}
    assets = view.get("assets")
    for asset in assets if isinstance(assets, list) else ():
        if not isinstance(asset, dict):
            continue
        digest = str(asset.get("digest") or "").strip().lower()
        if digest.startswith("sha256:"):
            found[str(asset.get("name") or "")] = digest.split(":", 1)[1]
    return found


def _list_external(
    args: argparse.Namespace,
    parsed: ReleaseVersion,
    *,
    gh: rf.Gh,
    root: Path,
    now: datetime,
    seed_reader: Callable[[Path | None], bytes],
    out: Callable[[str], None],
    authenticode: Authenticode,
    feed_preview: FeedPreview | None,
) -> int:
    """List a release an external app's own repository published (see the docstring)."""
    spec = rf.app(args.app)
    if not args.existing:
        out(
            f"{spec.name} is released from {spec.repo}. List a release it already published "
            "with --existing; QUILL never creates one there."
        )
        return 2
    if args.build or parsed.build:
        out(f"{spec.name} releases carry no build number; list {parsed.plain()}.")
        return 2
    if args.repo and args.repo != spec.repo:
        out(f"{spec.name} is released from {spec.repo}, not {args.repo}.")
        return 2
    if args.channel == "dev":
        out(f"{spec.name} has no Dev builds; list a release on Beta.")
        return 2
    version = args.version
    feed = rf.load_feed(args.app, root)
    if feed.release(version) is not None:
        out(f"{version} is already in the {args.app} feed. Nothing to do.")
        return 1
    tag = rf.tag_for(args.app, version)
    view = _release_view(gh, tag, spec.repo)
    if view.get("isDraft") is not False:
        out(f"{tag} is not a published release on {spec.repo}.")
        return 1
    from quill.core.release_catalog import EXTERNAL_BY_KEY

    checksums = EXTERNAL_BY_KEY[args.app].checksums
    wanted = rf.external_asset_names(args.app, version)
    listed = {
        str(asset.get("name") or "")
        for asset in view.get("assets") or []  # type: ignore[attr-defined]
        if isinstance(asset, dict)
    }
    present = {kind: name for kind, name in wanted.items() if name in listed}
    if not present:
        out(f"{tag} on {spec.repo} has neither {' nor '.join(wanted.values())}.")
        return 1
    if checksums not in listed:
        out(f"{tag} on {spec.repo} carries no {checksums}, so its files cannot be checked.")
        return 1
    published = _published_digests(view)
    assets = []
    refused: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        command = ["release", "download", tag, "--repo", spec.repo, "--dir", scratch]
        for name in (*present.values(), checksums):
            command += ["--pattern", name]
        gh(command)
        sums_path = Path(scratch) / checksums
        sums = rf.checksum_digests(sums_path.read_text(encoding="utf-8", errors="replace"))
        files = []
        for kind, name in present.items():
            path = Path(scratch) / name
            if not path.is_file():
                refused.append(f"{name} did not download")
                continue
            size, sha = rf.hash_file(path)
            if sums.get(name) != sha:
                refused.append(f"{name} does not match {checksums}")
            if name in published and published[name] != sha:
                refused.append(f"{name} does not match the digest GitHub publishes")
            url = f"https://github.com/{spec.repo}/releases/download/{tag}/{name}"
            assets.append(FeedAsset(kind=kind, name=name, url=url, size=size, sha256=sha))
            files.append(path)
        refused += signing_problems(files, parsed, authenticode)
    if refused:
        for line in refused:
            out(f"Refused: {line}")
        return 1
    for asset in assets:
        out(f"{asset.kind:10} {asset.name}  {asset.size} bytes  sha256 {asset.sha256}")
    seed = None if (args.no_sign or args.dry_run) else seed_reader(args.key_file)
    if args.notes_file:
        notes = args.notes_file.read_text(encoding="utf-8")
    else:
        notes = str(view.get("body") or "")
    feed = list_release(
        feed,
        version=version,
        tag=tag,
        channel=args.channel,
        assets=assets,
        now=now,
        notes_url=f"https://github.com/{spec.repo}/releases/tag/{tag}",
        notes_summary=notes,
    )
    if args.dry_run:
        if feed_preview is not None:
            feed_preview(feed)
        out(f"Dry run: {args.app} {version} would be listed on {args.channel}.")
        return 0
    path = rf.write_feed(feed, seed=seed, root=root)
    out(f"Listed {args.app} {version} on {args.channel}: {path} (sequence {feed.sequence})")
    if seed is None:
        out("Unsigned: run python scripts/feed_tool.py sign --app " + args.app)
    for warning in rf.warnings_now(root, now):
        out(f"Warning: {warning}")
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
