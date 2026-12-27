"""Build the audiobook collections Quill Cast and Quill Radio offer in one step.

Each collection is an OPML 2.0 file of LibriVox books. Every LibriVox book has
its own podcast feed (``https://librivox.org/rss/<id>``) with one episode per
chapter, so a collection is simply a list of podcasts -- and the apps already
know how to subscribe to a list of podcasts without making duplicates.

Writes, into ``docs/site/collections/audiobooks/`` (served at
https://quillforall.org/collections/audiobooks/ by the pages workflow):

* one ``<id>.opml`` per collection, and
* ``index.json``, naming each collection's title, one-sentence description,
  book count, file name and the date it was built.

**What the sources really offer** (checked live on 2026-12-26):

* The LibriVox API (``/api/feed/audiobooks``) filters by ``genre`` -- one
  genre name, matched exactly, so a child genre is not in its parent -- and
  pages with ``limit`` and ``offset``. Without ``extended=1`` it serves at
  most 500 records a page; past the end it answers HTTP 404. It lists only
  catalogued (finished) projects. It has **no popularity** field and no sort.
* Popularity therefore comes from the Internet Archive, which hosts every
  LibriVox recording in its ``librivoxaudio`` collection and publishes a
  download count for each item (the scrape API). A book's archive item is
  named in its LibriVox record (``url_zip_file``), which joins the two.

So each collection is: the books in its LibriVox genres (or the whole
catalogue, for Most Popular), English only, with a length and an archive
item (that is, finished), one copy of each title, ranked by downloads.

Polite by construction: one request at a time, a pause between requests, and
a generic User-Agent that names the tool and nothing about who runs it.

Usage::

    python scripts/build_audiobook_collections.py
    python scripts/build_audiobook_collections.py --delay 2 --out some/folder
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from email.utils import format_datetime
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from quill.core.media import librivox  # noqa: E402
from quill.core.media.librivox import LibriVoxBook  # noqa: E402
from quill.core.net import verified_ssl_context  # noqa: E402

OUT = _ROOT / "docs" / "site" / "collections" / "audiobooks"
INDEX_NAME = "index.json"
INDEX_VERSION = 1

#: Generic on purpose: the tool and where its output lives, nothing personal.
USER_AGENT = "audiobook-collection-builder/1.0 (+https://quillforall.org/collections/)"
DEFAULT_DELAY_SECONDS = 1.5
_TIMEOUT_SECONDS = 60
_PAGE = 500
_ARCHIVE_SCRAPE = "https://archive.org/services/search/v1/scrape"
_FEED_BASE = "https://librivox.org/rss/"

Fetch = Callable[[str], bytes]


@dataclass(frozen=True, slots=True)
class CollectionSpec:
    """One collection: what it is called, says, and draws from."""

    collection_id: str
    title: str
    description: str
    #: LibriVox genre names, matched exactly. Empty means the whole catalogue.
    genres: tuple[str, ...]
    size: int

    @property
    def file_name(self) -> str:
        return f"{self.collection_id}.opml"


COLLECTIONS: tuple[CollectionSpec, ...] = (
    CollectionSpec(
        "most-popular",
        "Most Popular",
        "The LibriVox books people download most, from Alice in Wonderland to Sherlock Holmes.",
        (),
        100,
    ),
    CollectionSpec(
        "childrens-classics",
        "Children's Classics",
        "Much-loved stories for young listeners and the grown-ups who read to them.",
        ("Children's Fiction",),
        50,
    ),
    CollectionSpec(
        "mystery-and-detective",
        "Mystery and Detective",
        "Detectives, locked rooms and crimes to solve, led by Sherlock Holmes.",
        ("Detective Fiction", "Crime & Mystery Fiction"),
        50,
    ),
    CollectionSpec(
        "science-fiction",
        "Science Fiction",
        "Early science fiction: time machines, other worlds and the future as people once saw it.",
        ("Science Fiction",),
        50,
    ),
    CollectionSpec(
        "adventure",
        "Adventure",
        "Pirates, explorers, castaways and journeys to the ends of the earth.",
        ("Action & Adventure Fiction",),
        50,
    ),
    CollectionSpec(
        "poetry-and-short-stories",
        "Poetry and Short Stories",
        "Poems and short stories, good for a few minutes at a time.",
        ("Poetry", "Short Stories"),
        50,
    ),
)


# -- network ------------------------------------------------------------------


class PoliteFetcher:
    """One request at a time, with a pause before every request but the first."""

    def __init__(self, delay: float = DEFAULT_DELAY_SECONDS) -> None:
        self.delay = max(0.0, delay)
        self.requests = 0
        self._last = 0.0

    def __call__(self, url: str) -> bytes:
        wait = self._last + self.delay - time.monotonic()
        if self.requests and wait > 0:
            time.sleep(wait)
        self.requests += 1
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(
                request, timeout=_TIMEOUT_SECONDS, context=verified_ssl_context()
            ) as response:
                payload: bytes = response.read()
        except urllib.error.HTTPError as error:
            # LibriVox answers a past-the-end page with 404, not an empty list.
            if error.code == 404 and "librivox.org" in url:
                payload = b'{"books": []}'
            else:
                raise
        finally:
            self._last = time.monotonic()
        return payload


def fetch_downloads(fetch: Fetch) -> dict[str, int]:
    """Internet Archive download counts for every LibriVox item, by item name."""
    counts: dict[str, int] = {}
    cursor = ""
    while True:
        query = {
            "q": "collection:librivoxaudio",
            "fields": "identifier,downloads",
            "count": "10000",
        }
        if cursor:
            query["cursor"] = cursor
        data = json.loads(fetch(f"{_ARCHIVE_SCRAPE}?{urllib.parse.urlencode(query)}"))
        for item in data.get("items", []):
            name = str(item.get("identifier", "") or "")
            if name:
                counts[name] = int(item.get("downloads", 0) or 0)
        cursor = str(data.get("cursor", "") or "")
        if not cursor:
            return counts


def fetch_books(fetch: Fetch, genre: str = "") -> list[LibriVoxBook]:
    """Every catalogued book (or one genre's), a page at a time."""
    books: list[LibriVoxBook] = []
    offset = 0
    while True:
        page = librivox.catalog_page(offset, limit=_PAGE, genre=genre, fetch=fetch)
        books.extend(page)
        if len(page) < _PAGE:
            return books
        offset += _PAGE


# -- choosing (pure) ----------------------------------------------------------

_ARTICLES = ("the", "a", "an")


def is_finished_english(book: LibriVoxBook) -> bool:
    """English, with a length and an archive item -- a recording you can hear."""
    return (
        book.language.casefold() == "english"
        and book.total_seconds > 0
        and bool(book.archive_id)
        and bool(book.book_id)
    )


#: "(version 3)": LibriVox's mark for a second or third recording. Only one
#: recording of a book is kept, so the mark says nothing a listener needs.
_VERSION = re.compile(r"\s*\(version\s*\d+\)", re.IGNORECASE)
_PARENTHESES = re.compile(r"\([^)]*\)")


def display_title(book: LibriVoxBook) -> str:
    """A title as people say it: "The Secret Garden", not "Secret Garden (version 2)".

    The API drops a leading article from its titles; the book's page address
    keeps it ("the-secret-garden-by-..."), so it is put back from there.
    """
    title = _VERSION.sub("", " ".join(book.title.split())).strip() or "Untitled"
    slug = urllib.parse.urlsplit(book.page_url).path.strip("/").split("/")[-1].casefold()
    first = slug.split("-", 1)[0] if slug else ""
    if first in _ARTICLES and title.split(" ", 1)[0].casefold() != first:
        title = f"{first.capitalize()} {title}"
    return title


def show_title(book: LibriVoxBook) -> str:
    title = display_title(book)
    authors = " ".join(book.authors.split())
    return f"{title}, by {authors}" if authors else title


_TAGS = re.compile(r"<[^>]+>")
_SUMMARY_BY = re.compile(r"\((?:summary|description)[^)]*\)\s*$", re.IGNORECASE)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'])")
#: Words whose full stop does not end a sentence ("set in St. Petersburg").
_ABBREVIATIONS = frozenset({"st.", "mr.", "mrs.", "ms.", "dr.", "jr.", "sr.", "vs.", "mt.", "no."})


def _sentences(text: str) -> list[str]:
    merged: list[str] = []
    for piece in _SENTENCE_END.split(text):
        last = merged[-1].rsplit(" ", 1)[-1].casefold() if merged else ""
        if merged and (last in _ABBREVIATIONS or len(last) == 2 and last[0].isalpha()):
            merged[-1] = f"{merged[-1]} {piece}"
        else:
            merged.append(piece)
    return merged


def short_description(raw: str, *, limit: int = 240) -> str:
    """The summary's first sentence or two, as plain text, at most *limit* long."""
    text = " ".join(html.unescape(_TAGS.sub(" ", raw or "")).split())
    text = _SUMMARY_BY.sub("", text).strip()
    if len(text) <= limit:
        return text
    kept = ""
    for sentence in _sentences(text):
        candidate = f"{kept} {sentence}".strip()
        if len(candidate) > limit:
            break
        kept = candidate
    if kept:
        return kept
    cut = text[: limit - 3].rsplit(" ", 1)[0]
    return f"{cut}..."


def _same_book_key(book: LibriVoxBook) -> tuple[str, str]:
    # Every recording of one book is one book: "Alice (Dramatic Reading)" too.
    bare = _PARENTHESES.sub(" ", display_title(book).casefold())
    words = re.sub(r"[^\w\s]", " ", bare).split()
    while words and words[0] in _ARTICLES:
        words = words[1:]
    return " ".join(words), " ".join(book.authors.casefold().split())


def select_books(
    books: Iterable[LibriVoxBook],
    downloads: dict[str, int],
    size: int,
    *,
    allowed_ids: set[str] | None = None,
) -> list[LibriVoxBook]:
    """The *size* most-downloaded finished English books, one copy of each title.

    LibriVox often has several recordings of one book (three of Alice); the
    most downloaded stands for them all. Ties break on the LibriVox id, so a
    rebuild from the same data writes the same file.
    """
    ranked = sorted(
        (
            book
            for book in books
            if is_finished_english(book) and (allowed_ids is None or book.book_id in allowed_ids)
        ),
        key=lambda book: (-downloads.get(book.archive_id, 0), int(book.book_id or 0)),
    )
    chosen: list[LibriVoxBook] = []
    seen: set[tuple[str, str]] = set()
    for book in ranked:
        key = _same_book_key(book)
        if key in seen:
            continue
        seen.add(key)
        chosen.append(book)
        if len(chosen) >= size:
            break
    return chosen


# -- writing (pure) -----------------------------------------------------------


def feed_url(book: LibriVoxBook) -> str:
    url = book.rss_url
    if url.startswith("https://librivox.org/rss/"):
        return url
    return f"{_FEED_BASE}{book.book_id}"


def build_opml(spec: CollectionSpec, books: list[LibriVoxBook], built: date) -> str:
    """OPML 2.0: one folder named for the collection, one feed per book."""
    root = ET.Element("opml", {"version": "2.0"})
    head = ET.SubElement(root, "head")
    ET.SubElement(head, "title").text = f"{spec.title}: LibriVox audiobooks"
    ET.SubElement(head, "dateCreated").text = format_datetime(
        datetime(built.year, built.month, built.day, tzinfo=UTC)
    )
    ET.SubElement(head, "docs").text = "https://opml.org/spec2.opml"
    body = ET.SubElement(root, "body")
    folder = ET.SubElement(body, "outline", {"text": spec.title, "title": spec.title})
    for book in books:
        attrs = {
            "type": "rss",
            "text": show_title(book),
            "title": show_title(book),
            "xmlUrl": feed_url(book),
        }
        if book.page_url:
            attrs["htmlUrl"] = book.page_url
        summary = short_description(book.description)
        if summary:
            attrs["description"] = summary
        attrs["language"] = "en"
        ET.SubElement(folder, "outline", attrs)
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def build_index(rows: list[tuple[CollectionSpec, int]], built: date) -> dict[str, object]:
    stamp = built.isoformat()
    return {
        "version": INDEX_VERSION,
        "built": stamp,
        "source": (
            "LibriVox (librivox.org): public-domain books read by volunteers. "
            "Ranked by Internet Archive downloads."
        ),
        "collections": [
            {
                "id": spec.collection_id,
                "title": spec.title,
                "description": spec.description,
                "book_count": count,
                "file": spec.file_name,
                "built": stamp,
            }
            for spec, count in rows
        ],
    }


def write_collections(
    out: Path,
    catalogue: list[LibriVoxBook],
    genre_ids: dict[str, set[str]],
    downloads: dict[str, int],
    built: date,
    specs: tuple[CollectionSpec, ...] = COLLECTIONS,
) -> list[tuple[CollectionSpec, int]]:
    out.mkdir(parents=True, exist_ok=True)
    rows: list[tuple[CollectionSpec, int]] = []
    for spec in specs:
        allowed: set[str] | None = None
        if spec.genres:
            allowed = set().union(*(genre_ids.get(genre, set()) for genre in spec.genres))
        books = select_books(catalogue, downloads, spec.size, allowed_ids=allowed)
        if not books:
            raise SystemExit(f"{spec.title}: no books matched, so nothing was written.")
        (out / spec.file_name).write_text(
            build_opml(spec, books, built), encoding="utf-8", newline="\n"
        )
        rows.append((spec, len(books)))
    (out / INDEX_NAME).write_text(
        json.dumps(build_index(rows, built), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=OUT, help="folder to write into")
    parser.add_argument(
        "--delay",
        type=float,
        default=DEFAULT_DELAY_SECONDS,
        help="seconds to wait between requests (default %(default)s)",
    )
    args = parser.parse_args(argv)
    fetch = PoliteFetcher(args.delay)
    print("Reading Internet Archive download counts...", flush=True)
    downloads = fetch_downloads(fetch)
    print(f"  {len(downloads)} items.", flush=True)
    print("Reading the LibriVox catalogue...", flush=True)
    catalogue = fetch_books(fetch)
    print(f"  {len(catalogue)} books.", flush=True)
    genres = sorted({genre for spec in COLLECTIONS for genre in spec.genres})
    genre_ids: dict[str, set[str]] = {}
    for genre in genres:
        genre_ids[genre] = {book.book_id for book in fetch_books(fetch, genre)}
        print(f"  {genre}: {len(genre_ids[genre])} books.", flush=True)
    rows = write_collections(args.out, catalogue, genre_ids, downloads, datetime.now(UTC).date())
    for spec, count in rows:
        print(f"{spec.title}: {count} books -> {spec.file_name}")
    print(f"{fetch.requests} requests.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
