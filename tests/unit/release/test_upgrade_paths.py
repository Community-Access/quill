"""GATE-UPGRADE: every shipped build can still reach the newest release.

``fixtures/shipped_update_readers.json`` lists every build we have published,
the update reader it runs and what that reader needs. ``frozen_readers/`` holds
those readers as they shipped, copied from their tags. Installed copies cannot
be changed, so neither may the copies: when one of these tests fails, today's
publisher (or a name, a key, a version format) has drifted away from something
an installed build depends on, and that is what has to change.

For each shipped reader the tests build the release **today's** tools would
publish next -- the tag from ``release_tags.release_tag``, the file names from
the app's own installer script and build script, the feed from
``feed_publish.list_release``/``promote`` -- and ask the frozen reader whether
it accepts it and ranks it above everything that build can report being.

The contract these tests hold is ``docs/release/upgrade-path-contract.md``. A
new release appends its version to its row in the table; a release whose
reader changed adds a row (and, if the reader is new, a frozen copy).
"""

from __future__ import annotations

import base64
import importlib
import json
import re
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from quill.core.release_catalog import PRODUCTS, version_parts
from quill.core.release_catalog_external import EXTERNAL_BY_KEY, EXTERNAL_PRODUCTS
from quill.core.release_tags import parse_release_tag, release_tag
from quill.core.updater import feed as live_feed
from quill.core.updater import feed_fetch, feed_publish
from quill.core.updater.feed import FeedAsset
from quill.core.versioning import ReleaseVersion
from quill.tools import release_feed as rf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TABLE = json.loads((HERE / "fixtures" / "shipped_update_readers.json").read_text(encoding="utf-8"))
READERS: dict[str, dict[str, Any]] = TABLE["readers"]
BUILDS: list[dict[str, Any]] = TABLE["builds"]
MAIN = "Community-Access/quill"
NOW = datetime(2026, 12, 23, 12, 0, tzinfo=UTC)


def _frozen(name: str) -> ModuleType:
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    return importlib.import_module(f"frozen_readers.{name}")


def _rows(*readers: str) -> list[dict[str, Any]]:
    return [b for b in BUILDS if not readers or b["reader"] in readers]


def _ids(row: dict[str, Any]) -> str:
    return f"{row['app']}-{row['versions'][0]}..{row['versions'][-1]}"


def _external(row: dict[str, Any]) -> bool:
    """A row for an app released from a repository of its own (Perspective
    Meetings): its code, installer and tags are there, not in this tree, and
    QUILL's part is listing that repository's releases in the signed feed."""
    return bool(row.get("repo"))


# -- what today's tools would publish next ---------------------------------------


@dataclass(frozen=True)
class NextRelease:
    app: str
    version: str  # canonical, with the build: 4.0.0+1
    tag: str
    installer: str
    portable: str | None
    repo: str = MAIN

    def asset_url(self, name: str) -> str:
        return f"https://github.com/{self.repo}/releases/download/{self.tag}/{name}"


def _installer_template(row: dict[str, Any]) -> str:
    """The installer name today's build makes, as a ``{version}`` template.

    An external app's installer script is in its own repository, so the name
    is the one today's publisher lists it under: ``publish_release.py
    --existing`` lists only files named by the catalogue's ``asset_pattern``."""
    if _external(row):
        return rf.external_asset_names(row["app"], "{version}")["installer"]
    source = ROOT / row["installer"]["source"]
    text = source.read_text(encoding="utf-8", errors="replace")
    if source.suffix == ".iss":
        match = re.search(r"^OutputBaseFilename=(\S+)\s*$", text, re.M)
        assert match, f"{source} has no OutputBaseFilename"
        name = match.group(1)
        name = name.replace("{#AppVersion}", "{version}").replace("{#ScanVersion}", "{version}")
        return name.replace("{#TargetArch}", "x64os") + ".exe"
    # QUILL's own installer is named in build_windows_distribution.py.
    match = re.search(r'f"OutputBaseFilename=(Quill-for-All-Setup)-\{version\}"', text)
    assert match, f"{source} no longer names Quill-for-All-Setup"
    return match.group(1) + "-{version}.exe"


def _portable_template(row: dict[str, Any]) -> str | None:
    if not row.get("portable"):
        return None
    if _external(row):
        return rf.external_asset_names(row["app"], "{version}")["portable"]
    source = ROOT / row["portable"]["source"]
    text = source.read_text(encoding="utf-8", errors="replace")
    match = re.search(r'dist\\([A-Za-z-]+-Portable-\$version(?:-\$arch)?\.zip)"', text)
    assert match, f"{source} no longer names its portable zip"
    return match.group(1).replace("$version", "{version}").replace("$arch", "amd64")


def _next_number(row: dict[str, Any]) -> tuple[str, int]:
    """The release number the app's source would publish next, and its build.

    When the source has not moved past what this row shipped (as QUILL Lite's
    source said 1.1.2 while it was held), the next release is at least the next patch: a
    *rebuild* of a shipped number is never offered to copies already on that
    number by the first-page readers, which the contract allows only because
    the next release reaches them (``test_a_rebuild_reaches_copies_on_older_numbers``).
    """
    if _external(row):
        # The version the family is preparing to offer; such an app has no builds.
        number, source_build = EXTERNAL_BY_KEY[row["app"]].version, 0
    else:
        number, source_build = version_parts(row["app"])
    newest = ReleaseVersion.parse(row["versions"][-1])
    source = ReleaseVersion.parse(number)
    if source.without_build().key() <= newest.without_build().key():
        major, minor, patch = newest.base
        return f"{major}.{minor}.{patch + 1}", 1
    return number, max(source_build, 1)


