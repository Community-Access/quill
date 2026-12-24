"""Apps released from a repository of their own: Perspective Meetings in QuillVille.

QUILL holds none of its code. What it holds -- its row in
``EXTERNAL_PRODUCTS``, its catalogue row, its signs, its feed listing -- is
what these tests pin, each against a fake world: no network, no registry, no
GitHub, and a throwaway feed key, never the family's.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville import fetch
from quill.core.quillville.builtin import builtin_catalogue
from quill.core.quillville.catalog import CatalogueError, app_by_key, validate_app_field
from quill.core.quillville.local import (
    LocalEnvironment,
    UninstallEntry,
    display_name_matches,
    hashed_mutex_name,
    probe_running,
    resolve_local,
)
from quill.core.quillville.signs import page_names_version, read_external_signs
from quill.core.release_catalog import (
    BY_KEY,
    EXTERNAL_BY_KEY,
    EXTERNAL_PRODUCTS,
    PRODUCTS,
    ExternalProduct,
    feed_enabled,
    release_repo,
)

KEY = "perspectivemeetings"
REPO = "Community-Access/perspective-meetings-windows"
_DIGEST = "c" * 64


def _meetings() -> ExternalProduct:
    return EXTERNAL_BY_KEY[KEY]


# -- the release catalogue -----------------------------------------------------------


def test_the_external_row_is_not_a_family_product() -> None:
    """No family build, version or sibling gate may look for its source here."""
    assert KEY not in BY_KEY
    assert KEY not in {product.key for product in PRODUCTS}
    assert {product.key for product in EXTERNAL_PRODUCTS}.isdisjoint(BY_KEY)


def test_its_identity_follows_its_own_release() -> None:
    product = _meetings()
    assert product.repo == REPO and release_repo(KEY) == REPO
    assert release_repo("radio") == "Community-Access/quill"
    assert product.tag("2.1.0") == "v2.1.0"
    assert product.asset_name("2.1.0", "installer") == "Perspective-Meetings-2.1.0-setup.exe"
    assert product.asset_name("2.1.0", "portable") == "Perspective-Meetings-2.1.0-portable.zip"
    assert product.asset_prefix == "Perspective-Meetings"
    assert product.uninstall_key == "{BCB09648-4E72-4267-85E8-06BCE475AB6C}_is1"
    assert "2.0.0" not in product.asset_pattern  # the version is never part of the pattern


def test_the_feed_tools_may_list_it_unless_held() -> None:
    assert feed_enabled(KEY)
    assert feed_enabled("radio") and not feed_enabled("player") and not feed_enabled("nope")


# -- the catalogue row -----------------------------------------------------------------


def test_its_catalogue_row_carries_where_it_comes_from() -> None:
    app = app_by_key(builtin_catalogue(), KEY)
    assert app is not None
    assert app.release_repo == REPO
    assert app.asset_pattern == "Perspective-Meetings-{version}-{kind}"
    assert app.uninstall_key == _meetings().uninstall_key
    assert app.launcher_exe == "Perspective Meetings.exe"
    assert app.portable_dir == "Perspective Meetings"
    assert app.module == ""  # nothing of it runs from this source tree
    assert app.user_guide_url.endswith("/docs/perspective-meetings/USER-GUIDE.html")


def test_no_family_row_names_another_repository() -> None:
    for app in builtin_catalogue().apps:
        if app.key != KEY:
            assert not app.release_repo and not app.asset_pattern and not app.uninstall_key


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("release_repo", "someone-else/perspective-meetings-windows"),
        ("release_repo", "Community-Access/../quill"),
        ("release_repo", "https://github.com/Community-Access/x"),
        ("asset_pattern", "../Perspective-{version}-{kind}"),
        ("asset_pattern", "Perspective-Meetings-{kind}"),
        ("uninstall_key", "Perspective Meetings"),
        ("uninstall_key", "{BCB09648}_is1"),
    ],
)
def test_a_catalogue_cannot_point_anywhere_else(name: str, value: str) -> None:
    with pytest.raises(CatalogueError):
        validate_app_field(name, value)


# -- its releases ------------------------------------------------------------------------


def _release(tag: str, *names: str, prerelease: bool = False, repo: str = REPO) -> dict[str, Any]:
    return {
        "tag_name": tag,
        "published_at": "2026-12-24T00:00:00Z",
        "body": f"Notes for {tag}",
        "prerelease": prerelease,
        "assets": [
            {
                "name": name,
                "browser_download_url": f"https://github.com/{repo}/releases/download/{tag}/{name}",
                "digest": f"sha256:{_DIGEST}",
            }
            for name in names
        ],
    }


def _listing() -> list[object]:
    return [
        _release(
            "v2.1.0",
            "Perspective-Meetings-2.1.0-setup.exe",
            "Perspective-Meetings-2.1.0-portable.zip",
            "Perspective-Meetings-2.1.0-documentation.zip",
            "SHA256SUMS.txt",
        ),
        _release("v2.0.0", "Perspective-Meetings-2.0.0-setup.exe"),
        _release("v2.2.0", "Perspective-Meetings-2.2.0-setup-UNSIGNED.exe"),
    ]


def test_its_listing_is_read_once_and_every_release_is_marked() -> None:
    asked: list[str] = []

    def reader(url: str) -> list[object]:
        asked.append(url)
        return _listing()

    rows = fetch.fetch_external_releases([REPO], fetch=reader)
    assert asked == [f"https://api.github.com/repos/{REPO}/releases"]
    assert all(row[fetch.REPO_FIELD] == REPO for row in rows)  # type: ignore[index]


def test_a_repository_outside_the_family_is_never_asked() -> None:
    def reader(url: str) -> list[object]:
        raise AssertionError(url)

    assert fetch.fetch_external_releases(["evil/repo", "Community-Access/../x"], fetch=reader) == []


def test_its_downloads_are_matched_by_exact_name() -> None:
    catalogue = builtin_catalogue()
    app = app_by_key(catalogue, KEY)
    assert app is not None
    rows = fetch.fetch_external_releases([REPO], fetch=lambda _url: _listing())
    installers = fetch.app_releases(app, catalogue.apps, rows, portable=False)
    assert [(r.version, r.asset_name) for r in installers] == [
        ("2.1.0", "Perspective-Meetings-2.1.0-setup.exe"),
        ("2.0.0", "Perspective-Meetings-2.0.0-setup.exe"),
    ]  # the UNSIGNED file of 2.2.0 is no download
    assert installers[0].digest == _DIGEST and installers[0].tag == "v2.1.0"
    portable = fetch.app_releases(app, catalogue.apps, rows, portable=True)
    assert [r.asset_name for r in portable] == ["Perspective-Meetings-2.1.0-portable.zip"]


def test_a_file_hosted_anywhere_else_is_not_its_download() -> None:
    catalogue = builtin_catalogue()
    app = app_by_key(catalogue, KEY)
    assert app is not None
    stray = _release(
        "v2.1.0", "Perspective-Meetings-2.1.0-setup.exe", repo="Community-Access/quill"
    )
    rows = [{**stray, fetch.REPO_FIELD: REPO}]
    assert fetch.app_releases(app, catalogue.apps, rows, portable=False) == ()


def test_family_apps_never_take_its_releases_and_it_never_takes_theirs() -> None:
    catalogue = builtin_catalogue()
    radio = app_by_key(catalogue, "radio")
    meetings = app_by_key(catalogue, KEY)
    assert radio is not None and meetings is not None
    own = _release(
        "quill-radio-v3.1.0", "Quill-Radio-Setup-Shared-3.1.0.exe", repo="Community-Access/quill"
    )
    marked = {**own, fetch.REPO_FIELD: REPO}
    assert fetch.app_releases(radio, catalogue.apps, [marked], portable=False) == ()
    assert len(fetch.app_releases(radio, catalogue.apps, [own], portable=False)) == 1
    assert fetch.app_releases(meetings, catalogue.apps, [own], portable=False) == ()


def test_an_unreadable_repository_is_not_checked_rather_than_empty() -> None:
    def reader(_url: str) -> list[object]:
        raise OSError("offline")

    rows = fetch.fetch_external_releases([REPO], fetch=reader)
    catalogue = builtin_catalogue()
    assert fetch.unread_app_keys(catalogue.apps, rows) == {KEY}
    assert fetch.unread_app_keys(catalogue.apps, _listing()) == frozenset()


def test_the_window_does_not_call_an_unread_house_dark() -> None:
    from dataclasses import replace

    from quill.apps.quillville_model import build_rows, lost_sign_sentences
    from quill.core.quillville.catalog import Catalogue

    catalogue = builtin_catalogue()
    app = app_by_key(catalogue, KEY)
    assert app is not None
    lit = Catalogue(apps=(replace(app, lit=True, missing_signs=()),))
    kwargs: dict[str, Any] = {
        "releases_checked": True,
        "prereleases_for": lambda _key: False,
    }
    assert lost_sign_sentences(lit, {}, {}, **kwargs) != []
    assert lost_sign_sentences(lit, {}, {}, unread=frozenset({KEY}), **kwargs) == []
    rows = build_rows(
        lit,
        {},
        {},
        quillville_version="1.0.0",
        working={},
        new_keys=frozenset(),
        dev_build=False,
        source_mode=False,
        unread=frozenset({KEY}),
        **kwargs,
    )
    assert [row.key for row in rows] == [KEY]
    # Not checked rather than dark; Install reads the listings again first.
    assert rows[0].status.status == "Not installed. Install checks for its newest version first."


def test_services_read_its_repository_only_with_the_real_listing() -> None:
    from quill.apps.quillville_model import QuillVilleServices

    fake = QuillVilleServices(data_dir=Path("."), local_env=LocalEnvironment, releases=list)
    assert fake.releases_from([REPO]) == []  # a caller's own listing is the whole answer
    given = QuillVilleServices(
        data_dir=Path("."),
        local_env=LocalEnvironment,
        releases=list,
        external_releases=lambda repos: [{"repos": list(repos)}],
    )
    assert given.releases_from([REPO]) == [{"repos": [REPO]}]
    assert given.releases_from([]) == []


# -- on this computer ----------------------------------------------------------------------


def test_inno_setups_default_display_name_matches() -> None:
    assert display_name_matches("Perspective Meetings version 2.1.0", "Perspective Meetings")
    assert display_name_matches("Quill Radio 3.0.4", "Quill Radio")
    assert not display_name_matches("Perspective Meetings versions", "Perspective Meetings")
    assert not display_name_matches("Perspective Meetings Pro 2", "Perspective Meetings")


def test_an_installed_copy_is_found_by_its_appid_whatever_it_is_called() -> None:
    app = app_by_key(builtin_catalogue(), KEY)
    assert app is not None
    folder = Path("C:/Users/x/AppData/Local/Programs/Perspective Meetings")
    entry = UninstallEntry(
        display_name="Something renamed",
        install_location=str(folder),
        display_version="2.1.0",
        uninstall_string=f'"{folder / "unins000.exe"}"',
        hive="HKCU",
        view="64",
        key_name="{bcb09648-4e72-4267-85e8-06bce475ab6c}_is1",
    )
    launcher = folder / "Perspective Meetings.exe"
    env = LocalEnvironment(uninstall_entries=lambda: [entry], is_file=lambda path: path == launcher)
    found = resolve_local(app, env)
    assert found.kind == "installed" and found.version == "2.1.0"
    assert found.launcher == launcher and found.uninstall == entry


def test_its_single_instance_guard_is_read_without_claiming_it() -> None:
    app = app_by_key(builtin_catalogue(), KEY)
    assert app is not None
    asked: list[str] = []

    def probe(prefix: str) -> bool:
        asked.append(prefix)
        return True

    assert probe_running(app, LocalEnvironment(probe_hashed_mutex=probe)) is True
    assert asked == ["PerspectiveMeetings"]
    # Its own single_instance.py: sha256 of the user name, first 20 hex digits.
    assert hashed_mutex_name("PerspectiveMeetings", "jeff") == (
        "PerspectiveMeetings-" + __import__("hashlib").sha256(b"jeff").hexdigest()[:20]
    )


def test_a_portable_copy_gets_the_family_version_marker(tmp_path: Path) -> None:
    from quill.core.quillville.actions import ActionEnvironment, install_app
    from quill.core.quillville.fetch import AppRelease

    app = app_by_key(builtin_catalogue(), KEY)
    assert app is not None
    from quillville_fakes import write_portable_zip

    from quill.platform.windows.authenticode import VALID, SignatureCheck

    marked: list[tuple[Path, str]] = []
    signed = SignatureCheck(VALID, signer="Jeffrey Bishop")
    env = ActionEnvironment(
        # Its own zip, signed by its own publisher: every program is asked first.
        download=lambda _url, dest, *_a: write_portable_zip(
            dest, ("Perspective Meetings/Perspective Meetings.exe",)
        ),
        verify_signature=lambda _path: signed,
        publisher_for=lambda _key: "Jeffrey Bishop",
        extract=lambda *_args: None,
        unlink=lambda _path: None,
        make_dir=lambda _path: None,
        write_version_marker=lambda folder, version: marked.append((folder, version)),
        download_dir=tmp_path / "downloads",
    )
    release = AppRelease(
        app_key=KEY,
        version="2.1.0",
        tag="v2.1.0",
        published_at="",
        notes="",
        prerelease=False,
        kind="portable",
        asset_name="Perspective-Meetings-2.1.0-portable.zip",
        url=f"https://github.com/{REPO}/releases/download/v2.1.0/x.zip",
        digest=_DIGEST,
    )
    local_env = LocalEnvironment(portable_parent=tmp_path / "apps")
    result = install_app(app, release, local_env=local_env, env=env)
    assert result.ok, result.message
    assert marked == [(tmp_path / "apps" / "Perspective Meetings", "2.1.0")]


def test_the_marker_it_writes_is_one_the_family_reads(tmp_path: Path) -> None:
    from quill.core.app_version import read_marker
    from quill.core.app_version import write_marker as _write_version_marker

    _write_version_marker(tmp_path, "2.1.0")
    assert read_marker(tmp_path) == "2.1.0"


# -- its signs ----------------------------------------------------------------------------


def test_a_hosted_page_names_a_version_only_in_a_heading() -> None:
    assert page_names_version('<h1 id="w">What&#8217;s new in\nfor Windows 2.1.0</h1>', "2.1.0")
    assert not page_names_version("<p>2.1.0</p>", "2.1.0")
    assert not page_names_version("<h2>Windows 2.1.0.1</h2>", "2.1.0")
    assert not page_names_version("<h2>Windows 12.1.0</h2>", "2.1.0")


def _external(**overrides: Any) -> ExternalProduct:
    values: dict[str, Any] = {
        "key": "demomeet",
        "name": "Demo Meetings",
        "repo": "Community-Access/demo-meetings",
        "tag_prefix": "v",
        "asset_pattern": "Demo-Meetings-{version}-{kind}",
        "checksums": "SHA256SUMS.txt",
        "version": "2.1.0",
        "app_id": "12345678-1234-1234-1234-123456789012",
        "launcher_exe": "Demo Meetings.exe",
        "portable_dir": "Demo Meetings",
        "docs_dir": "docs/site/docs/demo-meetings",
    }
    values.update(overrides)
    return ExternalProduct(**values)


class Tree:
    """A tiny tree with every sign of Demo Meetings 2.1.0, each removable."""

    def __init__(self, root: Path) -> None:
        from nacl import signing

        self.root = root
        self.key = signing.SigningKey.generate()
        self.keys = [bytes(self.key.verify_key)]
        docs = "docs/site/docs/demo-meetings"
        self.write(f"{docs}/USER-GUIDE.html", "<h1>Guide</h1>")
        self.write(f"{docs}/KEYBOARD-REFERENCE.html", "<h1>Keys</h1>")
        self.write(f"{docs}/WHATS-NEW.html", "<h1>What's new in Demo Meetings 2.1.0</h1>")
        self.write(
            "docs/qa/signoffs/demomeet-2.1.0.md",
            "Result: pass\nTester: A Tester\nScreen readers: NVDA\nDate: 2026-12-24\n",
        )
        self.feed()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def feed(self, version: str = "2.1.0", tag: str = "", name: str = "") -> None:
        file = name or f"Demo-Meetings-{version}-setup.exe"
        release = {
            "version": version,
            "tag": tag or f"v{version}",
            "channels": ["stable"],
            "assets": [
                {
                    "kind": "installer",
                    "name": file,
                    "url": f"https://github.com/Community-Access/demo-meetings/releases/download/v{version}/{file}",
                    "size": 10,
                    "sha256": "ab" * 32,
                }
            ],
        }
        data = (
            json.dumps({
                "format": "quillville-release-feed/2",
                "app": "demomeet",
                "app_name": "Demo Meetings",
                "sequence": 1,
                "generated_at": "2026-12-23T00:00:00Z",
                "expires_at": "2027-03-23T00:00:00Z",
                "releases": [release],
            })
            + "\n"
        ).encode("utf-8")
        path = self.root / "docs" / "site" / "updates" / "v2" / "demomeet.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        signature = base64.b64encode(self.key.sign(data).signature).decode("ascii")
        path.with_name("demomeet.json.sig").write_text(f"untrusted comment: t\nsig: {signature}\n")

    def read(self, product: ExternalProduct | None = None):  # noqa: ANN201 - AppSigns
        return read_external_signs(
            product or _external(), root=self.root, feed_keys=self.keys, roster={"demomeet"}
        )


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def test_every_sign_present_lights_an_external_house(tree: Tree) -> None:
    found = tree.read()
    assert found.lit, found.missing
    assert found.version == "2.1.0" and found.published == "2.1.0"


def test_an_external_house_is_dark_without_its_feed(tree: Tree) -> None:
    (tree.root / "docs/site/updates/v2/demomeet.json").unlink()
    found = tree.read()
    assert not found.lit
    assert found.missing[0].startswith("a download on a signed update feed")


def test_a_whats_new_page_for_another_version_is_not_a_welcome_mat(tree: Tree) -> None:
    tree.write(
        "docs/site/docs/demo-meetings/WHATS-NEW.html", "<h1>What's new in Demo Meetings 2.0.0</h1>"
    )
    assert "a What's New page for 2.1.0" in tree.read().missing[0]


def test_the_guest_book_is_the_family_sign_off_sheet(tree: Tree) -> None:
    (tree.root / "docs/qa/signoffs/demomeet-2.1.0.md").unlink()
    assert tree.read().missing == ("a screen-reader sign-off for 2.1.0",)


@pytest.mark.parametrize(
    "feed",
    [
        {"tag": "demo-v2.1.0"},
        {"name": "Demo-Meetings-Setup-2.1.0.exe"},
        {"version": "2.2.0"},
    ],
)
def test_the_house_number_is_its_own_tag_names_and_version(
    tree: Tree, feed: dict[str, str]
) -> None:
    tree.feed(**feed)
    if feed.get("version") == "2.2.0":
        tree.write(
            "docs/qa/signoffs/demomeet-2.2.0.md",
            "Result: pass\nTester: A\nScreen readers: NVDA\nDate: 2026-12-24\n",
        )
    assert any(item.startswith("a version that matches its own") for item in tree.read().missing)


def test_held_keeps_an_external_house_dark(tree: Tree) -> None:
    held = tree.read(_external(wave="held"))
    assert not held.lit and held.reasons == ("held by its owner",)


def test_perspective_meetings_is_dark_until_its_signs_are_real() -> None:
    """2.1.0 lacks its feed, its What's New page for 2.1.0 and its sign-off today."""
    from quill.core.quillville.signs import load_signs

    load_signs.cache_clear()
    entry = load_signs()[KEY]
    assert entry["lit"] is False and entry["version"] == "2.1.0"
    assert entry["missing_signs"]


