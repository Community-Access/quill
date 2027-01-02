"""Sync every app's rendered docs onto the published site — one pass, nine apps.

``docs/site/`` is the QuillVille family's web presence, and its ``docs/*.html``
pages are not hand-maintained content: they are **copies** of each app's own
rendered documentation, and copies rot. Radio's were the first to be mechanised
(2026-08-17, ``sync_site_radio_docs.py``) after the site was found offering a
user guide for an app that no longer looked like that.

Radio was the only app that ever got the treatment, and the rest of the family
was worse off than stale — it was **absent**. Cast, Weather, Audio Studio,
Inkwell, the Converter, the Media Player, Beacon and QUILL Lite had no page on
the site at all, which is a documentation gap nobody can report: there is no
wrong page to complain about, only a product a reader cannot find anything
about. This script is the per-app bolt-on replaced by one table.

**What is synced.** Each app's user guide, its PRD, and its current release
notes, wherever those exist as a render. Nothing else: tutorials, changelogs,
architecture notes and planning documents are for people working *on* an app,
and the site is for people using one.

**What is deliberately not synced.** ``radio-pr.html`` (the 1.0 press release) is
a historical announcement rather than living documentation. Nothing is synced for
an app with no rendered docs at all.

**Download links are not this script's business.** The site links to an app's
documentation here and to its release on GitHub elsewhere; a page describing a
download that does not exist yet is worse than no page, so the two are separated
and the release links are added when a release exists.

Exits non-zero if a *declared* source render is missing — a site sync from a tree
that has not rendered is a stale copy with extra steps. ``--check`` reports drift
without writing, for CI.

Usage::

    python scripts/sync_site_docs.py                 # every app
    python scripts/sync_site_docs.py --app radio     # one app
    python scripts/sync_site_docs.py --check         # report drift, write nothing
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SITE_DOCS = _REPO_ROOT / "docs" / "site" / "docs"

#: app key -> (site-page suffix -> the render under ``standalone/<app>/docs``).
#:
#: The site page is named ``<app key>-<suffix>.html``, so Radio's existing three
#: pages keep the names they have and every sibling's follow the same rule
#: rather than each app inventing one. An app whose render does not exist is
#: simply not listed: a declared source that is missing is an error, and a
#: source nobody declared is not.
SYNC_MAP: dict[str, dict[str, str]] = {
    "radio": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        # The 4.0 notes, for Quill Radio 4.0.0 (prepared as 3.1.1, then 3.2.0,
        # never published under either number); the 3.0 notes stay rendered and
        # reachable, they are just no longer the page Help > Release Notes and
        # the site point at.
        "release-notes": "release-notes-4.1.html",
        # The 3.0 announcement. Unlike ``radio-pr.html`` (the 1.0 press release,
        # deliberately left as a historical page) this one is generated from the
        # repo, so it cannot drift from the release it announces.
        "announcement": "announcement-3.0.html",
        # The 4.0 announcement, beside the 3.0 one as Weather's 3.2 sits beside
        # its 3.1: the existing page keeps its name and its links.
        "announcement-4.0": "announcement-4.0.html",
        "announcement-4.1": "announcement-4.1.html",
        # The 41 tutorials and the changelog (2026-09-26): the site carries
        # every 3.0 document, not only the guide and the notes.
        "tutorials": "tutorials.html",
        "changelog": "CHANGELOG.html",
    },
    "cast": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        "release-notes": "release-notes-2.0.html",
        # The 2.0 announcement, which the /cast/ download page links to
        # (2026-12-27), generated from the repo like Radio's and Weather's.
        "announcement": "announcement-2.0.html",
        "announcement-2.1": "announcement-2.1.html",
        # The changelog moved into docs/ beside the other Cast documents and
        # joined the site with 2.0.0 (2026-10-03).
        "changelog": "CHANGELOG.html",
        # The tutorials joined the site on 2026-11-01, as Radio's and QUILL Lite's did.
        "tutorials": "tutorials.html",
    },
    "quillville": {
        # QuillVille 1.0 joined the site on its launch day, 2026-12-24, for the
        # /quillville/ page and the links QuillVille's own Help menu opens.
        "userguide": "userguide.html",
        "key-card": "key-card.html",
        # The plain name is always the newest notes, so its links never move. The
        # 1.1 and 1.0 notes stay rendered and reachable beside it.
        "release-notes": "release-notes-1.2.html",
        "release-notes-1.1": "release-notes-1.1.html",
        "release-notes-1.0": "release-notes-1.0.html",
        "changelog": "CHANGELOG.html",
    },
    "weather": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        # 3.1, the version Help > Release Notes opens (quill/apps/weather.py);
        # the 3.0 notes stay rendered and shipped, as Radio's do.
        "release-notes": "release-notes-3.1.html",
        # The 3.1 announcement, generated from the repo like Radio's.
        "announcement": "announcement-3.1.html",
        # Every 3.0 release (3.0.0 to 3.0.3), which the Weather page's
        # "New in 3.0.x" sections link to by anchor.
        "release-notes-3.0": "release-notes-3.0.html",
        # 3.2.0, which Help > Release Notes now opens (quill/apps/weather.py) and the
        # user guide links to; mapped so a sync rewrites that link to the site page.
        "release-notes-3.2": "release-notes-3.2.html",
        "announcement-3.2": "announcement-3.2.html",
        "tutorials": "tutorials.html",
    },
    "studio": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        "release-notes": "release-notes-2.0.html",
    },
    "inkwell": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        # The 1.0.0 notes, written for its first public release (2026-10-23).
        "release-notes": "release-notes-1.0.html",
        # Every community library and every abbreviation in it (user guide 8a).
        "community-libraries": "inkwell-community-libraries.html",
    },
    "converter": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        "release-notes": "release-notes-2.0.html",
        # The changelog joined the site with the 1.0.0 release (2026-09-27).
        "changelog": "CHANGELOG.html",
        # The 1.0 announcement, generated from the repo like Radio's and QUILL
        # Lite's, so the page a newsletter links to matches the release.
        "announcement": "announcement.html",
        # Every key in one place, like QUILL Scan's (2026-12-09).
        "keyboard-reference": "keyboard-reference.html",
    },
    "player": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        # The 1.0 notes, announcement and changelog, as Cast's and Radio's. The
        # announcement page is reachable only from cards hidden until 1.0 is
        # published (the Player page's release switch, and docs.html).
        "release-notes": "release-notes-1.0.html",
        "announcement": "announcement-1.0.html",
        "changelog": "CHANGELOG.html",
        # Review copies are distinct from the published 1.0 release links.
        "release-notes-1.1": "release-notes-1.1.html",
        "announcement-1.1": "announcement-1.1.html",
        "tutorials-1.1": "tutorials-1.1.html",
    },
    "transcribe": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        "release-notes": "release-notes-1.0.html",
        "changelog": "CHANGELOG.html",
        "tutorials": "tutorials.html",
    },
    "quilllite": {
        "userguide": "userguide.html",
        "prd": "prd.html",
        # The 2.0.0 notes (prepared as 1.2.0 on 2026-10-03).
        "release-notes": "release-notes-2.0.html",
        # The 1.0 announcement and the free-AI guide, both linked from
        # quilllite.html. Generated from the repo like Radio's, so the page a
        # newsletter links to cannot drift from the release it announces.
        "announcement": "announcement.html",
        "ai-guide": "ai-guide.html",
        # All of QUILL Lite's documentation is on the site (asked for
        # 2026-09-25), the tutorials and changelog included: it is the
        # product a newsletter sends people to, and a reader arriving there
        # should find everything rather than a selection.
        "tutorials": "tutorials.html",
        "changelog": "CHANGELOG.html",
    },
    # QUILL GitHub, QUILL Press and QUILL Scan joined the site on 2026-12-04:
    # the family-wide test_site_docs_sync gate had no row for any of them.
    "quillgithub": {
        "userguide": "userguide.html",
        "prd": "prd.html",
        "release-notes": "release-notes-1.0.html",
        "changelog": "CHANGELOG.html",
    },
    "quillpress": {
        "userguide": "userguide.html",
        "prd": "prd.html",
        "release-notes": "release-notes-1.0.html",
        "changelog": "CHANGELOG.html",
    },
    "quillscan": {
        "userguide": "userguide.html",
        # The one-page key card Help > Key Card opens (#2217).
        "key-card": "key-card.html",
        "prd": "prd.html",
        # The 1.3.0 notes (2026-12-26), which the site's Release notes link and
        # the 1.3.0 announcement open; the 1.0 tour stays on the site beside them.
        "release-notes": "release-notes-1.3.html",
        "release-notes-1.0": "release-notes-1.0.html",
        "changelog": "CHANGELOG.html",
        "announcement": "announcement.html",
        "keyboard-reference": "keyboard-reference.html",
        # Review copies for 1.4 remain distinct from the published 1.3 links.
        "release-notes-1.4": "release-notes-1.4.html",
        "announcement-1.4": "announcement-1.4.html",
    },
    "quilltasks": {
        "userguide": "userguide.html",
        "prd": "prd.html",
        "release-notes": "release-notes-development.html",
    },
}

#: Synced pages about versions nobody can download yet. The site must not link to
#: them (owner decision, 2026-12-31). When a version is released, take its pages
#: out of this set and add their cards to ``docs/site/docs.html``; the test
#: fails until both are done.
UNRELEASED_PAGES: frozenset[str] = frozenset({
    "radio-announcement-4.1.html",
    "cast-announcement-2.1.html",
    "player-release-notes-1.1.html",
    "player-announcement-1.1.html",
    "player-tutorials-1.1.html",
    "quillscan-release-notes-1.4.html",
    "quillscan-announcement-1.4.html",
})

#: app key -> the folder under ``standalone/`` holding its docs, where the two
#: names differ. Only here so a rename is one line rather than a search.
_DOC_DIRS: dict[str, str] = {}


def _source(app_key: str, render: str) -> Path:
    folder = _DOC_DIRS.get(app_key, app_key)
    return _REPO_ROOT / "standalone" / folder / "docs" / render


def _page(app_key: str, suffix: str) -> Path:
    return _SITE_DOCS / f"{app_key}-{suffix}.html"


def planned(app_key: str | None = None) -> list[tuple[Path, Path]]:
    """Every ``(site page, source render)`` pair this script maintains."""
    pairs: list[tuple[Path, Path]] = []
    for key, renders in sorted(SYNC_MAP.items()):
        if app_key and key != app_key:
            continue
        for suffix, render in sorted(renders.items()):
            pairs.append((_page(key, suffix), _source(key, render)))
    return pairs


def _planned_with_keys(app_key: str | None = None) -> list[tuple[str, Path, Path]]:
    """``planned`` with each pair's app key, which ``synced_copy`` needs."""
    return [
        (key, _page(key, suffix), _source(key, render))
        for key, renders in sorted(SYNC_MAP.items())
        if not app_key or key == app_key
        for suffix, render in sorted(renders.items())
    ]


