"""Write the published QuillVille catalogue from the release catalogue, the signs and the text.

``quillville-hub.md`` section 4.1: the app list every copy of QuillVille reads is
``docs/site/updates/quillville-catalog-v1.json``, published with the site at
``https://community-access.github.io/quill/updates/quillville-catalog-v1.json``.
It is built from exactly what the built-in catalogue is built from
(:func:`quill.core.quillville.builtin.builtin_catalogue_json`), so the two
agree, plus ``quill/core/quillville/news.json``.

**The signs light the houses** (``qv.md`` "Let the catalogue builder light the
houses"): this script reads every app's signs from the tree
(:func:`quill.core.quillville.signs.read_all_signs` -- its signed feed, What's
New page, user guide, key card, sign-off sheet and installer), writes what it
saw to ``quill/core/quillville/signs.json`` (which ships with every QuillVille,
so its built-in list agrees), and gives each app ``lit`` and, when dark, the
``missing_signs`` a development build lists. Nothing here is typed by hand:
``--check`` fails the build when either file disagrees with the tree.

Signing works as ``scripts/generate_update_feed.py`` does: when
``QUILL_FEED_SIGNING_KEY`` (the base64 seed whose public half is
``quill/core/feed-pub.key``) is set, the catalogue is signed and the signature
checked against the bundled public key before anything is written. Without
the key, a signature already in the file is kept when the content it signed has
not changed, and otherwise the file is written **unsigned** -- which every
copy of QuillVille refuses, falling back to its built-in list. The site deploy
(``.github/workflows/github-pages.yml``) signs it in the protected
``release-feed-signing`` job whenever the committed copy does not verify, and
refuses to publish one that does not.

**Every app's signed release notes** (:mod:`quill.core.quillville.update_notes`):
each row's ``release_notes`` is copied from the app's v2 feed when that feed
verifies against the bundled key, so the release-feeds workflow, which runs
this script after every feed change, keeps them current. They are copied as
**plain text** (:func:`quill.core.text_utils.plain_notes`), and the script
writes nothing when any notes or news text still carries markup
(GATE-PLAINNOTES, :mod:`quill.tools.plain_notes_audit`).

**Every message's page** (:mod:`quill.core.quillville.news_pages`): this
script also writes ``docs/site/news/<id>.html`` for every message in
``news.json``, and ``docs/site/news/index.html``, from the same title, date and
body the apps show -- a message's ``url`` is its page -- and removes a page
whose message has gone. ``--check`` fails when a page differs, is missing or
is left over.

``generated_at`` changes only when the content does, so running this twice
writes the same bytes.

    python scripts/build_quillville_catalog.py                    # write both files
    python scripts/build_quillville_catalog.py --check            # fail on drift
    python scripts/build_quillville_catalog.py --check --require-signed
    python scripts/build_quillville_catalog.py --verify           # exit 1 unless signed
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quill.core.quillville.builtin import builtin_catalogue_json, load_news  # noqa: E402
from quill.core.quillville.news_pages import site_pages  # noqa: E402
from quill.core.quillville.roster import ROSTER_PATH, load_roster, roster_problems  # noqa: E402
from quill.core.quillville.signature import (  # noqa: E402
    SIGNATURE_FIELD,
    sign_catalogue,
    verify_catalogue,
)
from quill.core.quillville.signs import SIGNS_PATH, read_all_signs, signs_payload  # noqa: E402
from quill.core.quillville.update_notes import feed_release_notes  # noqa: E402
from quill.tools.plain_notes_audit import catalogue_problems  # noqa: E402

DEFAULT_OUTPUT = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"
DEFAULT_PAGES = ROOT / "docs" / "site" / "news"
_VOLATILE = ("generated_at", SIGNATURE_FIELD)


def _content(payload: dict[str, Any]) -> dict[str, Any]:
    """What drift is judged on: everything but the stamp and the signature."""
    return {key: value for key, value in payload.items() if key not in _VOLATILE}


def _read(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return raw if isinstance(raw, dict) else None


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def fresh_signs() -> dict[str, Any]:
    """The signs as the tree shows them now: :data:`SIGNS_PATH`'s content."""
    return signs_payload(read_all_signs())


def fresh_catalogue(signs: dict[str, Any] | None = None) -> dict[str, Any]:
    """The catalogue the sources and the signs make now (unsigned, unstamped).

    Each row also carries its app's signed release notes, read from the v2
    feeds that verify against the bundled key
    (:func:`quill.core.quillville.update_notes.feed_release_notes`).
    """
    apps = (signs or fresh_signs())["apps"]
    keys = [str(row["key"]) for row in builtin_catalogue_json(signs=apps)["apps"]]
    return builtin_catalogue_json(signs=apps, release_notes=feed_release_notes(keys, ROOT))