def _next_release(row: dict[str, Any], *, build: int | None = None) -> NextRelease:
    number, source_build = _next_number(row)
    if _external(row):
        # Its own repository's tag (``v2.1.1``), plain: it has no build numbers.
        plain = ReleaseVersion.parse(number).plain()
        names = rf.external_asset_names(row["app"], plain)
        return NextRelease(
            app=row["app"],
            version=plain,
            tag=rf.tag_for(row["app"], plain),
            installer=names["installer"],
            portable=names["portable"],
            repo=EXTERNAL_BY_KEY[row["app"]].repo,
        )
    version = f"{number}+{build if build is not None else source_build}"
    plain = rf.file_version_text(version)
    portable = _portable_template(row)
    return NextRelease(
        app=row["app"],
        version=version,
        tag=release_tag(row["app"], version),
        installer=_installer_template(row).format(version=plain),
        portable=portable.format(version=plain) if portable else None,
    )


def _github_release(
    nxt: NextRelease, *, prerelease: bool = False, created: str = "2026-12-23"
) -> dict[str, Any]:
    names = [nxt.installer] + ([nxt.portable] if nxt.portable else [])
    names += ["LICENSE.txt", "THIRD-PARTY-NOTICES.txt", "copyleft-sources.json"]
    return {
        "tag_name": nxt.tag,
        "name": nxt.tag,
        "draft": False,
        "prerelease": prerelease,
        "created_at": created,
        "published_at": created,
        "body": "",
        "assets": [
            {
                "name": name,
                "browser_download_url": nxt.asset_url(name),
                "digest": "sha256:" + "a" * 64,
            }
            for name in names
        ],
    }


def _other_app_releases(app: str, count: int) -> list[dict[str, Any]]:
    """Newer releases of other apps, as GitHub would list them ahead of ours."""
    others = [p for p in PRODUCTS if p.key != app and p.key != "quill" and p.buildable]
    rows = []
    for index in range(count):
        product = others[index % len(others)]
        tag = release_tag(product.key, f"9.{index}.0+1")
        name = f"{product.asset_prefix}-Setup-Shared-9.{index}.0.exe"
        rows.append({
            "tag_name": tag,
            "name": tag,
            "draft": False,
            "prerelease": False,
            "assets": [
                {
                    "name": name,
                    "browser_download_url": f"https://github.com/{MAIN}/releases/download/{tag}/{name}",
                }
            ],
        })
    return rows


def _dev_builds_release(row: dict[str, Any]) -> dict[str, Any]:
    """The rolling Dev release, which carries every app's files under a dev number."""
    prefix = row["asset_prefix"] or "Quill"
    names = [f"{prefix}-Setup-Shared-99.0.0-dev.20261223.1.exe"]
    return {
        "tag_name": "dev-builds",
        "name": "Dev builds",
        "draft": False,
        "prerelease": True,
        "assets": [
            {
                "name": n,
                "browser_download_url": f"https://github.com/{MAIN}/releases/download/dev-builds/{n}",
            }
            for n in names
        ],
    }


def _listing(row: dict[str, Any], nxt: NextRelease, *, ahead: int) -> list[dict[str, Any]]:
    """GitHub's listing, newest created first: *ahead* other releases, the Dev
    release, then ours, then the build this copy runs (older)."""
    shipped = {
        "tag_name": release_tag(row["app"], row["versions"][-1])
        if row["app"] != "quill"
        else f"v{row['versions'][-1]}",
        "name": "",
        "draft": False,
        "prerelease": row["channel"] != "stable",
        "assets": [
            {
                "name": _installer_template(row).format(version="0.0.1"),
                "browser_download_url": f"https://github.com/{MAIN}/releases/download/old/x.exe",
            }
        ],
    }
    return [
        *_other_app_releases(row["app"], ahead),
        _dev_builds_release(row),
        _github_release(nxt),
        shipped,
    ]


# -- 1. the table itself ----------------------------------------------------------


def test_every_reader_named_in_the_table_is_frozen_here() -> None:
    for name, reader in READERS.items():
        if reader.get("module"):
            module = _frozen(reader["module"])
            assert module.__doc__ and "FROZEN" in module.__doc__, name
            assert reader["frozen_from"] in module.__doc__, (
                f"{reader['module']} must name the tag it was copied from"
            )
    for row in BUILDS:
        assert row["reader"] in READERS, row


