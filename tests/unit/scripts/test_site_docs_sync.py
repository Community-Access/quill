"""The site's per-app pages are copies, so they are checked rather than trusted.

``docs/site/docs/*.html`` mirrors each app's own rendered documentation. Copies
rot, and a rotted copy is invisible: the page loads, it reads as documentation,
and it describes an app that no longer looks like that. Radio's pages were found
in exactly that state in 2026-08, predating Radio 3.0 entirely.

Two failures this file catches, and only one of them is staleness:

* **A declared render that does not exist.** A typo in the map is a page that is
  never written and never noticed, because there is nothing to compare it to.
* **An app with no pages at all.** Eight of the nine siblings were in that state
  until 2026-09-10 -- not stale, absent, which nobody can report: there is no
  wrong page to complain about.

Whether the copies are *current* is a build step, not a test: it depends on the
renders having been run, which a checkout does not guarantee. Run
``python scripts/sync_site_docs.py --check`` for that.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_sync_module():
    """Import ``scripts/sync_site_docs.py``, which is not an installed package."""
    path = _REPO_ROOT / "scripts" / "sync_site_docs.py"
    spec = importlib.util.spec_from_file_location("sync_site_docs", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["sync_site_docs"] = module
    spec.loader.exec_module(module)
    return module


sync = _load_sync_module()


def test_every_declared_render_exists() -> None:
    """A typo in the map is a page nothing ever writes and nobody ever misses."""
    missing = [
        str(source.relative_to(_REPO_ROOT))
        for _page, source in sync.planned()
        if not source.is_file()
    ]
    assert missing == [], "declared renders that do not exist: " + ", ".join(missing)


def test_every_app_that_ships_docs_is_on_the_site() -> None:
    """The gap that had no symptom: eight siblings with no site page at all."""
    shipping = {
        folder.parent.name
        for folder in (_REPO_ROOT / "standalone").glob("*/docs")
        if (folder / "userguide.html").is_file()
    }
    # radio-mac and social are not shipped products with their own site presence.
    # Named rather than inferred, so adding an app to the family fails this test
    # until somebody decides whether it belongs on the site.
    # quillville is held (release_catalog wave "held"): no public page for an
    # app nobody can download yet. Take it out of this set when it ships.
    # Capture has repo-local guide editions but no published release yet; it is
    # listed in QuillVille only for development builds until it ships.
    from quill.core.quillville.signs import is_lit
    from quill.core.release_catalog import BY_KEY

    capture = BY_KEY["capture"]
    exempt = {"radio-mac", "social", "quillville"}
    if capture.wave == "held" and not is_lit("capture"):
        exempt.add("capture")
    # QuillBeacon has a user guide (2026-12-14) but no public release yet, so no
    # site page either; the day it is released this fails until it gets a row.
    if not is_lit("beacon"):
        exempt.add("beacon")
    absent = sorted(shipping - set(sync.SYNC_MAP) - exempt)
    assert absent == [], "apps that ship a user guide and have no site page: " + ", ".join(absent)


def test_every_app_offers_at_least_its_user_guide() -> None:
    for app_key, renders in sync.SYNC_MAP.items():
        assert "userguide" in renders, app_key


def test_no_two_apps_write_the_same_site_page() -> None:
    pages = [page for page, _source in sync.planned()]
    assert len(set(pages)) == len(pages)


def test_the_site_pages_are_present_in_the_tree() -> None:
    """They are committed, not generated at publish time: the site is static."""
    missing = [
        str(page.relative_to(_REPO_ROOT)) for page, _source in sync.planned() if not page.is_file()
    ]
    assert missing == [], "site pages not in the tree: " + ", ".join(missing)


def test_the_index_links_to_every_page_that_was_synced() -> None:
    """A page nothing links to is a page nobody finds."""
    index = (_REPO_ROOT / "docs" / "site" / "docs.html").read_text(encoding="utf-8")
    unlinked = [
        page.name
        for page, _source in sync.planned()
        if page.name not in sync.UNRELEASED_PAGES and f'href="/docs/{page.name}"' not in index
    ]
    assert unlinked == [], "synced but not linked from docs.html: " + ", ".join(unlinked)


def test_no_site_page_links_to_an_unreleased_version() -> None:
    """Pages about a version nobody can download yet are not linked. Only those
    pages themselves may link to each other."""
    synced = {page.name for page, _source in sync.planned()}
    assert synced >= sync.UNRELEASED_PAGES, "UNRELEASED_PAGES names a page that is not synced"
    site = _REPO_ROOT / "docs" / "site"
    linking = []
    for page in sorted(site.rglob("*.html")):
        if page.name in sync.UNRELEASED_PAGES:
            continue
        text = page.read_text(encoding="utf-8")
        linking += [
            f"{page.relative_to(site)} -> {name}"
            for name in sorted(sync.UNRELEASED_PAGES)
            if re.search(rf"""href=["'][^"']*{re.escape(name)}""", text)
        ]
    assert linking == [], "links to unreleased versions: " + ", ".join(linking)


