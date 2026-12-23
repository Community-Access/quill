"""Bounded search, indexing and integrity checks for saved QUILL Scan sessions.

Search and List all read the local full-text index, ``library.sqlite3`` in the
library folder, when it agrees with every session file they are about to look
at: each one indexed, none changed since (same modification time and size).
Otherwise -- no index, an older index, a changed or new file, or any SQLite
failure -- they read the session files themselves. The two paths give the same
results: the index stores the very text and summary the file path builds, and
the same limits, checks and error rows apply to both.
"""

from __future__ import annotations

import os
import sqlite3
import stat
import threading
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event

from quill.io.scanning.document import ScanPage, bookmark_label
from quill.io.scanning.session import read_session

MAX_LIBRARY_FILES = 250
MAX_DIRECTORY_ENTRIES = 10_000
MAX_LIBRARY_FILE_BYTES = 512 * 1024 * 1024
MAX_LIBRARY_BYTES = 2 * 1024**3
MAX_QUERY_LENGTH = 256
MAX_RESULTS = 1_000
MAX_EXCERPT_LENGTH = 280

#: The index file, kept in the library folder it describes.
INDEX_NAME = "library.sqlite3"
#: Bumped when the stored shape changes; an index of another version is rebuilt.
INDEX_VERSION = 2
_PRIVATE_FOLDERS = frozenset({".quill-trash", ".quill-backups"})


def _like_pattern(folded: str) -> str:
    """*folded* as a LIKE pattern that matches it literally anywhere."""
    escaped = folded.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def _page_searchable(page: ScanPage) -> str:
    """Everything search looks through on one page, in one string."""
    return "\n".join((
        page.corrected,
        _mail_text(page),
        *page.tags,
        *(f"{key}: {value}" for key, value in page.metadata.items()),
        *page.notes,
        *(bookmark_label(bookmark) for bookmark in page.bookmarks),
    ))


def _session_summary(pages: Sequence[ScanPage]) -> str:
    """What List all says about one session."""
    categories = sorted({
        str(page.metadata.get("category")) for page in pages if page.metadata.get("category")
    })
    tags = sorted({tag for page in pages for tag in page.tags})
    details = [f"{len(pages)} page(s)"]
    title = next((page.metadata.get("title") for page in pages if page.metadata.get("title")), "")
    author = next(
        (page.metadata.get("author") for page in pages if page.metadata.get("author")), ""
    )
    if title:
        details.append(f"title: {title}")
    if author:
        details.append(f"author: {author}")
    if any(page.metadata.get("favorite") == "true" for page in pages):
        details.append("favorite")
    if categories:
        details.append("categories: " + ", ".join(categories))
    if tags:
        details.append("tags: " + ", ".join(tags))
    pending = sum(not page.attempted and not page.problem for page in pages)
    if pending:
        details.append(f"{pending} waiting for recognition")
    failed = sum(bool(page.problem) for page in pages)
    if failed:
        details.append(f"{failed} recognition failure(s)")
    return "; ".join(details)


def _library_paths(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.qscan")
        if not any(part in _PRIVATE_FOLDERS for part in path.relative_to(root).parts)
    )


def _stamp(path: Path) -> tuple[int, int]:
    """The modification time and size that say whether *path* changed."""
    status = path.stat()
    return status.st_mtime_ns, status.st_size