#: app key -> the folders of chapter pages beside its user guide. A guide split
#: into chapters (quill/core/user_guide_files.py) links them from its contents
#: page as ``<folder>/<chapter>.html``, so the site publishes them in that same
#: folder under ``docs/`` and those links work unchanged. Each chapter's own link
#: back to the contents (``../userguide.html``) is the one thing rewritten: on
#: the site, ``/docs/userguide.html`` is QUILL's guide, not this app's. QUILL
#: Lite's GitHub Guide had a folder here too until 2026-12-23, when it was
#: removed: QUILL Lite has no GitHub features, so it ships no GitHub Guide.
#: QUILL Tasks' three guide chapters joined on 2026-12-21: its user guide links
#: ``guide/tasks-guide-*.html``, which the site did not publish, so syncing the
#: guide (rather than leaving the old copy) would have broken three site links.
GUIDE_FOLDERS: dict[str, tuple[str, ...]] = {
    "quilllite": ("guide",),
    "quilltasks": ("guide",),
}

#: app key -> links to files that live in the repository but not on the site,
#: rewritten to where a reader can open them. A guide that points a reader at
#: the developer setup notes is right in the repo and a dead link on the site.
_REPO_BLOB = "https://github.com/Community-Access/quill/blob/main/standalone"
REPO_LINKS: dict[str, dict[bytes, str]] = {
    "quilltasks": {
        b'href="../README.md"': f"{_REPO_BLOB}/quilltasks/README.md",
        b'href="../../private-sync/README.md"': f"{_REPO_BLOB}/quilltasks/private-sync/README.md",
    }
}


