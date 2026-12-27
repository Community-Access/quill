"""Audiobook collections: sets of LibriVox books, added as podcasts in one step.

Every LibriVox book has its own podcast feed, one episode per chapter. A
collection is an OPML file of those feeds -- Children's Classics, Science
Fiction and so on -- published on QUILL's own site beside an ``index.json``
that names them (``scripts/build_audiobook_collections.py`` builds both).
Quill Cast and Quill Radio offer the same command, Add an Audiobook
Collection, and this module is everything in it that is not a window:

* :func:`load_index` and :func:`load_collection` fetch the two kinds of file
  through one reviewed egress site (:func:`_fetch`), and keep the last good
  copy of each in the machine-local cache. When the site cannot be reached,
  or answers with something that does not parse, the cached copy is used and
  the result says so; only when there is no cached copy does it fail.
* :func:`plan_collection` and :func:`add_planned` are the existing OPML import
  (parse, plan, apply), so a book already followed is never added twice --
  matched on the normalized feed address, the same rule every import uses.
* :func:`confirm_question` and :func:`outcome_line` are the words, so both apps
  say exactly the same thing.

Safe Mode fetches nothing, cached or not. wx-free, strict-typed.
"""

from __future__ import annotations

import json
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core import http_client
from quill.core.error_codes import CodedError
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.opml import OpmlError, decode_opml_bytes, parse_opml
from quill.core.podcasts.opml_import import ImportPlan, apply_plan, parse_and_plan
from quill.core.podcasts.subscriptions import PodcastLibrary

#: Where the collections are published (``docs/site/collections/audiobooks``).
BASE_URL = "https://quillforall.org/collections/audiobooks/"
INDEX_FILE = "index.json"
#: Every collection's books go in their own folder inside this one.
AUDIOBOOKS_FOLDER = "Audiobooks"
_CACHE_FOLDER = "audiobook-collections"
_TIMEOUT_SECONDS = 20.0
#: The largest collection is about 50 KB; 2 MB is generous and still bounded.
_MAX_BYTES = 2 * 1024 * 1024
#: A collection's file is a plain name the index gives. Nothing with a path in
#: it is ever fetched or written, whatever the index says.
_FILE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}\.opml$")

Fetch = Callable[[str], bytes]

#: What F1 says the window is for, in both apps (``quill/core/podcasts/surface_help.py``).
SURFACE_PURPOSES: dict[str, str] = {
    "Add an Audiobook Collection": (
        "Choose a set of free LibriVox audiobooks to add. LibriVox volunteers read "
        "books in the public domain. Each book becomes a podcast with one episode "
        "per chapter, in the Audiobooks folder. Books already in your list are "
        "skipped, and you are asked before anything is added. Escape closes it."
    ),
}


class AudiobookCollectionsError(CodedError):
    """The collections, or one collection, could not be read and none was saved."""

    code = "QUILL-PODCASTS-AUDIOBOOK-COLLECTIONS"


@dataclass(frozen=True, slots=True)
class AudiobookCollection:
    """One collection the index offers."""

    collection_id: str
    title: str
    description: str
    book_count: int
    file_name: str
    built: str = ""

    @property
    def label(self) -> str:
        """The row a list shows: title, how many books, then what it is."""
        books = "book" if self.book_count == 1 else "books"
        text = f"{self.title}, {self.book_count} {books}."
        return f"{text} {self.description}" if self.description else text


@dataclass(frozen=True, slots=True)
class CollectionIndex:
    collections: tuple[AudiobookCollection, ...]
    #: True when the site could not be read and this is the saved copy.
    from_cache: bool = False


@dataclass(frozen=True, slots=True)
class CollectionFile:
    collection: AudiobookCollection
    opml_text: str
    from_cache: bool = False


def refuse_in_safe_mode(safe_mode: bool) -> None:
    if safe_mode:
        raise AudiobookCollectionsError("Audiobook collections are off in Safe Mode.")


