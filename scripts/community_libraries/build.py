"""Build Inkwell's community libraries from the pack data beside this script.

Writes, from the ``PACKS`` lists in the ``p_*.py`` modules (in ``ORDER``):

- ``docs/site/libraries/<id>.inkwell-library.json`` for each pack,
- ``docs/site/libraries/index.json``, the list Inkwell's Community Libraries
  reads (``quill.core.expansion.libraries.community.parse_community``), and
- ``standalone/inkwell/docs/inkwell-community-libraries.md``, the user
  reference (render its HTML and EPUB with
  ``standalone/inkwell/scripts/render_docs.ps1`` afterwards).

The site's community libraries page (``docs/site/inkwell/packs/``) is made
from the same packs: run ``python scripts/build_inkwell_packs_page.py`` after
this, or ``tests/unit/docs/test_inkwell_packs_page.py`` fails.

It never signs. A file it rewrites loses its ``.sig`` (which would no longer
verify), and the release-feeds workflow signs it again with the feed key
(``scripts/sign_community_libraries.py``; it signs any unsigned file, or every
file when run with ``sign_libraries``). Until then Inkwell refuses that file.

Usage::

    python scripts/community_libraries/build.py           # write the files
    python scripts/community_libraries/build.py --check   # exit 1 on any drift

Versioning: raise a pack's ``version`` for every published change (1.0.1 for a
correction, 1.1.0 for added entries, 2.0.0 only when triggers are renamed or
removed). Inkwell takes an update only when the version is newer.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from framework import ROOT, Pack, validate  # noqa: E402
from userdoc import render_user_doc  # noqa: E402

ORDER = (
    "p_symbols",
    "p_support",
    "p_a11y",
    "p_web",
    "p_work",
    "p_specialist",
    "p_lang",
    "p_hobby",
)
SITE = "https://community-access.github.io/quill/libraries/"
LIBRARIES = ROOT / "docs" / "site" / "libraries"
INDEX = LIBRARIES / "index.json"
USER_DOC = ROOT / "standalone" / "inkwell" / "docs" / "inkwell-community-libraries.md"
SUFFIX = ".inkwell-library.json"


def all_packs() -> list[Pack]:
    packs: list[Pack] = []
    for name in ORDER:
        packs.extend(importlib.import_module(name).PACKS)
    return packs


def index_bytes(packs: list[Pack]) -> bytes:
    rows = [
        {
            "name": p.name,
            "description": p.description,
            "address": SITE + p.file_name,
            "version": p.version,
        }
        for p in packs
    ]
    return (json.dumps({"libraries": rows}, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def outputs(packs: list[Pack]) -> dict[Path, bytes]:
    """Every generated file and its exact bytes."""
    files = {LIBRARIES / p.file_name: p.library_bytes() for p in packs}
    files[INDEX] = index_bytes(packs)
    files[USER_DOC] = render_user_doc(packs).encode("utf-8")
    return files


def stale(files: dict[Path, bytes]) -> list[Path]:
    """Library files (and their signatures) no pack produces any more."""
    if not LIBRARIES.is_dir():
        return []
    wanted = {p.name for p in files}
    return sorted(
        f
        for f in LIBRARIES.iterdir()
        if f.name.endswith((SUFFIX, SUFFIX + ".sig")) and f.name.removesuffix(".sig") not in wanted
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 on drift")
    args = parser.parse_args(argv)
    packs = all_packs()
    problems = validate(packs)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    files = outputs(packs)
    extra = stale(files)
    if args.check:
        drift = [p for p, data in files.items() if not p.is_file() or p.read_bytes() != data]
        for path in drift + extra:
            print(f"out of date: {path.relative_to(ROOT).as_posix()}", file=sys.stderr)
        if drift or extra:
            print("Run python scripts/community_libraries/build.py.", file=sys.stderr)
            return 1
        print(f"{len(packs)} libraries are up to date.")
        return 0
    LIBRARIES.mkdir(parents=True, exist_ok=True)
    for path, data in files.items():
        if not path.is_file() or path.read_bytes() != data:
            path.write_bytes(data)
            print(f"wrote {path.relative_to(ROOT).as_posix()}")
            # Its old signature no longer verifies: drop it, so the file reads as
            # unsigned (and the release-feeds workflow signs it) rather than wrong.
            path.with_name(path.name + ".sig").unlink(missing_ok=True)
    for path in extra:
        path.unlink()
        print(f"removed {path.relative_to(ROOT).as_posix()}")
    total = sum(len(p.entries()) for p in packs)
    print(f"{len(packs)} libraries, {total} abbreviations.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