def _app_of(source: Path) -> str:
    """The app key a render lives under (``standalone/<key>/docs/...``)."""
    return source.relative_to(_REPO_ROOT / "standalone").parts[0]


def guide_pages(app_key: str | None = None) -> list[tuple[Path, Path]]:
    """Every ``(site page, source render)`` pair for the guides' chapter folders."""
    pairs: list[tuple[Path, Path]] = []
    for key, folders in sorted(GUIDE_FOLDERS.items()):
        if app_key and key != app_key:
            continue
        for folder in folders:
            source_dir = _source(key, folder)
            for source in sorted(source_dir.glob("*.html")):
                pairs.append((_SITE_DOCS / folder / source.name, source))
    return pairs


def site_copy(page: Path, source: Path) -> bytes:
    """What the site serves for *source*: a chapter's contents link renamed."""
    data = source.read_bytes()
    key = _app_of(source)
    if page.parent.name in GUIDE_FOLDERS.get(key, ()) and page.parent.parent == _SITE_DOCS:
        renamed = f'href="../{key}-userguide.html'.encode()
        data = data.replace(b'href="../userguide.html', renamed)
    return _repo_links(key, data)


def _repo_links(app_key: str, data: bytes) -> bytes:
    for old, url in REPO_LINKS.get(app_key, {}).items():
        data = data.replace(old, f'href="{url}"'.encode())
    return data