def cache_dir() -> Path:
    """Machine-local: a regenerable copy has no business in a synced folder."""
    from quill.core.paths import machine_local_dir

    return machine_local_dir() / _CACHE_FOLDER


def _fetch(url: str) -> bytes:
    """One HTTPS GET of a file on QUILL's own site -- the reviewed egress site.

    Verified TLS, no redirect away from https, a bounded timeout and a capped
    body. Nothing about the listener is sent: no query, no cookie, only the
    User-Agent every QUILL request carries.
    """
    from quill.core.download import read_bounded
    from quill.core.net import verified_ssl_context
    from quill.core.safe_redirect import no_downgrade_urlopen

    if not url.startswith(BASE_URL):
        raise AudiobookCollectionsError(f"Not an audiobook collection address: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": http_client.user_agent()})
    try:
        with no_downgrade_urlopen(
            request, timeout=_TIMEOUT_SECONDS, context=verified_ssl_context()
        ) as response:
            return read_bounded(response, _MAX_BYTES)
    except Exception as error:  # noqa: BLE001 - one coded error for every transport failure
        raise AudiobookCollectionsError(f"could not fetch {url}: {error}") from error


# -- the index ------------------------------------------------------------------


def parse_index(raw: bytes | str) -> tuple[AudiobookCollection, ...]:
    """The collections an ``index.json`` names. Raises on anything unusable.

    A row without a title, or whose file is not a plain ``name.opml``, is
    skipped rather than trusted. An index with no usable row at all is an
    error, so a broken file never replaces a good cached one.
    """
    try:
        data: Any = json.loads(raw)
    except (ValueError, TypeError) as error:
        raise AudiobookCollectionsError(f"The collection list is unreadable: {error}") from error
    rows = data.get("collections") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise AudiobookCollectionsError("The collection list has no collections in it.")
    found: list[AudiobookCollection] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = " ".join(str(row.get("title", "") or "").split())
        file_name = str(row.get("file", "") or "").strip()
        if not title or not _FILE_NAME.match(file_name):
            continue
        try:
            count = max(0, int(row.get("book_count", 0) or 0))
        except (TypeError, ValueError):
            count = 0
        found.append(
            AudiobookCollection(
                collection_id=str(row.get("id", "") or file_name.removesuffix(".opml")),
                title=title,
                description=" ".join(str(row.get("description", "") or "").split()),
                book_count=count,
                file_name=file_name,
                built=str(row.get("built", "") or ""),
            )
        )
    if not found:
        raise AudiobookCollectionsError("The collection list has no collections in it.")
    return tuple(found)


