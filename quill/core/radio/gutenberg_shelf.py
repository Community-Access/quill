"""Project Gutenberg's audiobook shelf, downloaded on request (wx-free).

Until Quill Radio 4.0.0 the shelf shipped inside the station seed, built from
Gutendex at release time. On 2026-12-26 Gutendex's audio query answered 503
after 105 seconds on two builds in a row, and both staged an **empty** shelf --
and even a good one was only as fresh as the release. So the shelf is no
longer shipped. Radio asks once, on a launch where it is not downloaded yet,
and Refresh Audiobook List fetches it whenever the listener wants.

**The source is Project Gutenberg's own catalogue file,** not Gutendex and not
a crawl: ``/cache/epub/feeds/pg_catalog.csv.gz``, the bulk feed Project
Gutenberg publishes for exactly this, about 5.6 MB (measured 2026-12-26) with
one row per book and a ``Type`` column. Its ``Sound`` rows are the audiobooks
-- 1,114 of 79,823 that day. The catalogue carries titles, authors, languages
and subjects but no file addresses, so a book's recordings are looked up when
the listener opens it: one small RDF record (about 17 KB) per book opened,
cached for a month. Nothing is crawled.

Three rules, the same ones the seed builder learned the hard way:

* **A good download replaces the shelf; nothing else does.** A download that
  fails, is cancelled, or lists fewer than half the books the shelf already
  has keeps the shelf exactly as it was. The outcome says which, and why.
* **The file is written atomically** (``write_json_atomic``) in the
  machine-local data folder: it is regenerable, so a synced data folder does
  not carry it between computers.
* **Safe Mode fetches nothing.** Reading the shelf already on disk is allowed
  -- it is local data, like favourites.

Two reviewed egress sites, :func:`_fetch_catalogue` and :func:`_fetch_record`,
HTTPS-only over a verified TLS context with a descriptive User-Agent, bounded
timeouts and sizes, and a cancel checked between chunks. Strict-typed.
"""

from __future__ import annotations

import csv
import gzip
import http.client
import io
import math
import re
import ssl
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from quill.core import http_client, safe_xml
from quill.core.error_codes import CodedError
from quill.core.net import verified_ssl_context
from quill.core.radio.models import RadioStation

CATALOGUE_URL = "https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv.gz"
_RECORD_URL = "https://www.gutenberg.org/cache/epub/{book}/pg{book}.rdf"
_TIMEOUT_SECONDS = 30.0
_CHUNK = 256 * 1024
#: About 5.6 MB in December 2026; a reply eight times that is not the catalogue.
_MAX_CATALOGUE_BYTES = 48 * 1024 * 1024
#: One book's record is 10-40 KB.
_MAX_RECORD_BYTES = 2 * 1024 * 1024
_FILE_NAME = "radio-gutenberg-shelf.json"
_PROMPT_FILE_NAME = "radio-gutenberg-shelf-prompt.json"
_SCHEMA = 1

#: A download must list at least this share of the books already on the shelf
#: to replace it. A catalogue that suddenly lists half as many audiobooks is a
#: broken file, not half the library leaving.
MIN_SHARE = 0.5

#: A book's recordings, looked up when it is opened, keep for a month: Project
#: Gutenberg does not re-record a book.
_RECORD_MAX_AGE_SECONDS = 30 * 24 * 3600

#: The formats the player takes, most preferred first (as ``gutendex``).
_AUDIO_PREFERENCE = ("audio/mpeg", "audio/ogg", "audio/mp4", "audio/x-wav")

_NS = {
    "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
    "dcterms": "http://purl.org/dc/terms/",
    "pgterms": "http://www.gutenberg.org/2009/pgterms/",
}
#: ", 1897-1988", ", 1564?-1616", ", 384 BCE-322 BCE": dates are noise when spoken.
_DATES = re.compile(r",\s*(?:\d{1,4}\??(?:\s*BCE?)?)?-(?:\d{1,4}\??(?:\s*BCE?)?)?")
_ROLE = re.compile(r"\s*\[[^\]]*\]")


class GutenbergShelfError(CodedError):
    """The audiobook list or a book's recordings could not be fetched."""

    code = "QUILL-RADIO-GUTENBERG-SHELF"