def synced_copy(app_key: str, source: Path) -> bytes:
    """What the site serves for one of *app_key*'s renders: its sibling links renamed.

    An app's documents link each other by bare name (``userguide.html``), which
    is right beside the app. On the site every page sits in one flat ``/docs/``
    folder, where that bare name is some *other* product's guide -- the deploy
    flattens ``docs/**/*.html`` by basename -- so the link resolves, no gate
    notices, and the reader lands in the wrong app (Scan's announcement sent
    "user guide" to Audio Studio's). A link to one of the app's own synced
    renders is renamed to its site page; anything else is left alone.
    """
    data = source.read_bytes()
    for suffix, render in SYNC_MAP[app_key].items():
        for quote in (b'"', b"'"):
            for tail in (quote, b"#"):
                old = b"href=" + quote + render.encode() + tail
                new = b"href=" + quote + f"{app_key}-{suffix}.html".encode() + tail
                data = data.replace(old, new)
    return _repo_links(app_key, data)


def _out_of_date(page: Path) -> str:
    """The ``--check`` line naming *page* and whether it is stale or missing."""
    state = "stale" if page.is_file() else "missing"
    return f"  {state}: {page.relative_to(_REPO_ROOT)}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--app", help="sync only this app key (e.g. radio)")
    parser.add_argument(
        "--check",
        action="store_true",
        help="report pages that are missing or out of date; write nothing",
    )
    args = parser.parse_args(argv)

    if args.app and args.app not in SYNC_MAP:
        known = ", ".join(sorted(SYNC_MAP))
        print(f"Unknown app key {args.app!r}. Known: {known}", file=sys.stderr)
        return 2
    if not _SITE_DOCS.is_dir():
        print(f"Site docs directory not found: {_SITE_DOCS}", file=sys.stderr)
        return 2

    missing_sources: list[str] = []
    stale: list[str] = []
    synced = 0
    for app_key, page, source in _planned_with_keys(args.app):
        if not source.is_file():
            missing_sources.append(
                f"  missing render: {source.relative_to(_REPO_ROOT)} "
                f"(run standalone/{source.parents[1].name}/scripts/render_docs.ps1)"
            )
            continue
        wanted = synced_copy(app_key, source)
        up_to_date = page.is_file() and page.read_bytes() == wanted
        if args.check:
            if not up_to_date:
                stale.append(_out_of_date(page))
            continue
        if up_to_date:
            continue
        page.write_bytes(wanted)
        synced += 1
        print(f"  synced {page.name} <- {source.relative_to(_REPO_ROOT)}")

    for page, source in guide_pages(args.app):
        wanted = site_copy(page, source)
        if page.is_file() and page.read_bytes() == wanted:
            continue
        if args.check:
            stale.append(_out_of_date(page))
            continue
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_bytes(wanted)
        synced += 1
        print(f"  synced {page.relative_to(_SITE_DOCS)} <- {source.relative_to(_REPO_ROOT)}")

    # Printed after both loops: the chapter pages are found by the second one,
    # and a count with no names (finding #2891) gives CI nothing to act on.
    for line in missing_sources:
        print(line)
    for line in stale:
        print(line)

    if missing_sources:
        print(f"Site sync incomplete: {len(missing_sources)} source(s) missing.", file=sys.stderr)
        return 1
    if args.check:
        if stale:
            print(
                f"{len(stale)} site page(s) out of date. Run: python scripts/sync_site_docs.py",
                file=sys.stderr,
            )
            return 1
        print("Site docs are up to date.")
        return 0
    print(f"Site docs synced ({synced} page(s) rewritten).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