class SessionLibraryIndex:
    """SQLite/FTS5 index for saved QUILL Scan sessions.

    Each session row keeps its file's modification time and size, its List all
    summary or the reason it could not be read; each page row keeps the text
    search looks through, and that text casefolded for matching. With
    ``create=False`` an existing index is only read: nothing is created,
    migrated or written, and a missing or older index raises.
    """

    def __init__(self, database: Path, *, create: bool = True) -> None:
        self.database = Path(database)
        if not create and not self.database.is_file():
            raise FileNotFoundError(f"No session index at {self.database.name}.")
        if create:
            self.database.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.connection = sqlite3.connect(self.database, check_same_thread=False)
        try:
            if create:
                self.connection.execute("PRAGMA journal_mode=WAL")
                self.connection.execute("PRAGMA synchronous=FULL")
                self._ensure_schema()
            else:
                version = self.connection.execute("PRAGMA user_version").fetchone()[0]
                if version != INDEX_VERSION:
                    raise sqlite3.DatabaseError("The session index is from another version.")
                self.connection.execute("PRAGMA query_only=ON")
        except BaseException:
            self.connection.close()
            raise

    def _ensure_schema(self) -> None:
        version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if version != INDEX_VERSION:
            # An older index held one row per session; it is rebuilt, not read.
            for table in ("sessions", "session_text", "page_text"):
                self.connection.execute(f"DROP TABLE IF EXISTS {table}")
        tokenizer = "trigram" if sqlite3.sqlite_version_info >= (3, 34, 0) else "unicode61"
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS sessions ("
            "path TEXT PRIMARY KEY, filename TEXT, page_count INTEGER, "
            "mtime_ns INTEGER, size INTEGER, summary TEXT, error TEXT)"
        )
        self.connection.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS page_text USING fts5("
            "path UNINDEXED, page_number UNINDEXED, text UNINDEXED, folded, "
            f"tokenize='{tokenizer}')"
        )
        self.connection.execute(f"PRAGMA user_version={INDEX_VERSION}")
        self.connection.commit()

    def close(self) -> None:
        with self.lock:
            self.connection.close()

    def _key(self, path: Path) -> str:
        return path.relative_to(self.database.parent).as_posix()

    def rebuild(self) -> int:
        """Index every library session; return how many could be read."""
        with self.lock:
            self.connection.execute("DELETE FROM sessions")
            self.connection.execute("DELETE FROM page_text")
            count = 0
            for path in _library_paths(self.database.parent):
                try:
                    mtime_ns, size = _stamp(path)
                except OSError:
                    continue  # gone already: the next check reports it missing
                key = self._key(path)
                with TemporaryDirectory(prefix="quill-scan-index-") as temporary:
                    try:
                        pages, _current = read_session(path, Path(temporary))
                    except (OSError, ValueError, KeyError, TypeError) as error:
                        # Kept with its reason, so search reports it as the files would.
                        self.connection.execute(
                            "INSERT INTO sessions VALUES (?, ?, 0, ?, ?, '', ?)",
                            (key, path.name, mtime_ns, size, _failure_message(error)),
                        )
                        continue
                self.connection.execute(
                    "INSERT INTO sessions VALUES (?, ?, ?, ?, ?, ?, '')",
                    (key, path.name, len(pages), mtime_ns, size, _session_summary(pages)),
                )
                self.connection.executemany(
                    "INSERT INTO page_text(path, page_number, text, folded) VALUES (?, ?, ?, ?)",
                    (
                        (key, number, text, text.casefold())
                        for number, text in enumerate(map(_page_searchable, pages), start=1)
                    ),
                )
                count += 1
            self.connection.commit()
            return count

    def search(self, query: str, limit: int = 100) -> tuple[tuple[str, str], ...]:
        """Sessions with a page containing *query*, ignoring case: (path, filename)."""
        normalized = query.strip()
        if not normalized:
            return ()
        with self.lock:
            rows = self.connection.execute(
                "SELECT DISTINCT page_text.path, sessions.filename FROM page_text "
                "JOIN sessions ON sessions.path = page_text.path "
                "WHERE folded LIKE ? ESCAPE '\\' ORDER BY page_text.path LIMIT ?",
                (_like_pattern(normalized.casefold()), limit),
            ).fetchall()
        return tuple((str(self.database.parent / key), str(name)) for key, name in rows)

    def sessions(self) -> dict[str, tuple[int, int, str, str]]:
        """Each indexed session: key -> (mtime_ns, size, summary, error)."""
        with self.lock:
            rows = self.connection.execute(
                "SELECT path, mtime_ns, size, summary, error FROM sessions"
            ).fetchall()
        return {
            str(key): (int(mtime), int(size), str(summary), str(error))
            for key, mtime, size, summary, error in rows
        }

    def matching_pages(self, query: str) -> dict[str, dict[int, str]]:
        """Pages whose text contains *query* ignoring case: key -> {page number: text}."""
        with self.lock:
            rows = self.connection.execute(
                "SELECT path, page_number, text FROM page_text WHERE folded LIKE ? ESCAPE '\\'",
                (_like_pattern(query.casefold()),),
            ).fetchall()
        found: dict[str, dict[int, str]] = {}
        for key, number, text in rows:
            found.setdefault(str(key), {})[int(number)] = str(text)
        return found

    def integrity(self) -> dict[str, object]:
        """Compare indexed sessions with the current library files."""
        indexed = {key: (mtime, size) for key, (mtime, size, _s, _e) in self.sessions().items()}
        current = {}
        for path in _library_paths(self.database.parent):
            try:
                current[self._key(path)] = _stamp(path)
            except OSError:
                continue
        root = self.database.parent

        def absolute(keys: Iterable[str]) -> tuple[str, ...]:
            return tuple(sorted(str(root / key) for key in keys))

        return {
            "indexed": len(indexed),
            "current": len(current),
            "missing": absolute(set(current) - set(indexed)),
            "stale": absolute(
                key for key in set(current) & set(indexed) if indexed[key] != current[key]
            ),
            "orphaned": absolute(set(indexed) - set(current)),
        }


