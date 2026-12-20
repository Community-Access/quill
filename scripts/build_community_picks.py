"""Build the Community Picks catalogue from the curated source + approved issues.

One input path into the catalogue, whatever route an entry took to get there:
``docs/picks-source.json`` for bulk curation, and reviewed revisions of issues labelled
``pick:approved`` for the ones suggested from inside Radio, from the website,
or added by a maintainer on the review page. Both carry the same
machine-readable block, parsed by ``core.pick_suggestion.parse_issue_body``.

Writes two files from one document, so the shipped copy and the served copy can
never disagree:

* ``docs/site/picks/v1/picks.json`` -- served from GitHub Pages, which the
  existing pages workflow deploys because ``docs/**`` changed.
* ``quill/core/data/community_picks.json`` -- the copy bundled in the app, so
  the picker works offline and on first run.

Use the paginated issue snapshot from ``.github/workflows/picks-build.yml``
with ``--issues-json``. Omitting the flag rebuilds from the curated source
alone. Flat lists of bodies have no review history and cannot be used.
If a suggestion is held, check its current content, then remove and reapply
``pick:approved`` only after accepting the revision.

Usage::

    python scripts/build_community_picks.py --check      # validate, write nothing
    python scripts/build_community_picks.py --issues-json approved.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
SOURCE = _ROOT / "docs" / "picks-source.json"
SITE = _ROOT / "docs" / "site" / "picks" / "v1" / "picks.json"
BUNDLED = _ROOT / "quill" / "core" / "data" / "community_picks.json"
SCHEMA = _ROOT / "quill" / "core" / "schemas" / "community_picks.json"

# Preserve editorial redactions without retaining the original personal text.
# A replacement applies only to one reviewed description from one issue.
EDITS = Path(__file__).with_name("community_picks_edits.json")

DEFAULT_COLLECTION_ID = "community"
DEFAULT_COLLECTION_TITLE = "Community suggestions"


def slug(text: str) -> str:
    """A stable, URL-safe id.

    ASCII-folded first: ``str.isalnum()`` is true for "n with tilde", so a
    naive slug of "Podcasts en Español de la ACB" keeps a character that the id
    pattern -- and anything that puts an id in a URL -- will not accept. Caught
    by the schema the first time this ran.
    """
    folded = unicodedata.normalize("NFKD", text)
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    out = "".join(c.lower() if c.isascii() and c.isalnum() else "-" for c in folded)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")[:64].strip("-")


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    return stamp if stamp.tzinfo is not None else None


def reviewed_revision(issue: dict[str, Any]) -> bool:
    """Only a label applied after the last edit covers the body being collected.

    Closing, commenting and other labels change updatedAt. They neither approve
    nor invalidate a suggestion. lastEditedAt is null for an unedited issue.
    A timestamp tie is ambiguous. Remove and reapply pick:approved after review.
    """
    if "last_edited_at" not in issue:
        return False
    history = issue.get("timelineItems")
    events = history.get("nodes") if isinstance(history, dict) else None
    if not isinstance(events, list):
        return False
    for event in reversed(events):
        if not isinstance(event, dict) or not isinstance(event.get("label"), dict):
            return False
        if event["label"].get("name") != "pick:approved":
            continue
        approval = _instant(event.get("createdAt"))
        if event.get("__typename") != "LabeledEvent" or approval is None:
            return False
        if issue["last_edited_at"] is None:
            return True
        edit = _instant(issue["last_edited_at"])
        return edit is not None and edit < approval
    # No proof, including when the approval fell outside the latest 100 events.
    return False


def read_issues(path: Path) -> list[dict[str, Any]]:
    """Require a complete paginated response before replacing either catalogue."""
    pages = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(pages, list) or not pages:
        raise ValueError("Missing Community Picks query response")
    issues: list[dict[str, Any]] = []
    for index, page in enumerate(pages):
        if page.get("errors"):
            raise ValueError("Community Picks query returned errors")
        connection = page["data"]["repository"]["issues"]
        if connection["pageInfo"]["hasNextPage"] is not (index + 1 < len(pages)):
            raise ValueError("Incomplete Community Picks query response")
        issues.extend(connection["nodes"])
    return issues


def _item_from_issue(issue: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    """``(collection title, item)`` from one approved issue, or None to skip."""
    sys.path.insert(0, str(_ROOT))
    from quill.core.pick_suggestion import parse_issue_body

    payload = parse_issue_body(str(issue.get("body") or ""))
    if not payload:
        return None
    title = (payload.get("title") or "").strip()
    url = (payload.get("feed_url") or payload.get("stream_url") or "").strip()
    kind = (payload.get("type") or "").strip()
    if not title or not url or kind not in ("stream", "podcast"):
        return None
    # http allowed: see the "url" definition in the schema for why refusing it
    # would exclude 41% of the stations Radio can already play.
    if not url.lower().startswith(("https://", "http://")):
        return None

    item: dict[str, Any] = {
        # A title with no Latin letters or digits (Japanese, Arabic, ...) slugs
        # to nothing; such an entry gets a stable id from its address instead,
        # so it is accepted and the build does not fail (#4704 Row 31).
        "id": slug(title) or "pick-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:12],
        "type": kind,
        "title": title,
        # The day it was approved, so the picker can say "new since you last
        # looked". Taken from the issue rather than from now(), so a rebuild
        # does not make every entry look new again.
        "added": str(issue.get("closed_at") or issue.get("updated_at") or "")[:10],
    }
    for key in ("description", "language", "homepage"):
        value = (payload.get(key) or "").strip()
        if value:
            item[key] = value
    item["feed_url" if kind == "podcast" else "stream_url"] = url
    if not item["added"]:
        item.pop("added")
    return (payload.get("collection") or "").strip(), item


def build(issues: list[dict[str, Any]]) -> dict[str, Any]:
    """The catalogue, from the curated source plus *issues*."""
    source = json.loads(SOURCE.read_text(encoding="utf-8"))
    collections: list[dict[str, Any]] = [
        {key: value for key, value in collection.items()}
        for collection in source.get("collections", [])
    ]
    by_title = {collection["title"]: collection for collection in collections}
    seen = {
        (item.get("feed_url") or item.get("stream_url") or item.get("node_id") or "").lower()
        for collection in collections
        for item in collection["items"]
    }
    seen_ids = {item["id"] for collection in collections for item in collection["items"]}

    edits = json.loads(EDITS.read_text(encoding="utf-8")) if issues else {}
    for issue in issues:
        if not reviewed_revision(issue):
            print(f"  held #{issue.get('number')}: review again and reapply pick:approved")
            continue
        parsed = _item_from_issue(issue)
        if parsed is None:
            print(f"  skipped #{issue.get('number')}: no readable pick block")
            continue
        wanted, item = parsed
        edit = edits.get(str(issue["number"]))
        if edit and "description" in item:
            digest = hashlib.sha256(item["description"].encode("utf-8")).hexdigest()
            if digest == edit["description_sha256"]:
                item["description"] = edit["published_description"]
        target = (item.get("feed_url") or item.get("stream_url") or "").lower()
        if target in seen:
            print(f"  skipped #{issue.get('number')}: {item['title']} is already listed")
            continue
        # ids are identity; a clash would make two picks look like one.
        base, n = item["id"], 2
        while item["id"] in seen_ids:
            item["id"] = f"{base}-{n}"
            n += 1
        seen.add(target)
        seen_ids.add(item["id"])

        title = wanted or DEFAULT_COLLECTION_TITLE
        collection = by_title.get(title)
        if collection is None:
            collection = {
                "id": slug(title) or DEFAULT_COLLECTION_ID,
                "title": title,
                "description": "Suggested by the community and approved.",
                "items": [],
            }
            collections.append(collection)
            by_title[title] = collection
        collection["items"].append(item)
        print(f"  added #{issue.get('number')}: {item['title']} -> {title}")

    return {
        "format": "quillville-picks",
        "version": 1,
        "updated": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "title": "QuillVille Community Picks",
        "description": "Stations, podcasts and places the community recommends.",
        "collections": collections,
    }


def keep_unchanged_timestamp(document: dict[str, Any], previous: Path) -> dict[str, Any]:
    """Keep the published ``updated`` stamp when nothing else changed.

    Every run stamps the time, so a rebuild with no new pick still differed
    from what was published, and the workflow opened a pull request that
    changed only that line (#1659). The stamp now moves only with the picks.
    """
    try:
        published = json.loads(previous.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return document
    if not isinstance(published, dict) or "updated" not in published:
        return document
    if {**published, "updated": None} == {**document, "updated": None}:
        return {**document, "updated": published["updated"]}
    return document


def validate(document: dict[str, Any]) -> None:
    """Refuse to publish anything the schema does not accept."""
    try:
        import jsonschema
    except ImportError:  # pragma: no cover - CI installs it
        print("jsonschema not installed; skipping schema validation", file=sys.stderr)
        return
    jsonschema.validate(document, json.loads(SCHEMA.read_text(encoding="utf-8")))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--issues-json",
        type=Path,
        help="paginated GraphQL results with label history and last edit",
    )
    parser.add_argument("--check", action="store_true", help="validate and write nothing")
    args = parser.parse_args()

    issues: list[dict[str, Any]] = []
    if args.issues_json:
        issues = read_issues(args.issues_json)
    print(f"building from {SOURCE.name} + {len(issues)} approved issue(s)")

    document = build(issues)
    validate(document)
    total = sum(len(collection["items"]) for collection in document["collections"])
    print(f"{total} picks in {len(document['collections'])} collection(s)")

    if args.check:
        print("--check: nothing written")
        return 0
    document = keep_unchanged_timestamp(document, SITE)
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    for target in (SITE, BUNDLED):
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        print(f"wrote {target.relative_to(_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