def build(
    existing: dict[str, Any] | None,
    *,
    signing_key: str = "",
    fresh: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], str]:
    """The payload to write, and a note on how it is signed."""
    fresh = fresh if fresh is not None else fresh_catalogue()
    unchanged = existing is not None and _content(existing) == _content(fresh)
    stamp = str(existing.get("generated_at", "")) if unchanged and existing else ""
    payload = {**fresh, "generated_at": stamp or _now()}
    if signing_key:
        payload[SIGNATURE_FIELD] = sign_catalogue(payload, signing_key)
        if not verify_catalogue(payload):
            raise SystemExit(
                "QUILL_FEED_SIGNING_KEY does not match quill/core/feed-pub.key; nothing written."
            )
        return payload, "signed"
    if unchanged and existing is not None and verify_catalogue(existing):
        payload[SIGNATURE_FIELD] = existing[SIGNATURE_FIELD]
        return payload, "kept the existing signature"
    return payload, "UNSIGNED (set QUILL_FEED_SIGNING_KEY): every QuillVille will refuse it"


def stale_pages(folder: Path, pages: dict[str, str]) -> list[str]:
    """The pages in *folder* that differ from *pages*, are missing, or are left over."""
    stale = []
    for name, text in sorted(pages.items()):
        path = folder / name
        try:
            current = path.read_text(encoding="utf-8")
        except OSError:
            current = None
        if current != text:
            stale.append(str(path))
    if folder.is_dir():
        stale += [str(path) for path in sorted(folder.glob("*.html")) if path.name not in pages]
    return stale


def write_pages(folder: Path, pages: dict[str, str]) -> None:
    """Write *pages* into *folder*, and remove a page whose message has gone."""
    folder.mkdir(parents=True, exist_ok=True)
    for path in folder.glob("*.html"):
        if path.name not in pages:
            path.unlink()
    for name, text in pages.items():
        with (folder / name).open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)


def _render(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _render_signs(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--signs-output", type=Path, default=SIGNS_PATH)
    parser.add_argument("--pages-output", type=Path, default=DEFAULT_PAGES)
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 when the published file or the signs file differs from the tree",
    )
    parser.add_argument(
        "--require-signed",
        action="store_true",
        help="with --check: also exit 1 unless the published file's signature verifies",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="exit 0 when the published file's signature verifies, 1 when it does not",
    )
    args = parser.parse_args(argv)
    output: Path = args.output
    signs_output: Path = args.signs_output
    existing = _read(output)
    if args.verify:
        signed = existing is not None and verify_catalogue(existing)
        print(f"{output} is {'signed' if signed else 'NOT signed'}.")
        return 0 if signed else 1
    problems = roster_problems(load_roster())
    if problems:
        print(f"{ROSTER_PATH.name}: {'; '.join(problems)}.", file=sys.stderr)
        return 1
    signs = fresh_signs()
    fresh = fresh_catalogue(signs)
    pages_output: Path = args.pages_output
    pages = site_pages(load_news())
    if args.check:
        stale: list[str] = stale_pages(pages_output, pages)
        if _read(signs_output) != json.loads(_render_signs(signs)):
            stale.append(str(signs_output))
        if existing is None or _content(existing) != _content(fresh):
            stale.append(str(output))
        if stale:
            print(
                f"{' and '.join(stale)} out of date. "
                "Run: python scripts/build_quillville_catalog.py",
                file=sys.stderr,
            )
            return 1
        signed = existing is not None and verify_catalogue(existing)
        if args.require_signed and not signed:
            print(
                f"{output} is current but NOT signed; QuillVille would refuse it.", file=sys.stderr
            )
            return 1
        print(f"{output} is current ({'signed' if signed else 'unsigned'}).")
        return 0
    markup = catalogue_problems(fresh)
    if markup:
        # GATE-PLAINNOTES: every box that shows these is plain text.
        for line in markup:
            print(f"Markup in published text: {line}", file=sys.stderr)
        print(f"{output}: published notes must be plain text; nothing written.", file=sys.stderr)
        return 1
    payload, how = build(
        existing,
        signing_key=os.environ.get("QUILL_FEED_SIGNING_KEY", "").strip(),
        fresh=fresh,
    )
    signs_output.parent.mkdir(parents=True, exist_ok=True)
    with signs_output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(_render_signs(signs))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(_render(payload))
    write_pages(pages_output, pages)
    lit = sorted(key for key, entry in signs["apps"].items() if entry["lit"])
    print(
        f"Wrote {output} ({len(payload['apps'])} apps, {len(payload['news'])} news; {how}) "
        f"and {len(pages)} pages in {pages_output}. "
        f"Lit: {', '.join(lit) or 'none'}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