class _IndexedLibrary:
    """What the index says about the files one search or listing will visit."""

    def __init__(self, folder: Path, sessions: dict[str, tuple[int, int, str, str]]) -> None:
        self.folder = folder
        self.sessions = sessions
        self.matches: dict[str, dict[int, str]] = {}

    def key(self, path: Path) -> str:
        return path.relative_to(self.folder).as_posix()

    def failure(self, path: Path) -> SessionSearchError | None:
        error = self.sessions[self.key(path)][3]
        return SessionSearchError(path.name, error) if error else None

    def pages(self, path: Path) -> list[tuple[int, str]]:
        return sorted(self.matches.get(self.key(path), {}).items())

    def summary(self, path: Path) -> str:
        return self.sessions[self.key(path)][2]


def _open_index(folder: Path, files: Sequence[Path], query: str | None) -> _IndexedLibrary | None:
    """The index for *files*, when it agrees with every one of them; otherwise None."""
    try:
        index = SessionLibraryIndex(folder / INDEX_NAME, create=False)
    except (OSError, sqlite3.Error):
        return None
    try:
        library = _IndexedLibrary(folder, index.sessions())
        for path in files:
            stored = library.sessions.get(library.key(path))
            if stored is None or stored[:2] != _stamp(path):
                return None  # new or changed since the index was built
        if query is not None:
            library.matches = index.matching_pages(query)
        return library
    except (OSError, ValueError, sqlite3.Error):
        return None
    finally:
        index.close()


def _file_pages(path: Path) -> list[tuple[int, str]]:
    with TemporaryDirectory(prefix="quill-scan-library-") as temporary:
        pages, _current = read_session(path, Path(temporary))
    return [(number, _page_searchable(page)) for number, page in enumerate(pages, start=1)]


@dataclass(frozen=True)
class SearchLimits:
    """Resource limits for one library search."""

    max_files: int = MAX_LIBRARY_FILES
    max_directory_entries: int = MAX_DIRECTORY_ENTRIES
    max_file_bytes: int = MAX_LIBRARY_FILE_BYTES
    max_total_bytes: int = MAX_LIBRARY_BYTES
    max_query_length: int = MAX_QUERY_LENGTH
    max_results: int = MAX_RESULTS
    max_excerpt_length: int = MAX_EXCERPT_LENGTH

    def __post_init__(self) -> None:
        values = (
            self.max_files,
            self.max_directory_entries,
            self.max_file_bytes,
            self.max_total_bytes,
            self.max_query_length,
            self.max_results,
            self.max_excerpt_length,
        )
        maxima = (
            MAX_LIBRARY_FILES,
            MAX_DIRECTORY_ENTRIES,
            MAX_LIBRARY_FILE_BYTES,
            MAX_LIBRARY_BYTES,
            MAX_QUERY_LENGTH,
            MAX_RESULTS,
            MAX_EXCERPT_LENGTH,
        )
        if any(
            type(value) is not int or not 1 <= value <= maximum
            for value, maximum in zip(values, maxima, strict=True)
        ):
            raise ValueError("Search limits must be positive and within the supported bounds.")


@dataclass(frozen=True)
class SessionSearchHit:
    """A matching corrected-text page in a saved session."""

    path: Path
    filename: str
    page_number: int
    excerpt: str


@dataclass(frozen=True)
class SessionSearchError:
    """An explicit library or per-file search failure."""

    filename: str
    message: str


@dataclass(frozen=True)
class SessionSearchResult:
    """Results and any limits/errors from one search."""

    folder: Path
    query: str
    hits: tuple[SessionSearchHit, ...]
    errors: tuple[SessionSearchError, ...]
    scanned_files: int
    cancelled: bool = False
    truncated: bool = False
    #: True when the answer came from the index rather than from reading the files.
    used_index: bool = False


def _failure_message(error: Exception) -> str:
    if isinstance(error, PermissionError):
        return "Permission denied."
    if isinstance(error, FileNotFoundError):
        return "The file is no longer available."
    detail = str(error).strip()
    if detail:
        return f"Could not validate or read this session: {detail[:300]}"
    return "Could not validate or read this session."