def _read_cached(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _keep(path: Path, payload: bytes) -> None:
    """Save the good copy. A cache that cannot be written is not a failure."""
    from quill.core.storage import write_bytes_atomic

    try:
        write_bytes_atomic(path, payload)
    except OSError:
        pass


def load_index(
    *, safe_mode: bool = False, fetch: Fetch | None = None, cache: Path | None = None
) -> CollectionIndex:
    """The collections on offer, fresh if the site answers, else the saved copy."""
    refuse_in_safe_mode(safe_mode)
    folder = cache if cache is not None else cache_dir()
    saved = folder / INDEX_FILE
    try:
        payload = (fetch or _fetch)(BASE_URL + INDEX_FILE)
        collections = parse_index(payload)
    except Exception as error:  # noqa: BLE001 - any failure falls back to the saved copy
        cached = _read_cached(saved)
        if cached is None:
            raise AudiobookCollectionsError(
                f"The audiobook collections could not be reached: {error}"
            ) from error
        try:
            return CollectionIndex(parse_index(cached), from_cache=True)
        except AudiobookCollectionsError:
            raise AudiobookCollectionsError(
                f"The audiobook collections could not be reached: {error}"
            ) from error
    _keep(saved, payload)
    return CollectionIndex(collections)


# -- one collection -------------------------------------------------------------


def _usable_opml(payload: bytes) -> str:
    text = decode_opml_bytes(payload)
    try:
        shows = parse_opml(text)
    except OpmlError as error:
        raise AudiobookCollectionsError(str(error)) from error
    if not any(show.feed_url for show in shows):
        raise AudiobookCollectionsError("That collection has no books in it.")
    return text


def load_collection(
    collection: AudiobookCollection,
    *,
    safe_mode: bool = False,
    fetch: Fetch | None = None,
    cache: Path | None = None,
) -> CollectionFile:
    """One collection's OPML, fresh if the site answers, else the saved copy."""
    refuse_in_safe_mode(safe_mode)
    if not _FILE_NAME.match(collection.file_name):
        raise AudiobookCollectionsError(f"Not a collection file: {collection.file_name}")
    folder = cache if cache is not None else cache_dir()
    saved = folder / collection.file_name
    try:
        payload = (fetch or _fetch)(BASE_URL + collection.file_name)
        text = _usable_opml(payload)
    except Exception as error:  # noqa: BLE001 - any failure falls back to the saved copy
        cached = _read_cached(saved)
        if cached is not None:
            try:
                return CollectionFile(collection, _usable_opml(cached), from_cache=True)
            except AudiobookCollectionsError:
                pass
        raise AudiobookCollectionsError(
            f"{collection.title} could not be reached: {error}"
        ) from error
    _keep(saved, payload)
    return CollectionFile(collection, text)


# -- subscribing ----------------------------------------------------------------


def plan_collection(library: PodcastLibrary, opml_text: str) -> ImportPlan:
    """What adding the collection would do. Nothing is changed."""
    return parse_and_plan(library, opml_text)


def add_planned(library: PodcastLibrary, plan: ImportPlan) -> list[PodcastShow]:
    """Add the planned books, each in Audiobooks > <collection>, stream-only.

    Stream-only so that one command never queues fifty books of downloads.
    Books already followed are skipped (and counted in
    ``plan.duplicates_in_library``), including any another window added since
    the plan was made. A book already followed stays exactly where it is: it
    is not also filed into the collection's folder.
    """
    plan.folder_placements.clear()
    return apply_plan(library, plan, stream_only=True, into_folder=AUDIOBOOKS_FOLDER)


def _audiobooks(count: int) -> str:
    return f"{count} audiobook" if count == 1 else f"{count} audiobooks"


def _already(count: int, *, past: bool) -> str:
    verb = ("was" if count == 1 else "were") if past else ("is" if count == 1 else "are")
    return f"{count} {verb} already in your list."


def confirm_question(collection: AudiobookCollection, plan: ImportPlan) -> str:
    """The question asked before anything is added."""
    question = (
        f"Add {_audiobooks(len(plan.new))} from {collection.title}? Each book becomes "
        f"a podcast in {AUDIOBOOKS_FOLDER}, under {collection.title}, and plays "
        "without downloading."
    )
    already = len(plan.duplicates_in_library)
    if already:
        question += " " + _already(already, past=False).removesuffix(".") + " and are skipped."
        if already == 1:
            question = question.replace(" and are skipped.", " and is skipped.")
    return question


def nothing_new_line(collection: AudiobookCollection, plan: ImportPlan) -> str:
    """Said instead of asking, when every book is already followed."""
    already = len(plan.duplicates_in_library)
    if already:
        return f"You already have all {_audiobooks(already)} from {collection.title}."
    return f"{collection.title} has no books that can be added."


def outcome_line(collection: AudiobookCollection, added: int, already: int) -> str:
    """The one line said at the end."""
    line = f"Added {_audiobooks(added)} from {collection.title}."
    if already:
        line += " " + _already(already, past=True)
    return line


__all__ = [
    "AUDIOBOOKS_FOLDER",
    "BASE_URL",
    "AudiobookCollection",
    "AudiobookCollectionsError",
    "CollectionFile",
    "CollectionIndex",
    "add_planned",
    "cache_dir",
    "confirm_question",
    "load_collection",
    "load_index",
    "nothing_new_line",
    "outcome_line",
    "parse_index",
    "plan_collection",
]