def test_an_unknown_app_key_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert sync.main(["--app", "nonesuch"]) == 2
    assert "Unknown app key" in capsys.readouterr().err


def test_the_radio_only_entry_point_still_works() -> None:
    """Radio's build_release.ps1 calls it by name; a rename must not reach it."""
    assert (_REPO_ROOT / "scripts" / "sync_site_radio_docs.py").is_file()
    assert sync.main(["--app", "radio", "--check"]) == 0


def test_every_guide_chapter_is_on_the_site() -> None:
    """A guide split into chapters links them from its contents page; a chapter
    the site lacks is a link on the site that goes nowhere."""
    pairs = sync.guide_pages()
    assert pairs, "no chapter pages planned; GUIDE_FOLDERS points at nothing"
    missing = [str(page.relative_to(_REPO_ROOT)) for page, _source in pairs if not page.is_file()]
    assert missing == [], "chapter pages not on the site: " + ", ".join(missing)
    for page, source in pairs:
        assert b'href="../userguide.html' not in sync.site_copy(page, source), page.name


def _fake_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A throwaway repo with one app and one guide folder, whose site pages are
    current, stale and missing -- one of each, for both kinds of page."""
    repo = tmp_path / "repo"
    docs = repo / "standalone" / "demo" / "docs"
    (docs / "guide").mkdir(parents=True)
    (docs / "userguide.html").write_bytes(b"guide v2")
    (docs / "prd.html").write_bytes(b"prd v1")
    (docs / "changelog.html").write_bytes(b"changelog v1")
    (docs / "guide" / "current.html").write_bytes(b"chapter current")
    (docs / "guide" / "stale.html").write_bytes(b"chapter v2")
    (docs / "guide" / "missing.html").write_bytes(b"chapter new")

    site = repo / "docs" / "site" / "docs"
    (site / "guide").mkdir(parents=True)
    (site / "demo-prd.html").write_bytes(b"prd v1")  # current
    (site / "demo-userguide.html").write_bytes(b"guide v1")  # stale
    # demo-changelog.html is missing
    (site / "guide" / "current.html").write_bytes(b"chapter current")
    (site / "guide" / "stale.html").write_bytes(b"chapter v1")
    # guide/missing.html is missing

    monkeypatch.setattr(sync, "_REPO_ROOT", repo)
    monkeypatch.setattr(sync, "_SITE_DOCS", site)
    monkeypatch.setattr(
        sync,
        "SYNC_MAP",
        {"demo": {"userguide": "userguide.html", "prd": "prd.html", "changelog": "changelog.html"}},
    )
    monkeypatch.setattr(sync, "GUIDE_FOLDERS", {"demo": ("guide",)})
    return repo


def _snapshot(root: Path) -> dict[str, tuple[int, bytes] | None]:
    """Every path under *root*: a file's mtime and bytes, a folder as None."""
    return {
        str(path.relative_to(root)): (
            (path.stat().st_mtime_ns, path.read_bytes()) if path.is_file() else None
        )
        for path in sorted(root.rglob("*"))
    }