# -- the feed tools -------------------------------------------------------------------------


def test_the_feed_tools_know_it_but_the_family_builds_do_not() -> None:
    from quill.tools import release_feed as rf

    assert KEY in rf.FEED_APPS and KEY in rf.EXTERNAL_APPS and KEY not in rf.APPS
    assert rf.app(KEY).repo == REPO and rf.app(KEY).external
    assert rf.tag_for(KEY, "2.1.0") == "v2.1.0"
    with pytest.raises(SystemExit):
        rf.tag_for(KEY, "2.1.0+1")
    assert rf.app_for_tag("v2.1.0") == ("quill", "2.1.0")  # the main listing is QUILL's
    assert rf.source_version(KEY) == _meetings().version


def test_checksum_files_are_read_as_sha256sum_writes_them() -> None:
    from quill.tools import release_feed as rf

    text = f"{'A' * 64}  Perspective-Meetings-2.1.0-setup.exe\n{'b' * 64} *x.zip\nnot a line\n"
    assert rf.checksum_digests(text) == {
        "Perspective-Meetings-2.1.0-setup.exe": "a" * 64,
        "x.zip": "b" * 64,
    }
    assert rf.asset_kind("Perspective-Meetings-2.1.0-setup.exe") == "installer"
    assert rf.asset_kind("Perspective-Meetings-2.1.0-portable.zip") == "portable"


