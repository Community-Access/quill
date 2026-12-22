"""Bounded search, indexing and integrity checks for saved QUILL Scan sessions."""

from __future__ import annotations

import os
import re
import sqlite3
import stat
import threading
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


class SessionLibraryIndex:
    """SQLite/FTS5 index for saved QUILL Scan sessions."""

    def __init__(self, database: Path) -> None:
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.connection = sqlite3.connect(self.database, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA synchronous=FULL")
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS sessions "
            "(path TEXT PRIMARY KEY, filename TEXT, page_count INTEGER, mtime_ns INTEGER)"
        )
        self.connection.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS session_text USING fts5("
            "path UNINDEXED, filename, page_text, tags, metadata, "
            "tokenize='unicode61 remove_diacritics 2')"
        )

    def close(self) -> None:
        with self.lock:
            self.connection.close()

    def rebuild(self) -> int:
        with self.lock:
            self.connection.execute("DELETE FROM sessions")
            self.connection.execute("DELETE FROM session_text")
            count = 0
            paths = sorted(
                path
                for path in self.database.parent.rglob("*.qscan")
                if not any(
                    part in {".quill-trash", ".quill-backups"}
                    for part in path.relative_to(self.database.parent).parts
                )
            )
            for path in paths:
                with TemporaryDirectory(prefix="quill-scan-index-") as temporary:
                    try:
                        pages, _current = read_session(path, Path(temporary))
                    except (OSError, ValueError, KeyError, TypeError):
                        continue
                text = "\n".join(
                    "\n".join((
                        page.corrected,
                        _mail_text(page),
                        *page.tags,
                        *(f"{key}: {value}" for key, value in page.metadata.items()),
                        *page.notes,
                        *(bookmark_label(bookmark) for bookmark in page.bookmarks),
                    ))
                    for page in pages
                )
                metadata = path.stat().st_mtime_ns
                self.connection.execute(
                    "INSERT INTO sessions("
                    "path, filename, page_count, mtime_ns"
                    ") VALUES (?, ?, ?, ?)",
                    (str(path), path.name, len(pages), metadata),
                )
                self.connection.execute(
                    "INSERT INTO session_text(path, filename, page_text, tags, metadata) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (
                        str(path),
                        path.name,
                        text,
                        " ".join(tag for page in pages for tag in page.tags),
                        " ".join(
                            f"{key}: {value}"
                            for page in pages
                            for key, value in page.metadata.items()
                        ),
                    ),
                )
                count += 1
            self.connection.commit()
            return count

    def search(self, query: str, limit: int = 100) -> tuple[tuple[str, str], ...]:
        normalized = query.strip()
        if not normalized:
            return ()
        terms = re.findall(r"[^\W_]+(?:['’][^\W_]+)?", normalized, flags=re.UNICODE)
        fts_query = " AND ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms)
        if not fts_query:
            fts_query = '"' + normalized.replace('"', '""') + '"'
        with self.lock:
            rows = self.connection.execute(
                "SELECT path, filename FROM session_text WHERE session_text MATCH ? LIMIT ?",
                (fts_query, limit),
            ).fetchall()
        return tuple((str(path), str(filename)) for path, filename in rows)

    def integrity(self) -> dict[str, object]:
        """Compare indexed sessions with the current library files."""
        with self.lock:
            indexed = dict(
                self.connection.execute("SELECT path, mtime_ns FROM sessions").fetchall()
            )
        current = {
            str(path): path.stat().st_mtime_ns
            for path in self.database.parent.rglob("*.qscan")
            if not any(
                part in {".quill-trash", ".quill-backups"}
                for part in path.relative_to(self.database.parent).parts
            )
        }
        missing = sorted(set(current) - set(indexed))
        stale = sorted(
            path for path in set(current) & set(indexed) if indexed[path] != current[path]
        )
        orphaned = sorted(set(indexed) - set(current))
        return {
            "indexed": len(indexed),
            "current": len(current),
            "missing": tuple(missing),
            "stale": tuple(stale),
            "orphaned": tuple(orphaned),
        }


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
) -> SessionSearchResult:
    """Search corrected page text in direct-child ``.qscan`` files.

    Each document is validated with :func:`read_session` in a private temporary
    directory. Temporary page images are removed before the next document, and
    no library source file is modified.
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
            with TemporaryDirectory(prefix="quill-scan-library-") as temporary:
                pages, _current = read_session(path, Path(temporary))
            for page_number, page in enumerate(pages, start=1):
                if cancel_event.is_set():
                    cancelled = True
                    break
                searchable = "\n".join((
                    page.corrected,
                    _mail_text(page),
                    *page.tags,
                    *(f"{key}: {value}" for key, value in page.metadata.items()),
                    *page.notes,
                    *(bookmark_label(bookmark) for bookmark in page.bookmarks),
                ))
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
    )


def list_sessions(
    folder: Path,
    *,
    cancel_event: Event | None = None,
    limits: SearchLimits | None = None,
    include_subfolders: bool = False,
) -> SessionSearchResult:
    """List valid saved sessions with page, category and tag summaries."""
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
            if any(
                part in {".quill-trash", ".quill-backups"}
                for part in path.relative_to(folder).parts
            ):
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
    scanned = 0
    for path in files:
        if cancel_event.is_set():
            break
        try:
            with TemporaryDirectory(prefix="quill-scan-library-list-") as temporary:
                pages, _current = read_session(path, Path(temporary))
            categories = sorted({
                str(page.metadata.get("category"))
                for page in pages
                if page.metadata.get("category")
            })
            tags = sorted({tag for page in pages for tag in page.tags})
            details = [f"{len(pages)} page(s)"]
            title = next(
                (page.metadata.get("title") for page in pages if page.metadata.get("title")),
                "",
            )
            author = next(
                (page.metadata.get("author") for page in pages if page.metadata.get("author")),
                "",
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
            hits.append(SessionSearchHit(path, path.name, 0, "; ".join(details)))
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
    )