def test_check_names_every_stale_or_missing_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Finding #2891: --check counted out-of-date guide chapters but never named
    them, so CI said "N site page(s) out of date" with nothing to act on."""
    _fake_tree(tmp_path, monkeypatch)
    assert sync.main(["--check"]) == 1
    captured = capsys.readouterr()
    lines = {line.strip() for line in (captured.out + captured.err).splitlines()}
    expected = {
        str(Path("docs/site/docs/demo-userguide.html")): "stale",
        str(Path("docs/site/docs/demo-changelog.html")): "missing",
        str(Path("docs/site/docs/guide/stale.html")): "stale",
        str(Path("docs/site/docs/guide/missing.html")): "missing",
    }
    for path, state in expected.items():
        assert f"{state}: {path}" in lines, f"{path} not reported as {state}: {sorted(lines)}"
    reported = [line for line in lines if line.startswith(("stale: ", "missing: "))]
    assert len(reported) == len(expected), reported
    assert "4 site page(s) out of date" in captured.err


def test_check_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _fake_tree(tmp_path, monkeypatch)
    before = _snapshot(repo)
    assert sync.main(["--check"]) == 1
    assert _snapshot(repo) == before


def test_sync_then_check_is_clean(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_tree(tmp_path, monkeypatch)
    assert sync.main([]) == 0
    assert sync.main(["--check"]) == 0


def test_a_link_to_a_sibling_doc_becomes_its_site_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """On the site every page shares one flat /docs/ folder, so Scan's
    announcement linking ``userguide.html`` sent readers to another app's
    guide. A link to one of the app's own synced renders is renamed; any
    other link is left alone."""
    source = tmp_path / "announcement.html"
    source.write_text(
        '<a href="userguide.html">guide</a> <a href="userguide.html#keys">keys</a> '
        '<a href="CHANGELOG.html">log</a> <a href="https://example.org/userguide.html">x</a> '
        '<a href="other.html">other</a>',
        encoding="utf-8",
    )
    monkeypatch.setitem(
        sync.SYNC_MAP, "demo", {"userguide": "userguide.html", "changelog": "CHANGELOG.html"}
    )
    out = sync.synced_copy("demo", source).decode("utf-8")
    assert 'href="demo-userguide.html"' in out
    assert 'href="demo-userguide.html#keys"' in out
    assert 'href="demo-changelog.html"' in out
    assert 'href="https://example.org/userguide.html"' in out
    assert 'href="other.html"' in out


def test_the_tasks_guide_publishes_the_chapters_it_links() -> None:
    """The guide's contents page links three chapters; a copy without them is dead links."""
    pages = {page.name: source for page, source in sync.guide_pages("quilltasks")}
    linked = {
        name
        for name in (_REPO_ROOT / "standalone/quilltasks/docs/userguide.html")
        .read_text(encoding="utf-8")
        .split('"')
        if name.startswith("guide/tasks-guide-")
    }
    assert linked, "the user guide no longer links chapters; drop this gate's premise"
    assert {Path(name).name for name in linked} <= set(pages)


def test_site_copies_point_repo_only_files_at_github_and_chapters_at_their_own_guide() -> None:
    chapter = next(
        (page, source) for page, source in sync.guide_pages("quilltasks") if "03-" in page.name
    )
    data = sync.site_copy(*chapter).decode("utf-8")
    assert 'href="../quilltasks-userguide.html' in data  # not QUILL's /docs/userguide.html
    assert "README.md" not in data
    guide = sync.synced_copy("quilltasks", sync._source("quilltasks", "userguide.html")).decode()
    assert 'href="../README.md"' not in guide
    assert 'href="quilltasks-release-notes.html' in guide  # the page's own sibling, renamed
    # The guides stopped linking the developer READMEs on 2026-12-23 (user
    # guides carry no developer material), so the repo-link rewrite is proven
    # on a synthetic page: a link that only resolves in the repository must
    # still reach GitHub rather than 404 on the site.
    rewritten = sync._repo_links(
        "quilltasks", b'<a href="../README.md">x</a><a href="../../private-sync/README.md">y</a>'
    ).decode()
    assert "../README.md" not in rewritten and "../../private-sync/README.md" not in rewritten
    assert "blob/main/standalone/quilltasks/README.md" in rewritten
    assert "blob/main/standalone/quilltasks/private-sync/README.md" in rewritten