class ShelfCancelled(GutenbergShelfError):
    """The listener (or the app closing) stopped a download part-way."""

    code = "QUILL-RADIO-GUTENBERG-SHELF-CANCELLED"


@dataclass(frozen=True, slots=True)
class ShelfBook:
    """One audiobook on the shelf."""

    book_id: str
    title: str
    authors: str = ""
    language: str = ""
    topics: str = ""


@dataclass(frozen=True, slots=True)
class Shelf:
    """The downloaded shelf and when it was saved (epoch seconds)."""

    books: tuple[ShelfBook, ...]
    saved_at: float


@dataclass(frozen=True, slots=True)
class RefreshOutcome:
    """What a refresh did. *updated* False means the old shelf was kept."""

    updated: bool
    count: int
    previous: int
    reason: str = ""


def refuse_in_safe_mode(safe_mode: bool, *, listening: bool = False) -> None:
    if safe_mode:
        raise GutenbergShelfError(
            "Project Gutenberg audiobooks cannot be opened in Safe Mode. "
            "Restart Quill Radio normally to listen to them."
            if listening
            else "Quill Radio is in Safe Mode, which downloads nothing. "
            "Restart it normally to download the audiobook list."
        )


# -- storage ----------------------------------------------------------------


def shelf_path() -> Path:
    from quill.core.paths import machine_local_dir

    return machine_local_dir() / _FILE_NAME


def _prompt_path() -> Path:
    from quill.core.paths import machine_local_dir

    return machine_local_dir() / _PROMPT_FILE_NAME


def load(path: Path | None = None) -> Shelf | None:
    """The shelf on disk, or ``None`` when there is none (or it is unreadable)."""
    from quill.core.storage import read_json

    try:
        raw = read_json(path or shelf_path(), None)
    except OSError:
        return None
    if not isinstance(raw, dict) or not isinstance(raw.get("books"), list):
        return None
    books: list[ShelfBook] = []
    for row in raw["books"]:
        if isinstance(row, list) and len(row) == 5 and row[0] and row[1]:
            books.append(ShelfBook(*(str(value) for value in row)))
    saved_at = raw.get("saved_at")
    if not books or not isinstance(saved_at, int | float):
        return None
    return Shelf(tuple(books), float(saved_at))


def save(books: list[ShelfBook], path: Path | None = None) -> Shelf:
    from quill.core.storage import write_json_atomic

    target = path or shelf_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    shelf = Shelf(tuple(books), time.time())
    write_json_atomic(
        target,
        {
            "schema": _SCHEMA,
            "source": CATALOGUE_URL,
            "saved_at": shelf.saved_at,
            "books": [[b.book_id, b.title, b.authors, b.language, b.topics] for b in books],
        },
    )
    return shelf


def prompt_declined(path: Path | None = None) -> bool:
    """Whether the listener answered Not now to the first-launch question."""
    from quill.core.storage import read_json

    try:
        raw = read_json(path or _prompt_path(), None)
    except OSError:
        return False
    return isinstance(raw, dict) and bool(raw.get("declined"))


def remember_declined(path: Path | None = None) -> None:
    """Remember Not now, so the question is not asked at every launch.

    Best effort: a read-only profile means the question comes back next
    launch, which is a nuisance, never a failure.
    """
    from quill.core.storage import write_json_atomic

    target = path or _prompt_path()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        write_json_atomic(target, {"declined": True, "at": time.time()})
    except OSError:
        return


# -- the catalogue ------------------------------------------------------------


def _clean_authors(raw: str) -> str:
    names = []
    for part in raw.split(";"):
        name = _ROLE.sub("", _DATES.sub("", part)).strip().strip(",").strip()
        if name and name not in names:
            names.append(name)
    return ", ".join(names)