def test_every_build_a_published_feed_lists_is_in_the_table() -> None:
    """A new release appends its version to the table (the contract's first step)."""
    known = {(row["app"], ReleaseVersion.parse(v).key()) for row in BUILDS for v in row["versions"]}
    missing = []
    for path in sorted((ROOT / "docs/site/updates/v2").glob("*.json")):
        if path.name == "index.json":
            continue
        feed = live_feed.parse_feed(path.read_bytes(), app_key=path.stem)
        for release in feed.releases:
            if not {"stable", "beta"} & set(release.channels):
                continue
            if (feed.app, ReleaseVersion.parse(release.version).key()) not in known:
                missing.append(f"{feed.app} {release.version}")
    assert not missing, (
        "published but not in tests/unit/release/fixtures/shipped_update_readers.json: "
        + ", ".join(missing)
        + ". Append each to its app's row (or add a row if its update reader changed)."
    )


def test_versions_in_each_row_are_in_order_and_parse() -> None:
    for row in BUILDS:
        keys = [ReleaseVersion.parse(v).key() for v in row["versions"]]
        assert keys == sorted(keys), _ids(row)
        assert ReleaseVersion.parse(row["reports_up_to"]).key() >= keys[-1], _ids(row)


# -- 2. names: an app's files are always called what its copies look for ----------


@pytest.mark.parametrize("row", _rows(), ids=_ids)
def test_file_names_never_change(row: dict[str, Any]) -> None:
    assert _installer_template(row) == row["installer"]["name"], (
        f"{row['app']}'s installer is now named {_installer_template(row)!r}; copies "
        f"{row['versions'][0]}-{row['versions'][-1]} look for {row['installer']['name']!r}"
    )
    if row.get("portable"):
        assert _portable_template(row) == row["portable"]["name"]


@pytest.mark.parametrize("row", _rows(), ids=_ids)
def test_the_publisher_still_classifies_the_files(row: dict[str, Any]) -> None:
    """``asset_kind`` decides which file the feed calls the installer and the zip."""
    nxt = _next_release(row)
    assert rf.asset_kind(nxt.installer) == "installer"
    if nxt.portable:
        assert rf.asset_kind(nxt.portable) == "portable"


