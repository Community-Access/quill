"""GATE-PLAINNOTES: published notes and news are plain text, never Markdown.

Every box the family shows release notes, update notes or news in is a plain
``TextCtrl`` or message box, and a screen reader reads what is in it: ``##``
is "number sign number sign", ``**`` is "star star", a setext underline is
"dash dash dash". The notes are written in Markdown, so the publishers convert
them with the family's one converter
(:func:`quill.core.text_utils.plain_notes`) before anything is signed, and this
gate refuses what is still marked up (``docs/release/RELEASE.md``,
"Published notes are plain text"):

* the QuillVille catalogue (``docs/site/updates/quillville-catalog-v1.json``):
  every app's ``release_notes``, its summary and description, and every news
  item's title, summary and body;
* every signed v2 feed (``docs/site/updates/v2/<app>.json``): every build's
  ``notes_summary``, which each app's Check for Updates shows;
* the authored sources the catalogue is built from: ``news.json`` and
  ``app_descriptions.json`` beside :mod:`quill.core.quillville.builtin`.

What counts as markup is :func:`quill.core.text_utils.markdown_markers`:
``#`` headings, setext underlines, ``**``, ``*emphasis*``, backticks, ``](``,
``*``/``+`` list markers, HTML tags, ``\\r`` and U+FFFD.

The catalogue builder (``scripts/build_quillville_catalog.py``) and the feed
writer (:func:`quill.tools.release_feed.write_feed`) run the same checks on what
they are about to write, and refuse to write it.

A feed signed before this rule, and not yet re-signed, is named in
:data:`PENDING_RESIGN`: its findings are ``Warning:`` lines rather than
failures until the release-feeds workflow's ``refresh_all`` re-signs it, which
converts its notes (:func:`quill.core.updater.feed_publish.refresh`). The set
may only shrink; an entry whose feed is already clean is reported so it can go.

    python -m quill.tools.plain_notes_audit
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.text_utils import markdown_markers

if TYPE_CHECKING:
    from quill.core.updater.feed import ReleaseFeed

_ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = _ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"
FEEDS = _ROOT / "docs" / "site" / "updates" / "v2"
NEWS = _ROOT / "quill" / "core" / "quillville" / "news.json"
DESCRIPTIONS = _ROOT / "quill" / "core" / "quillville" / "app_descriptions.json"

#: Feeds signed before 2026-12-26 whose notes still carry Markdown, awaiting
#: the release-feeds workflow's refresh_all. May only shrink.
PENDING_RESIGN: frozenset[str] = frozenset({
    "perspectivemeetings",
    "quill",
    "quilllite",
    "quillscan",
    "quillville",
    "radio",
    "weather",
})

__all__ = [
    "PENDING_RESIGN",
    "audit",
    "catalogue_problems",
    "feed_problems",
    "main",
    "news_problems",
    "require_plain_feed",
    "text_problems",
]


def text_problems(where: str, text: object) -> list[str]:
    """One line per kind of markup in *text*, each naming *where* it is."""
    if not isinstance(text, str) or not text:
        return []
    return [f"{where}: {marker}" for marker in markdown_markers(text)]


def news_problems(items: Iterable[Mapping[str, Any]], where: str = "news") -> list[str]:
    """Every news item's title, summary and body."""
    found: list[str] = []
    for item in items:
        ident = str(item.get("id", "?"))
        for field in ("title", "summary", "body"):
            found += text_problems(f"{where} {ident} {field}", item.get(field))
    return found


def catalogue_problems(payload: Mapping[str, Any], where: str = "catalogue") -> list[str]:
    """The catalogue's notes, descriptions and news."""
    found: list[str] = []
    for row in payload.get("apps", []) or []:
        key = str(row.get("key", "?"))
        for field in ("summary", "description"):
            found += text_problems(f"{where} {key} {field}", row.get(field))
        for note in row.get("release_notes", []) or []:
            version = str(note.get("version", "?"))
            found += text_problems(f"{where} {key} {version} notes", note.get("notes"))
    found += news_problems(payload.get("news", []) or [], f"{where} news")
    return found


def feed_problems(payload: Mapping[str, Any], where: str = "") -> list[str]:
    """Every build's ``notes_summary`` in one v2 feed (its JSON shape)."""
    app = str(payload.get("app", "?"))
    label = where or f"v2/{app}.json"
    found: list[str] = []
    for release in payload.get("releases", []) or []:
        version = str(release.get("version", "?"))
        found += text_problems(f"{label} {version} notes_summary", release.get("notes_summary"))
    return found


def require_plain_feed(feed: ReleaseFeed) -> ReleaseFeed:
    """*feed* with plain-text notes; raises ``SystemExit`` if any markup survives.

    What :func:`quill.tools.release_feed.write_feed` calls before it writes or
    signs anything: the notes are converted
    (:func:`~quill.core.updater.feed_publish.plain_releases`) and then checked.
    """
    from quill.core.updater.feed_publish import plain_releases

    feed = plain_releases(feed)
    markup = feed_problems(json.loads(feed.to_bytes()))
    if markup:
        raise SystemExit(
            f"{feed.app}: published notes must be plain text; nothing written. " + "; ".join(markup)
        )
    return feed


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def audit(root: Path = _ROOT) -> tuple[list[str], list[str]]:
    """``(problems, warnings)`` over the committed files under *root*."""
    problems: list[str] = []
    warnings: list[str] = []
    catalogue = root / CATALOGUE.relative_to(_ROOT)
    if catalogue.is_file():
        problems += catalogue_problems(_load(catalogue))
    news = root / NEWS.relative_to(_ROOT)
    if news.is_file():
        problems += news_problems(_load(news).get("news", []), "news.json")
    descriptions = root / DESCRIPTIONS.relative_to(_ROOT)
    if descriptions.is_file():
        for key, row in (_load(descriptions).get("apps") or {}).items():
            for field in ("summary", "description"):
                problems += text_problems(f"app_descriptions.json {key} {field}", row.get(field))
    feeds = root / FEEDS.relative_to(_ROOT)
    for path in sorted(feeds.glob("*.json")) if feeds.is_dir() else []:
        if path.name == "index.json":
            continue
        found = feed_problems(_load(path))
        if path.stem in PENDING_RESIGN:
            if found:
                warnings.append(
                    f"v2/{path.name}: {len(found)} note(s) still carry markup; signed before "
                    "the plain-text rule, they are converted when release-feeds.yml runs "
                    "refresh_all"
                )
            else:
                warnings.append(
                    f"v2/{path.name} is plain now: remove {path.stem!r} from PENDING_RESIGN"
                )
        else:
            problems += found
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    del argv
    problems, warnings = audit()
    for line in warnings:
        print(f"Warning: {line}")
    if problems:
        for line in problems:
            print(f"Markup in published text: {line}")
        print(
            f"{len(problems)} problem(s). Published notes and news are plain text: convert "
            "them with quill.core.text_utils.plain_notes (docs/release/RELEASE.md).",
            file=sys.stderr,
        )
        return 1
    print("Published notes and news are plain text.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