def parse_catalogue(data: bytes) -> list[ShelfBook]:
    """The ``Sound`` rows of a ``pg_catalog.csv.gz`` (pure).

    Raises :class:`GutenbergShelfError` for a file that is not a gzip of that
    CSV, so a damaged download can never be read as an empty shelf.
    """
    try:
        text = gzip.decompress(data).decode("utf-8-sig")
    except (OSError, EOFError, UnicodeDecodeError) as error:
        raise GutenbergShelfError("The audiobook list arrived damaged. Try again later.") from error
    reader = csv.DictReader(io.StringIO(text))
    wanted = {"Text#", "Type", "Title", "Language", "Authors", "Subjects", "Bookshelves"}
    if not reader.fieldnames or not wanted.issubset(reader.fieldnames):
        raise GutenbergShelfError(
            "Project Gutenberg sent the list in a form Quill Radio cannot read."
        )
    books: list[ShelfBook] = []
    seen: set[str] = set()
    for row in reader:
        book_id = str(row.get("Text#") or "").strip()
        title = " ".join(str(row.get("Title") or "").split())
        if row.get("Type") != "Sound" or not book_id.isdigit() or not title or book_id in seen:
            continue
        seen.add(book_id)
        topics = "; ".join(
            value for value in (row.get("Subjects") or "", row.get("Bookshelves") or "") if value
        )
        books.append(
            ShelfBook(
                book_id=book_id,
                title=title,
                authors=_clean_authors(str(row.get("Authors") or "")),
                language=str(row.get("Language") or "").strip(),
                topics=topics,
            )
        )
    books.sort(key=lambda book: book.title.casefold())
    return books


def _read_bounded(url: str, limit: int, cancelled: Callable[[], bool], what: str) -> bytes:
    if not url.startswith("https://"):
        raise GutenbergShelfError("That address is not secure, so it was not opened.")
    request = urllib.request.Request(url, headers={"User-Agent": http_client.user_agent()})
    chunks: list[bytes] = []
    total = 0
    try:
        with urllib.request.urlopen(
            request, timeout=_TIMEOUT_SECONDS, context=verified_ssl_context()
        ) as resp:
            while chunk := resp.read(_CHUNK):
                if cancelled():
                    raise ShelfCancelled("The download was stopped.")
                total += len(chunk)
                if total > limit:
                    raise GutenbergShelfError(f"{what} was far larger than expected.")
                chunks.append(chunk)
    except (
        urllib.error.URLError,
        TimeoutError,
        ssl.SSLError,
        OSError,
        http.client.HTTPException,
    ) as error:
        raise GutenbergShelfError(_plain_reason(error)) from error
    return b"".join(chunks)


def _plain_reason(error: BaseException) -> str:
    """One sentence a listener can act on, not a traceback."""
    code = getattr(error, "code", None)
    if isinstance(code, int) and code >= 500:
        return f"Project Gutenberg is having trouble right now (error {code}). Try again later."
    if isinstance(code, int):
        return f"Project Gutenberg refused the request (error {code})."
    if isinstance(error, TimeoutError) or "timed out" in str(error).lower():
        return "Project Gutenberg did not answer in time. Try again later."
    return "Project Gutenberg could not be reached. Check your internet connection."


def _fetch_catalogue(cancelled: Callable[[], bool]) -> bytes:
    """One GET of the catalogue file -- the reviewed egress site."""
    return _read_bounded(CATALOGUE_URL, _MAX_CATALOGUE_BYTES, cancelled, "The audiobook list")


def refresh(
    *,
    safe_mode: bool = False,
    cancelled: Callable[[], bool] = lambda: False,
    path: Path | None = None,
    fetch: Callable[[Callable[[], bool]], bytes] | None = None,
) -> RefreshOutcome:
    """Download the catalogue and replace the shelf if the answer is plausible.

    Never blanks the shelf. Raises :class:`GutenbergShelfError` only in Safe
    Mode (before anything is fetched); every other failure is an outcome with
    ``updated=False`` and the reason, and the shelf on disk is untouched.
    """
    refuse_in_safe_mode(safe_mode)
    previous = load(path)
    before = len(previous.books) if previous else 0
    try:
        books = parse_catalogue((fetch or _fetch_catalogue)(cancelled))
    except ShelfCancelled:
        return RefreshOutcome(False, before, before, "The download was stopped.")
    except GutenbergShelfError as error:
        # The sentence without the "[QUILL-...]" code str() adds: it is spoken.
        return RefreshOutcome(False, before, before, str(error.args[0]) if error.args else "")
    floor = max(1, math.ceil(MIN_SHARE * before))
    if len(books) < floor:
        listed = (
            "no audiobooks"
            if not books
            else ("only 1 audiobook" if len(books) == 1 else f"only {len(books):,} audiobooks")
        )
        return RefreshOutcome(
            False,
            before,
            before,
            f"Project Gutenberg's list had {listed}, which looks like a fault on their side.",
        )
    save(books, path)
    return RefreshOutcome(True, len(books), before)