@pytest.mark.parametrize("row", [r for r in BUILDS if r["app"] != "quill"], ids=_ids)
def test_publish_release_collects_the_files_by_the_names_copies_look_for(
    row: dict[str, Any], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``publish_release --dist`` uploads what ``dist_files`` finds. A held app
    (QUILL Scan) is listed here as it will be once its owner releases it.

    An external app is never collected from ``--dist``: ``publish_release.py
    --existing`` lists the files its own repository's release carries, by the
    names ``external_asset_names`` gives, so those must be what copies look for."""
    if _external(row):
        nxt = _next_release(row)
        assert rf.app(row["app"]).external
        assert rf.external_asset_names(row["app"], nxt.version) == {
            "installer": nxt.installer,
            "portable": nxt.portable,
        }
        return
    if row["app"] not in rf.FEED_APPS:
        product = next(p for p in PRODUCTS if p.key == row["app"])
        spec = rf.AppRelease(
            key=product.key,
            name=product.name,
            tag_prefix=product.tag_prefix,
            asset_prefix=product.asset_prefix,
            changelog=product.changelog,
            version_file=product.version_file,
            version_constant=product.version_constant,
        )
        monkeypatch.setitem(rf.FEED_APPS, row["app"], spec)
    nxt = _next_release(row)
    wanted = sorted(n for n in (nxt.installer, nxt.portable) if n)
    for name in [*wanted, nxt.installer.replace(".exe", "-beta.1.exe")]:
        (tmp_path / name).write_bytes(b"x")
    assert [p.name for p in rf.dist_files(tmp_path, row["app"], nxt.version)] == wanted


def test_no_other_app_is_named_like_a_shipped_app() -> None:
    """Shipped readers find their app by the start of a file name. Another app
    whose files begin the same way would be offered as an update to them."""
    prefixes = {row["asset_prefix"].lower(): row["app"] for row in BUILDS if row["asset_prefix"]}
    names = [(p.key, p.asset_prefix) for p in PRODUCTS] + [
        (p.key, p.asset_pattern.split("{", 1)[0]) for p in EXTERNAL_PRODUCTS
    ]
    clashes = [
        f"{key} ({name}) starts like {prefixes[prefix]}'s {prefix}"
        for key, name in names
        for prefix in prefixes
        if key != prefixes[prefix] and (name.lower() + "-").startswith(prefix + "-")
    ]
    assert not clashes, clashes


def test_no_sibling_takes_a_bare_v_tag() -> None:
    """QUILL 0.x copies read every tag on the first page and rank ``v<number>``
    as QUILL. Only QUILL's own releases may be tagged that way."""
    for product in PRODUCTS:
        if product.key == "quill":
            continue
        assert not re.match(r"v\d", release_tag(product.key, "1.0.0+1")), product.key


# -- 3. versions: every shipped comparer ranks the next release above itself --------


def _legacy_version(module: ModuleType, tag: str) -> str:
    return module._app_version_from_tag(tag)


@pytest.mark.parametrize("build", [1, 2, 7])
@pytest.mark.parametrize("row", _rows("github-first-page", "github-paged"), ids=_ids)
def test_github_readers_rank_the_next_tag_above_themselves(row: dict[str, Any], build: int) -> None:
    module = _frozen(READERS[row["reader"]]["module"])
    nxt = _next_release(row, build=build)
    assert "+" not in nxt.tag, "a + in a tag is unreadable to the first-page readers"
    seen = _legacy_version(module, nxt.tag)
    for version in [*row["versions"], row["reports_up_to"]]:
        assert module.is_newer_version(version, seen), (
            f"{row['app']} {version} reads {nxt.tag} as {seen!r} and does not rank it newer"
        )


@pytest.mark.parametrize("row", _rows("github-first-page"), ids=_ids)
def test_a_rebuild_reaches_copies_on_older_numbers(row: dict[str, Any]) -> None:
    """The one gap the contract accepts: ``-build.N`` reads to these readers as a
    pre-release of the same number, so a rebuild of the newest shipped number is
    not offered to copies on that number (they take the next release), but it is
    offered to every copy on an older number."""
    module = _frozen("legacy_github_v1")
    newest = row["versions"][-1]
    rebuild = module._app_version_from_tag(release_tag(row["app"], f"{newest}+2"))
    assert not module.is_newer_version(newest, rebuild)
    for older in row["versions"][:-1]:
        assert module.is_newer_version(older, rebuild), (older, rebuild)


@pytest.mark.parametrize("row", _rows("github-first-page", "github-paged"), ids=_ids)
def test_github_readers_order_later_builds_of_the_next_release(row: dict[str, Any]) -> None:
    module = _frozen(READERS[row["reader"]]["module"])
    tags = [_next_release(row, build=b).tag for b in (1, 2, 3, 10)]
    seen = [_legacy_version(module, t) for t in tags]
    for older, newer in zip(seen, seen[1:], strict=False):
        assert module.is_newer_version(older, newer), (older, newer)


@pytest.mark.parametrize("row", _rows("v2-feed"), ids=_ids)
def test_feed_readers_rank_the_next_version_above_themselves(row: dict[str, Any]) -> None:
    versioning = _frozen("v2_feed_2026_12.versioning")
    nxt = _next_release(row)
    for version in [*row["versions"], row["reports_up_to"]]:
        assert versioning.sort_key(nxt.version) > versioning.sort_key(version)
    # The tag must read as the same build to the frozen parser.
    assert versioning.sort_key(nxt.tag) == versioning.sort_key(nxt.version)


def test_quill_0x_ranks_the_next_quill_tag_above_itself_and_siblings_below() -> None:
    module = _frozen("quill_editor_0x")
    (row,) = [r for r in BUILDS if r["reader"] == "quill-editor-0x"]
    nxt = _next_release(row)
    for version in [*row["versions"], row["reports_up_to"]]:
        assert module.is_newer_version(version, nxt.tag), (version, nxt.tag)
    for product in PRODUCTS:
        if product.key != "quill":
            sibling = release_tag(product.key, "99.0.0+1")
            assert not module.is_newer_version("0.1", sibling), sibling


# -- 4. the whole check, over the listing or the feed today's tools produce ---------


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
@pytest.mark.parametrize("row", _rows("github-first-page"), ids=_ids)
def test_first_page_readers_find_and_offer_the_next_release(
    row: dict[str, Any], portable: bool
) -> None:
    module = _frozen("legacy_github_v1")
    nxt = _next_release(row)
    # The worst place the page budget allows: PAGE_BUDGET newer releases ahead.
    listing = _listing(row, nxt, ahead=feed_publish.PAGE_BUDGET - 1)
    seen = listing[: module.PAGE_SIZE]
    found = module.releases_from_listing(seen, row["asset_prefix"], prefer_portable=portable)
    stable = [r for r in found if not r.prerelease]
    newest = stable[0] if stable else None  # what Radio 3.0.x and Lite 1.x take
    assert newest is not None and newest.version == module._app_version_from_tag(nxt.tag)
    assert module.is_newer_version(row["reports_up_to"], newest.version)
    wanted = nxt.portable if portable and nxt.portable else nxt.installer
    assert newest.download_url == nxt.asset_url(wanted)
    assert "/releases/download/" in newest.download_url


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
@pytest.mark.parametrize("row", _rows("github-paged"), ids=_ids)
def test_paged_readers_find_and_offer_the_next_release(row: dict[str, Any], portable: bool) -> None:
    module = _frozen("legacy_github_paged")
    policy = _frozen("v2_feed_2026_12.policy")
    channels = _frozen("v2_feed_2026_12.channels")
    nxt = _next_release(row)
    listing = _listing(row, nxt, ahead=feed_publish.PAGED_BUDGET - 1)
    seen = listing[: module.REACH]
    found = module.releases_from_listing(seen, row["asset_prefix"], prefer_portable=portable)
    decision = policy.choose_offer(row["reports_up_to"], found, channels.ChannelState())
    assert decision.target is not None
    assert decision.target.version == module._app_version_from_tag(nxt.tag)
    wanted = nxt.portable if portable and nxt.portable else nxt.installer
    assert decision.target.download_url == nxt.asset_url(wanted)


def test_quill_0x_finds_the_next_quill_release_on_the_first_page() -> None:
    module = _frozen("quill_editor_0x")
    (row,) = [r for r in BUILDS if r["reader"] == "quill-editor-0x"]
    nxt = _next_release(row)
    listing = _listing(row, nxt, ahead=feed_publish.PAGE_BUDGET - 1)
    found = module.releases_from_listing(listing[: module.PAGE_SIZE])
    best = module.select_latest(found, include_prereleases=True)
    assert best is not None and best.version == nxt.tag
    assert best.download_url == nxt.asset_url(nxt.installer)


def test_page_budgets_stay_inside_what_shipped_readers_read() -> None:
    first_page = READERS["github-first-page"]["page_reach"]
    assert first_page == _frozen("legacy_github_v1").PAGE_SIZE
    assert feed_publish.PAGE_BUDGET + 10 <= first_page
    assert feed_publish.PAGED_READER_REACH <= _frozen("legacy_github_paged").REACH
    assert feed_publish.PAGED_BUDGET < feed_publish.PAGED_READER_REACH
    for row in _rows("github-first-page", "quill-editor-0x"):
        if row.get("page_budget_exception"):
            continue
        assert row["app"] in feed_publish.ONE_PAGE_READERS, (
            f"{row['app']} copies read one page; feed_publish.ONE_PAGE_READERS must hold them"
        )
        newest = ReleaseVersion.parse(row["versions"][-1])
        held = ReleaseVersion.parse(feed_publish.ONE_PAGE_READERS[row["app"]])
        assert held >= newest, row["app"]


# -- 5. the signed v2 feed ---------------------------------------------------------


def _throwaway_key() -> tuple[bytes, bytes]:
    nacl = pytest.importorskip("nacl.signing")
    key = nacl.SigningKey(b"\x07" * 32)
    return bytes(key), bytes(key.verify_key)


def _feed_bytes(
    row: dict[str, Any], seed: bytes, nxt: NextRelease | None = None
) -> tuple[bytes, str, Any]:
    """The feed today's publisher writes when the next release (or *nxt*)
    reaches Stable, beside older and withdrawn entries, signed as feed_tool
    signs it."""
    nxt = nxt or _next_release(row)
    assets = [
        FeedAsset("installer", nxt.installer, nxt.asset_url(nxt.installer), 300_000_000, "b" * 64)
    ]
    if nxt.portable:
        assets.append(
            FeedAsset("portable", nxt.portable, nxt.asset_url(nxt.portable), 120_000_000, "c" * 64)
        )
    build_info = f"{row['asset_prefix']}-{rf.file_version_text(nxt.version)}-build.json"
    assets.append(FeedAsset("build-info", build_info, nxt.asset_url(build_info), 900, "d" * 64))
    feed = feed_publish.new_feed(row["app"], row["app"])
    old = _next_release(row)
    old_version = row["versions"][-1]
    feed = feed_publish.list_release(
        feed,
        version=old_version,
        tag=release_tag(row["app"], old_version),
        channel="beta",
        assets=[FeedAsset("installer", old.installer, old.asset_url(old.installer), 1, "e" * 64)],
        now=NOW - timedelta(days=60),
    )
    feed = feed_publish.promote(feed, old_version, "stable", now=NOW - timedelta(days=50))
    feed = feed_publish.list_release(
        feed,
        version=nxt.version,
        tag=nxt.tag,
        channel="beta",
        assets=assets,
        now=NOW - timedelta(days=8),
        notes_summary="What is new.",
        runtime={"python": "3.14"},
        data_formats={"settings": 2},
        reads_formats={"settings": 2},
    )
    feed = feed_publish.promote(feed, nxt.version, "stable", now=NOW, skip_soak_reason="contract")
    feed = feed_publish.revoke(feed, old_version, reason="superseded", now=NOW)
    data = feed.to_bytes()
    return data, feed_publish.sign_bytes(data, seed), nxt


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
@pytest.mark.parametrize("row", _rows("v2-feed"), ids=_ids)
def test_feed_readers_accept_and_offer_what_the_publisher_writes(
    row: dict[str, Any], portable: bool
) -> None:
    feed_mod = _frozen("v2_feed_2026_12.feed")
    offers = _frozen("v2_feed_2026_12.offers")
    policy = _frozen("v2_feed_2026_12.policy")
    channels = _frozen("v2_feed_2026_12.channels")
    seed, public = _throwaway_key()
    data, sig, nxt = _feed_bytes(row, seed)
    reader = READERS["v2-feed"]
    assert len(data) < reader["max_bytes"]
    assert feed_mod.verify_feed_bytes(data, sig, [public])
    parsed = feed_mod.parse_feed(data, app_key=row["app"])
    assert not parsed.is_expired(NOW + timedelta(days=feed_publish.WARN_DAYS))
    listed = offers.offers_from_feed(parsed, portable=portable)
    decision = policy.choose_offer(row["reports_up_to"], listed, channels.ChannelState())
    assert decision.target is not None and decision.target.version == nxt.version
    wanted = nxt.portable if portable and nxt.portable else nxt.installer
    assert decision.target.download_url == nxt.asset_url(wanted)
    assert decision.target.download_url.startswith("https://github.com/")
    assert "/releases/download/" in decision.target.download_url


def _rebuild_release(row: dict[str, Any]) -> NextRelease:
    """The next build of the number *row* last shipped (1.0.0+1 -> 1.0.0+2)."""
    newest = ReleaseVersion.parse(row["versions"][-1])
    major, minor, patch = newest.base
    version = f"{major}.{minor}.{patch}+{(newest.build or 0) + 1}"
    plain = rf.file_version_text(version)
    portable = _portable_template(row)
    return NextRelease(
        app=row["app"],
        version=version,
        tag=release_tag(row["app"], version),
        installer=_installer_template(row).format(version=plain),
        portable=portable.format(version=plain) if portable else None,
    )


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
@pytest.mark.parametrize("row", _rows("v2-feed"), ids=_ids)
def test_feed_readers_take_a_rebuild_of_the_number_they_are_on(
    row: dict[str, Any], portable: bool
) -> None:
    """A same-number rebuild (QuillVille 1.0.0+2, 2026-12-24) is offered to a
    copy on the build before it: the frozen reader ranks the build, and the
    file names do not change with it, so the copy finds the rebuild's file."""
    versioning = _frozen("v2_feed_2026_12.versioning")
    offers = _frozen("v2_feed_2026_12.offers")
    policy = _frozen("v2_feed_2026_12.policy")
    channels = _frozen("v2_feed_2026_12.channels")
    feed_mod = _frozen("v2_feed_2026_12.feed")
    rebuild = _rebuild_release(row)
    assert versioning.sort_key(rebuild.version) > versioning.sort_key(row["reports_up_to"])
    assert versioning.sort_key(rebuild.tag) == versioning.sort_key(rebuild.version)
    seed, public = _throwaway_key()
    data, sig, _ = _feed_bytes(row, seed, rebuild)
    assert feed_mod.verify_feed_bytes(data, sig, [public])
    listed = offers.offers_from_feed(
        feed_mod.parse_feed(data, app_key=row["app"]), portable=portable
    )
    decision = policy.choose_offer(row["reports_up_to"], listed, channels.ChannelState())
    assert decision.target is not None and decision.target.version == rebuild.version
    wanted = rebuild.portable if portable and rebuild.portable else rebuild.installer
    assert decision.target.download_url == rebuild.asset_url(wanted)


def test_a_feed_signed_twice_during_a_key_rotation_still_verifies_for_old_copies() -> None:
    """The contract's rotation rule: both signatures in one sidecar."""
    feed_mod = _frozen("v2_feed_2026_12.feed")
    nacl = pytest.importorskip("nacl.signing")
    (row,) = [r for r in BUILDS if r["reader"] == "v2-feed"][:1]
    seed, public = _throwaway_key()
    data, sig, _ = _feed_bytes(row, seed)
    new_seed = bytes(nacl.SigningKey(b"\x09" * 32))
    second = feed_publish.sign_bytes(data, new_seed, key_id="quill-feed-next")
    both = sig + second.split("\n", 2)[2]
    assert feed_mod.verify_feed_bytes(data, both, [public])


def test_the_format_and_the_place_are_what_feed_readers_read() -> None:
    reader = READERS["v2-feed"]
    assert reader["format"] == live_feed.FEED_FORMAT
    assert reader["format"] == _frozen("v2_feed_2026_12.feed").FEED_FORMAT
    assert reader["feed_base"] == feed_fetch.DEFAULT_FEED_BASE
    assert rf.feed_dir(ROOT) == ROOT / "docs" / "site" / "updates" / "v2"
    pages = (ROOT / ".github/workflows/github-pages.yml").read_text(encoding="utf-8")
    assert "cp -R docs/site/. site-root/" in pages, "the site must still carry docs/site/updates/v2"


def test_every_key_a_shipped_build_pins_is_still_trusted() -> None:
    """A rotation keeps the old key in the trusted set (and in the signatures)
    until every build that pins only the old key has a written end date."""
    trusted = {base64.b64encode(k).decode() for k in live_feed.trusted_feed_keys()}
    frozen = {
        base64.b64encode(k).decode() for k in _frozen("v2_feed_2026_12.feed").trusted_feed_keys()
    }
    pinned = set(READERS["v2-feed"]["pinned_keys"])
    assert pinned == frozen
    assert pinned <= trusted


@pytest.mark.parametrize("row", _rows("v2-feed"), ids=_ids)
def test_the_published_feed_verifies_and_reaches_for_every_shipped_feed_reader(
    row: dict[str, Any],
) -> None:
    """The bytes on the site, read by the frozen reader with its bundled key.

    An app's first release is listed on Beta before it is promoted (QuillVille
    1.0.0+1), and its copies are then Beta copies, so until anything reaches
    Stable the newest Beta build is what has to reach them."""
    pytest.importorskip("nacl")
    feed_mod = _frozen("v2_feed_2026_12.feed")
    path = ROOT / "docs/site/updates/v2" / f"{row['app']}.json"
    assert path.is_file(), f"{path.name} is gone; copies {row['versions']} read it"
    data = path.read_bytes()
    sig = path.with_name(path.name + ".sig").read_text(encoding="utf-8")
    assert feed_mod.verify_feed_bytes(data, sig), f"{path.name} is not signed with the pinned key"
    parsed = feed_mod.parse_feed(data, app_key=row["app"])
    current = parsed.current("stable") or parsed.current("beta")
    assert current is not None, f"{path.name} lists nothing on Stable or Beta"
    versioning = _frozen("v2_feed_2026_12.versioning")
    assert versioning.sort_key(current.version) >= versioning.sort_key(row["versions"][-1])


# -- 6. what an old updater runs ----------------------------------------------------


@pytest.mark.parametrize(
    "row",
    # An external app's installer is in its own repository, and no shipped
    # Perspective Meetings copy runs one: its reader saves the verified file in
    # Downloads and the person runs Setup.
    [r for r in BUILDS if r["installer"]["source"].endswith(".iss") and not _external(r)],
    ids=_ids,
)
def test_installers_still_take_what_old_updaters_pass(row: dict[str, Any]) -> None:
    """Old updaters pass /VERYSILENT /SUPPRESSMSGBOXES /NORESTART (Inno's own),
    and only some pass /CHANNEL=. Without it the shared-runtime fragment must
    infer Stable from a final AppVersion, which the build passes without a build."""
    script = (ROOT / row["installer"]["source"]).read_text(encoding="utf-8", errors="replace")
    product = next(p for p in PRODUCTS if p.key == row["app"])
    if not product.shared_runtime:
        return
    assert "installer\\shared-runtime.iss" in script, "the installer must bring its own runtime"
    fragment = (ROOT / "installer/shared-runtime.iss").read_text(encoding="utf-8")
    assert "{param:CHANNEL|}" in fragment
    assert "Pos('-', '{#AppVersion}')" in fragment
    nxt = _next_release(row)
    assert "-" not in rf.file_version_text(nxt.version), (
        "a final build's AppVersion must carry no '-', or an updater that passes no "
        "/CHANNEL= installs it into the Beta runtime slot"
    )


def test_stable_never_takes_a_dev_numbered_build() -> None:
    """Stable never takes a pre-release number, so a Stable build always has a
    release of its own (never only the rolling, always-prerelease Dev one)."""
    feed = feed_publish.new_feed("radio", "Quill Radio")
    feed = feed_publish.list_release(
        feed,
        version="9.9.9-dev.20261223.1",
        tag="dev-builds",
        channel="dev",
        assets=[],
        now=NOW - timedelta(days=30),
    )
    feed = feed_publish.promote(feed, "9.9.9-dev.20261223.1", "beta", now=NOW - timedelta(days=20))
    checks = feed_publish.promotion_checks(feed, "9.9.9-dev.20261223.1", "stable", now=NOW)
    assert any(c.id == "P4" and not c.passed for c in checks)


def test_every_parse_of_a_tag_today_matches_its_version() -> None:
    """``parse_release_tag`` and the canonical version agree for the next releases."""
    for row in BUILDS:
        nxt = _next_release(row)
        if _external(row):
            # Its tag lives in its own repository, so this tree's tag grammar
            # (which reads a bare v<number> as QUILL) does not apply; the
            # catalogue's spelling does.
            assert nxt.tag == EXTERNAL_BY_KEY[row["app"]].tag(nxt.version)
            continue
        parsed = parse_release_tag(nxt.tag)
        assert parsed is not None and parsed.app_key == row["app"]
        assert ReleaseVersion.parse(parsed.version).key() == ReleaseVersion.parse(nxt.version).key()


# -- 7. Perspective Meetings 2.1.0: its own reader, over QUILL's feed ----------------
#
# Perspective Meetings is released from its own repository and QUILL lists those
# releases in updates/v2/perspectivemeetings.json. Its reader reads the same format
# under the same key, but it is its own code (a different download repository, tag
# shape, size limit, revoked rule and comparer), so it is frozen on its own rather
# than stood in for by the v2-feed copy. It checks with the real clock, so the feeds
# built here are dated now.

_PM_READER = "perspective-meetings-v2-feed"


def _pm() -> ModuleType:
    pytest.importorskip("cryptography")
    return _frozen(READERS[_PM_READER]["module"])


def _pm_checker(module: ModuleType, public: bytes, *, portable: bool, row: dict[str, Any]):
    config = module.FROZEN_CONFIG
    return module.UpdateChecker(
        feed_url=config["feed_url"],
        edition="portable" if portable else "installer",
        channel=config["channel"],
        pinned_keys=(public,),
        app_key=config["app_key"],
        current_version=row["reports_up_to"],
    )


def _pm_feed_bytes(row: dict[str, Any], seed: bytes) -> tuple[bytes, str, NextRelease]:
    """What ``publish_release.py --existing`` and ``promote_release.py`` write when
    the next release reaches Stable: its own repository's files, beside the
    shipped release (withdrawn), signed as feed_tool signs it."""
    now = datetime.now(UTC)
    nxt = _next_release(row)
    product = EXTERNAL_BY_KEY[row["app"]]

    def assets(version: str, digest: str) -> list[FeedAsset]:
        tag = rf.tag_for(row["app"], version)
        return [
            FeedAsset(
                kind,
                name,
                f"https://github.com/{product.repo}/releases/download/{tag}/{name}",
                200_000_000,
                digest * 64,
            )
            for kind, name in rf.external_asset_names(row["app"], version).items()
        ]

    old = row["versions"][-1]
    feed = feed_publish.new_feed(row["app"], product.name)
    feed = feed_publish.list_release(
        feed,
        version=old,
        tag=rf.tag_for(row["app"], old),
        channel="beta",
        assets=assets(old, "e"),
        now=now - timedelta(days=30),
        notes_url=f"https://github.com/{product.repo}/releases/tag/{rf.tag_for(row['app'], old)}",
    )
    feed = feed_publish.promote(feed, old, "stable", now=now - timedelta(days=20))
    feed = feed_publish.list_release(
        feed,
        version=nxt.version,
        tag=nxt.tag,
        channel="beta",
        assets=assets(nxt.version, "b"),
        now=now - timedelta(days=8),
        notes_url=f"https://github.com/{product.repo}/releases/tag/{nxt.tag}",
        notes_summary="What is new.",
    )
    feed = feed_publish.promote(feed, nxt.version, "stable", now=now, skip_soak_reason="contract")
    feed = feed_publish.revoke(feed, old, reason="superseded", now=now)
    data = feed.to_bytes()
    return data, feed_publish.sign_bytes(data, seed), nxt


def test_perspective_meetings_reader_is_configured_as_the_table_says() -> None:
    module = _pm()
    reader = READERS[_PM_READER]
    config = module.FROZEN_CONFIG
    (row,) = _rows(_PM_READER)
    product = EXTERNAL_BY_KEY[row["app"]]
    assert reader["format"] == module.FEED_FORMAT == live_feed.FEED_FORMAT
    assert reader["feed_base"] == feed_fetch.DEFAULT_FEED_BASE
    assert config["feed_url"] == reader["feed_base"] + f"{row['app']}.json"
    assert "community-access.github.io" in module.FEED_HOSTS
    assert config["app_key"] == row["app"] and config["channel"] == row["channel"]
    assert list(config["pinned_keys"]) == reader["pinned_keys"]
    assert config["key_id"] == reader["key_id"] == READERS["v2-feed"]["key_id"]
    assert reader["max_bytes"] == module.MAX_METADATA_BYTES
    assert module.DOWNLOAD_PATH_PREFIX == f"/{product.repo}/releases/download/"
    assert reader["repo"] == product.repo and row["repo"] == product.repo
    # Every key it pins is still trusted, as for every other shipped reader.
    trusted = {base64.b64encode(k).decode() for k in live_feed.trusted_feed_keys()}
    assert set(reader["pinned_keys"]) <= trusted


def test_perspective_meetings_reader_ranks_the_next_release_above_itself() -> None:
    module = _pm()
    for row in _rows(_PM_READER):
        nxt = _next_release(row)
        assert module._TAG.fullmatch(nxt.tag), nxt.tag
        assert module.version_key(nxt.tag) == module.version_key(nxt.version)
        for version in [*row["versions"], row["reports_up_to"]]:
            assert module.version_key(nxt.version) > module.version_key(version), version


@pytest.mark.parametrize("portable", [False, True], ids=["installed", "portable"])
@pytest.mark.parametrize("row", _rows(_PM_READER), ids=_ids)
def test_perspective_meetings_reader_accepts_and_offers_what_the_publisher_writes(
    row: dict[str, Any], portable: bool
) -> None:
    module = _pm()
    seed, public = _throwaway_key()
    data, sig, nxt = _pm_feed_bytes(row, seed)
    assert len(data) < READERS[_PM_READER]["max_bytes"]
    release = _pm_checker(module, public, portable=portable, row=row)._validate(data, sig)
    wanted = nxt.portable if portable and nxt.portable else nxt.installer
    assert release.version == nxt.version and release.tag == nxt.tag
    assert release.is_newer
    assert release.artifact_name == wanted
    assert release.artifact_url == nxt.asset_url(wanted)
    assert release.artifact_sha256 == "b" * 64
    # A key rotation's second sig: line does not stop it.
    nacl = pytest.importorskip("nacl.signing")
    second = feed_publish.sign_bytes(
        data, bytes(nacl.SigningKey(b"\x09" * 32)), key_id="quill-feed-next"
    )
    both = sig + second.split("\n", 2)[2]
    again = _pm_checker(module, public, portable=portable, row=row)._validate(data, both)
    assert again.version == nxt.version


def test_the_published_perspective_meetings_feed_verifies_for_its_shipped_reader() -> None:
    """The bytes on the site, read by the frozen reader with its pinned key.

    Its copies check Stable only. Until a release is promoted there the reader
    finds nothing to offer, which is a correct answer, so every other rule
    (signature, format, app, expiry, URLs, tag, digest) is checked on Beta too."""
    module = _pm()
    config = module.FROZEN_CONFIG
    (row,) = _rows(_PM_READER)
    path = ROOT / "docs/site/updates/v2" / f"{row['app']}.json"
    assert path.is_file(), f"{path.name} is gone; copies {row['versions']} read it"
    data = path.read_bytes()
    sig = path.with_name(path.name + ".sig").read_text(encoding="utf-8")
    pinned = tuple(base64.b64decode(k) for k in config["pinned_keys"])
    parsed = live_feed.parse_feed(data, app_key=row["app"])
    for channel in ("stable", "beta"):
        if parsed.current(channel) is None:
            continue
        release = module.UpdateChecker(
            feed_url=config["feed_url"],
            edition="installer",
            channel=channel,
            pinned_keys=pinned,
            app_key=config["app_key"],
            current_version=row["reports_up_to"],
        )._validate(data, sig)
        assert module.version_key(release.version) >= module.version_key(row["versions"][-1])
        break
    else:
        pytest.fail(f"{path.name} lists nothing on Stable or Beta")