class FakeGh:
    """``gh`` for one external release: its view, and the files it downloads."""

    def __init__(self, files: dict[str, bytes], *, sums: str | None = None, draft: bool = False):
        import hashlib

        self.files = files
        self.calls: list[list[str]] = []
        lines = [f"{hashlib.sha256(data).hexdigest()}  {name}" for name, data in files.items()]
        self.sums = "\n".join(lines) + "\n" if sums is None else sums
        self.draft = draft

    def __call__(self, args: list[str]) -> str:
        self.calls.append(list(args))
        if args[:2] == ["release", "view"]:
            names = [*self.files, "SHA256SUMS.txt"]
            return json.dumps({
                "isDraft": self.draft,
                "body": "Notes for 2.1.0",
                "assets": [{"name": name} for name in names],
            })
        if args[:2] == ["release", "download"]:
            folder = Path(args[args.index("--dir") + 1])
            for name, data in self.files.items():
                (folder / name).write_bytes(data)
            (folder / "SHA256SUMS.txt").write_text(self.sums, encoding="utf-8")
            return ""
        raise AssertionError(f"unexpected gh call: {args}")


def _publish(tmp_path: Path, gh: FakeGh, *extra: str, signed: bool = True) -> tuple[int, list[str]]:
    import scripts.publish_release as publish

    lines: list[str] = []
    code = publish.run(
        [
            "--app",
            KEY,
            "--version",
            "2.1.0",
            "--channel",
            "beta",
            "--existing",
            "--no-sign",
            *extra,
        ],
        gh=gh,
        root=tmp_path,
        out=lines.append,
        authenticode=lambda _path: signed,
    )
    return code, lines