# -- one book's recordings -------------------------------------------------------


def parse_record(xml_bytes: bytes) -> list[str]:
    """A book's audio files in the preferred format, in part order (pure).

    Only the first format the book has, from :data:`_AUDIO_PREFERENCE`, so a
    book recorded as both MP3 and Ogg is listed once, not twice.
    """
    try:
        root = safe_xml.fromstring(xml_bytes)
    except Exception:  # noqa: BLE001 - a damaged record is "no recordings"
        return []
    by_mime: dict[str, list[str]] = {}
    for item in root.iterfind("pgterms:ebook/dcterms:hasFormat/pgterms:file", _NS):
        url = str(item.get(f"{{{_NS['rdf']}}}about", ""))
        if not url.startswith("https://"):
            continue
        for value in item.iterfind("dcterms:format/rdf:Description/rdf:value", _NS):
            mime = " ".join(str(value.text or "").split()).lower()
            for wanted in _AUDIO_PREFERENCE:
                if mime.startswith(wanted) and url not in by_mime.get(wanted, []):
                    by_mime.setdefault(wanted, []).append(url)
    for wanted in _AUDIO_PREFERENCE:
        if by_mime.get(wanted):
            return sorted(by_mime[wanted])
    return []


def _fetch_record(book_id: str) -> bytes:
    """One GET of one book's RDF record -- the reviewed egress site."""
    if not book_id.isdigit():
        raise GutenbergShelfError("That is not a Project Gutenberg book number.")
    return _read_bounded(
        _RECORD_URL.format(book=book_id), _MAX_RECORD_BYTES, lambda: False, "The book's record"
    )


def recordings(book: ShelfBook, *, safe_mode: bool = False) -> list[RadioStation]:
    """A book's recordings as playable rows, looked up when it is opened.

    Cached a month in the browse cache; a lookup that fails falls back to an
    older cached answer rather than an empty book.
    """
    from quill.core.radio import directory_cache

    refuse_in_safe_mode(safe_mode, listening=True)

    def fetch() -> list[str]:
        return parse_record(_fetch_record(book.book_id))

    payload, _age = directory_cache.resolve(
        f"gutenberg:record:{book.book_id}",
        fetch,
        max_age_seconds=_RECORD_MAX_AGE_SECONDS,
        empty=[],
    )
    urls = [str(url) for url in payload if isinstance(url, str) and url.startswith("https://")]
    total = len(urls)
    return [
        RadioStation(
            name=book.title if total == 1 else f"{book.title}, part {n} of {total}",
            stream_url=url,
            homepage=f"https://www.gutenberg.org/ebooks/{book.book_id}",
            tags=("Public domain",),
            source="Project Gutenberg",
            is_recording=True,
        )
        for n, url in enumerate(urls, start=1)
    ]


def find(book_id: str, path: Path | None = None) -> ShelfBook | None:
    shelf = load(path)
    if shelf is None:
        return None
    return next((book for book in shelf.books if book.book_id == book_id), None)


def matching(shelf: Shelf, *, topic: str = "", language: str = "") -> list[ShelfBook]:  # pure
    """The books on *shelf* under *topic* (a word in their subjects or
    bookshelves) and/or in *language* (a two-letter code)."""
    wanted_topic = topic.strip().casefold()
    wanted_language = language.strip().casefold()
    out: list[ShelfBook] = []
    for book in shelf.books:
        if wanted_topic and wanted_topic not in book.topics.casefold():
            continue
        if wanted_language and wanted_language not in {
            code.strip().casefold() for code in book.language.split(";")
        }:
            continue
        out.append(book)
    return out


__all__ = [
    "CATALOGUE_URL",
    "GutenbergShelfError",
    "RefreshOutcome",
    "Shelf",
    "ShelfBook",
    "ShelfCancelled",
    "find",
    "load",
    "matching",
    "parse_catalogue",
    "parse_record",
    "prompt_declined",
    "recordings",
    "refresh",
    "remember_declined",
    "save",
    "shelf_path",
]