def _excerpt(text: str, start: int, end: int, limit: int) -> str:
    width = min(limit, max(1, end - start))
    left = max(0, start - max(0, (limit - width) // 2))
    right = min(len(text), left + limit)
    left = max(0, right - limit)
    excerpt = text[left:right].strip()
    if left:
        excerpt = "…" + excerpt
    if right < len(text):
        excerpt += "…"
    return excerpt


def _matching_excerpt(text: str, query: str, limit: int) -> str | None:
    folded_query = query.casefold()
    match = text.casefold().find(folded_query)
    if match < 0:
        return None
    folded_end = match + len(folded_query)
    folded_offset = 0
    start = end = 0
    for index, character in enumerate(text):
        next_offset = folded_offset + len(character.casefold())
        if folded_offset <= match < next_offset:
            start = index
        if folded_end <= next_offset:
            end = index + 1
            break
        folded_offset = next_offset
    return _excerpt(text, start, end, limit)


def _mail_text(page: ScanPage) -> str:
    review = page.mail_review
    if not isinstance(review, dict):
        return ""
    values: list[str] = []
    for name, field in review.items():
        if not isinstance(field, dict):
            continue
        value = field.get("value", "")
        if isinstance(value, str) and value:
            values.append(f"{name}: {value}")
    return "\n".join(values)


def _session_files(
    folder: Path,
    cancel_event: Event,
    max_files: int,
    max_directory_entries: int,
    errors: list[SessionSearchError],
) -> tuple[list[Path], bool, bool, bool]:
    files: list[Path] = []
    found_more = False
    entries_limited = False
    cancelled = False
    try:
        with os.scandir(folder) as entries:
            for entry_index, entry in enumerate(entries):
                if cancel_event.is_set():
                    cancelled = True
                    break
                if entry_index >= max_directory_entries:
                    entries_limited = True
                    break
                if not entry.name.casefold().endswith(".qscan"):
                    continue
                if len(files) < max_files:
                    files.append(Path(entry.path))
                else:
                    found_more = True
                    break
    except OSError as error:
        errors.append(SessionSearchError(folder.name or str(folder), _failure_message(error)))
    files.sort(key=lambda path: path.name.casefold())
    return files, found_more, entries_limited, cancelled


def search_sessions(
    folder: Path,
    query: str,
    *,
    cancel_event: Event | None = None,
    limits: SearchLimits | None = None,
    include_subfolders: bool = False,
    use_index: bool = True,
) -> SessionSearchResult:
    """Search corrected page text in direct-child ``.qscan`` files.

    With *use_index*, the library's index answers when it agrees with every file
    (see the module docstring); otherwise each document is validated with
    :func:`read_session` in a private temporary directory, whose page images are
    removed before the next document. No library source file is modified.
    """
    folder = Path(folder)
    limits = limits or SearchLimits()
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Enter a word or phrase to search.")
    if len(normalized_query) > limits.max_query_length:
        raise ValueError(f"Search text is limited to {limits.max_query_length} characters.")
    cancel_event = cancel_event or Event()
    errors: list[SessionSearchError] = []
    hits: list[SessionSearchHit] = []
    scanned_files = 0
    cancelled = False
    truncated = False

    if not folder.is_dir():
        return SessionSearchResult(
            folder,
            normalized_query,
            (),
            (
                SessionSearchError(
                    folder.name or str(folder),
                    "The selected folder is unavailable.",
                ),
            ),
            0,
        )

    if include_subfolders:
        files: list[Path] = []
        found_more = False
        entries_limited = False
        cancelled = False
        entry_count = 0
        for root, dirs, names in os.walk(folder):
            dirs[:] = sorted(directory for directory in dirs if not directory.startswith("."))
            for name in sorted(names):
                if cancel_event.is_set():
                    cancelled = True
                    break
                if entry_count >= limits.max_directory_entries:
                    entries_limited = True
                    break
                entry_count += 1
                if not name.casefold().endswith(".qscan"):
                    continue
                if len(files) < limits.max_files:
                    files.append(Path(root) / name)
                else:
                    found_more = True
                    break
            if cancelled or found_more or entries_limited:
                break
    else:
        files, found_more, entries_limited, cancelled = _session_files(
            folder,
            cancel_event,
            limits.max_files,
            limits.max_directory_entries,
            errors,
        )
    truncated = found_more or entries_limited
    total_bytes = 0
    indexed = _open_index(folder, files, normalized_query) if use_index else None

    for path in files:
        if cancel_event.is_set():
            cancelled = True
            break
        try:
            metadata = path.lstat()
            if path.is_symlink() or not stat.S_ISREG(metadata.st_mode):
                errors.append(SessionSearchError(path.name, "Not a regular session file; skipped."))
                continue
            size = metadata.st_size
            if size > limits.max_file_bytes:
                errors.append(
                    SessionSearchError(
                        path.name,
                        f"Session exceeds the "
                        f"{limits.max_file_bytes // (1024 * 1024)} MiB file limit; skipped.",
                    )
                )
                continue
            if total_bytes + size > limits.max_total_bytes:
                errors.append(
                    SessionSearchError(
                        path.name,
                        "Library size limit reached; this and remaining sessions were skipped.",
                    )
                )
                truncated = True
                break
            total_bytes += size
            scanned_files += 1
            failure = indexed.failure(path) if indexed is not None else None
            if failure is not None:
                errors.append(failure)
                continue
            pages = indexed.pages(path) if indexed is not None else _file_pages(path)
            for page_number, searchable in pages:
                if cancel_event.is_set():
                    cancelled = True
                    break
                excerpt = _matching_excerpt(searchable, normalized_query, limits.max_excerpt_length)
                if excerpt is None:
                    continue
                hits.append(SessionSearchHit(path, path.name, page_number, excerpt))
                if len(hits) >= limits.max_results:
                    truncated = True
                    break
            if cancelled or len(hits) >= limits.max_results:
                break
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(SessionSearchError(path.name, _failure_message(error)))
        if cancel_event.is_set():
            cancelled = True
            break

    if found_more:
        errors.append(
            SessionSearchError(
                folder.name or str(folder),
                f"Search was limited to {limits.max_files} session files; "
                "others were not searched.",
            )
        )
    if entries_limited:
        errors.append(
            SessionSearchError(
                folder.name or str(folder),
                f"Folder scan stopped at {limits.max_directory_entries} entries.",
            )
        )
    if len(hits) >= limits.max_results:
        errors.append(
            SessionSearchError(
                folder.name or str(folder),
                f"Result limit reached ({limits.max_results}); narrow the search.",
            )
        )
    return SessionSearchResult(
        folder,
        normalized_query,
        tuple(hits),
        tuple(errors),
        scanned_files,
        cancelled,
        truncated,
        indexed is not None,
    )


def list_sessions(
    folder: Path,
    *,
    cancel_event: Event | None = None,
    limits: SearchLimits | None = None,
    include_subfolders: bool = False,
    use_index: bool = True,
) -> SessionSearchResult:
    """List valid saved sessions with page, category and tag summaries.

    The index answers when it agrees with every listed file, as for
    :func:`search_sessions`; otherwise each file is read.
    """
    folder = Path(folder)
    limits = limits or SearchLimits()
    cancel_event = cancel_event or Event()
    errors: list[SessionSearchError] = []
    hits: list[SessionSearchHit] = []
    if not folder.is_dir():
        return SessionSearchResult(
            folder,
            "",
            (),
            (
                SessionSearchError(
                    folder.name or str(folder), "The selected folder is unavailable."
                ),
            ),
            0,
        )
    if include_subfolders:
        files = []
        for path in sorted(folder.rglob("*.qscan")):
            if cancel_event.is_set():
                break
            if any(part in _PRIVATE_FOLDERS for part in path.relative_to(folder).parts):
                continue
            files.append(path)
            if len(files) >= limits.max_files:
                break
    else:
        files, _found_more, _entries_limited, _cancelled = _session_files(
            folder,
            cancel_event,
            limits.max_files,
            limits.max_directory_entries,
            errors,
        )
    indexed = _open_index(folder, files, None) if use_index else None
    scanned = 0
    for path in files:
        if cancel_event.is_set():
            break
        try:
            if indexed is not None:
                failure = indexed.failure(path)
                if failure is not None:
                    errors.append(failure)
                    continue
                summary = indexed.summary(path)
            else:
                with TemporaryDirectory(prefix="quill-scan-library-list-") as temporary:
                    pages, _current = read_session(path, Path(temporary))
                summary = _session_summary(pages)
            hits.append(SessionSearchHit(path, path.name, 0, summary))
            scanned += 1
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(SessionSearchError(path.name, _failure_message(error)))
    return SessionSearchResult(
        folder,
        "",
        tuple(hits),
        tuple(errors),
        scanned,
        cancel_event.is_set(),
        len(files) >= limits.max_files,
        indexed is not None,
    )