_FILES = {
    "Perspective-Meetings-2.1.0-setup.exe": b"setup",
    "Perspective-Meetings-2.1.0-portable.zip": b"portable",
}


def test_its_release_is_listed_from_its_own_repository(tmp_path: Path) -> None:
    from quill.tools import release_feed as rf

    gh = FakeGh(dict(_FILES))
    code, lines = _publish(tmp_path, gh)
    assert code == 0, lines
    feed = rf.load_feed(KEY, tmp_path)
    release = feed.release("2.1.0")
    assert release is not None and release.tag == "v2.1.0"
    assert release.listed_on("beta") and not release.listed_on("stable")
    assert {asset.kind for asset in release.assets} == {"installer", "portable"}
    assert all(
        asset.url.startswith(f"https://github.com/{REPO}/releases/download/v2.1.0/")
        for asset in release.assets
    )
    assert release.notes_url == f"https://github.com/{REPO}/releases/tag/v2.1.0"
    # Nothing is uploaded to, edited on or deleted from its repository.
    assert {tuple(call[:2]) for call in gh.calls} == {("release", "view"), ("release", "download")}
    assert all(REPO in call for call in gh.calls)


def test_a_file_that_does_not_match_its_checksums_is_refused(tmp_path: Path) -> None:
    gh = FakeGh(dict(_FILES), sums=f"{'0' * 64}  Perspective-Meetings-2.1.0-setup.exe\n")
    code, lines = _publish(tmp_path, gh)
    assert code == 1 and any("does not match SHA256SUMS.txt" in line for line in lines)


