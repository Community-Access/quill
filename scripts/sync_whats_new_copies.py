"""Copy each app's "What's new" page into that app's own docs folder, and keep it there.

``docs/release/whats-new/whats-new-<app>-<version>.md`` is the **source**. It is
the file ``publish_release.py`` and ``promote_release.py`` take with
``--notes-file`` -- the text the update window shows when Check for Updates
offers the build -- and ``tests/unit/docs/test_whats_new_fits.py`` holds it to
that window's size. The site publishes its render too, because the Pages deploy
flattens every ``docs/**/*.html`` into ``/docs/``.

Each standalone app also keeps the page beside its user guide, as
``standalone/<app>/docs/whats-new-<version>.md``, so the folder an app ships
and its Help menu opens has it as well. That copy is byte-for-byte the source
(line endings included) and is rendered to HTML and EPUB by the app's own
``scripts/render_docs.ps1``, like every other document in that folder. A copy
nobody regenerates is a copy that drifts, which is why this script exists and
why ``tests/unit/docs/test_whats_new_copies.py`` runs ``--check``.

QUILL itself has no copy. Its documents already live under ``docs/``, so the
source *is* in QUILL's own docs folder; a second copy anywhere under ``docs/``
would publish a second ``whats-new-quill-<version>.html`` and the site flattens
by bare basename, where two pages of one name means one overwrites the other.
The standalone copies are outside ``docs/`` and never reach that flatten.

Usage::

    python scripts/sync_whats_new_copies.py           # write missing or stale copies
    python scripts/sync_whats_new_copies.py --check   # report drift, write nothing
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = _REPO_ROOT / "docs" / "release" / "whats-new"

_NAME = re.compile(r"^whats-new-(?P<app>[a-z]+)-(?P<version>\d+\.\d+\.\d+)\.md$")
_COPY = re.compile(r"^whats-new-\d+\.\d+\.\d+\.md$")

#: Apps whose page is not copied, with the reason (see the module docstring).
NO_COPY: dict[str, str] = {
    "quill": "QUILL's docs folder is docs/, which already holds the source",
}


def copies(root: Path = _REPO_ROOT) -> list[tuple[Path, Path]]:
    """Every ``(source, copy)`` pair this script maintains."""
    pairs: list[tuple[Path, Path]] = []
    for source in sorted((root / "docs" / "release" / "whats-new").glob("whats-new-*.md")):
        match = _NAME.match(source.name)
        if match is None or match["app"] in NO_COPY:
            continue
        docs = root / "standalone" / match["app"] / "docs"
        pairs.append((source, docs / f"whats-new-{match['version']}.md"))
    return pairs


def problems(root: Path = _REPO_ROOT) -> list[str]:
    """What ``--check`` reports: unknown apps, stale or missing copies, orphans."""
    found: list[str] = []
    wanted: set[Path] = set()
    for source, copy in copies(root):
        rel = copy.relative_to(root).as_posix()
        if not copy.parent.is_dir():
            found.append(f"  no docs folder for {source.name}: {copy.parent.relative_to(root)}")
            continue
        wanted.add(copy)
        if not copy.is_file():
            found.append(f"  missing: {rel}")
        elif copy.read_bytes() != source.read_bytes():
            found.append(f"  stale: {rel}")
        for rendered in (copy.with_suffix(".html"), copy.with_suffix(".epub")):
            if copy.is_file() and not rendered.is_file():
                found.append(
                    f"  not rendered: {rendered.relative_to(root).as_posix()} "
                    f"(run standalone/{copy.parents[1].name}/scripts/render_docs.ps1)"
                )
    for docs in sorted((root / "standalone").glob("*/docs")):
        for stray in sorted(docs.glob("whats-new-*.md")):
            if _COPY.match(stray.name) and stray not in wanted:
                found.append(f"  no source for: {stray.relative_to(root).as_posix()}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report drift; write nothing")
    args = parser.parse_args(argv)

    if not args.check:
        for source, copy in copies():
            if copy.parent.is_dir() and (
                not copy.is_file() or copy.read_bytes() != source.read_bytes()
            ):
                copy.write_bytes(source.read_bytes())
                print(f"  copied {copy.relative_to(_REPO_ROOT).as_posix()} <- {source.name}")

    found = problems()
    for line in found:
        print(line)
    if found:
        print(
            f"{len(found)} What's new copy problem(s). Run:"
            " python scripts/sync_whats_new_copies.py, then render the app's docs.",
            file=sys.stderr,
        )
        return 1
    print("What's new copies are up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