def test_a_stable_candidate_must_be_signed(tmp_path: Path) -> None:
    code, lines = _publish(tmp_path, FakeGh(dict(_FILES)), signed=False)
    assert code == 1 and any("must be code-signed" in line for line in lines)


@pytest.mark.parametrize(
    "extra",
    [
        ("--build", "1"),
        ("--repo", "Community-Access/quill"),
    ],
)
def test_it_takes_no_build_and_no_other_repository(tmp_path: Path, extra: tuple[str, ...]) -> None:
    code, _lines = _publish(tmp_path, FakeGh(dict(_FILES)), *extra)
    assert code == 2


def test_a_draft_is_never_listed(tmp_path: Path) -> None:
    code, lines = _publish(tmp_path, FakeGh(dict(_FILES), draft=True))
    assert code == 1 and "not a published release" in lines[-1]


def test_its_changelog_is_the_copy_quill_hosts() -> None:
    from quill.tools import release_feed as rf

    assert rf.app(KEY).changelog == "docs/site/docs/perspective-meetings/CHANGELOG.html"
    assert rf.changelog_has(KEY, "2.0.0")


def test_its_installer_must_be_signed_by_the_family_unless_its_feed_names_another() -> None:
    """#5144's install trust covers it: QuillVille checks the signer before running Setup."""
    from quill.core.quillville.signs import FAMILY_PUBLISHER, publisher_for

    assert publisher_for(KEY, {}) == FAMILY_PUBLISHER
    assert publisher_for(KEY, {KEY: {"publisher": "Someone Else"}}) == "Someone Else"
