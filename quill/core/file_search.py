from __future__ import annotations

from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

from quill.core.list_search import QueryNode, QueryTerm, parse_query
from quill.core.search import SearchOptions, find_matches, replace_all
from quill.core.storage import write_text_atomic


@dataclass(frozen=True, slots=True)
class FileSearchLineMatch:
    line_number: int
    text: str
    match_count: int


@dataclass(frozen=True, slots=True)
class FileSearchEntry:
    path: Path
    match_count: int
    lines: tuple[FileSearchLineMatch, ...]


@dataclass(frozen=True, slots=True)
class FileSearchReport:
    root: Path
    pattern: str
    query: str
    options: SearchOptions
    entries: tuple[FileSearchEntry, ...]
    scanned_files: int
    total_matches: int


@dataclass(frozen=True, slots=True)
class FileReplaceEntry:
    path: Path
    match_count: int
    replacement_count: int


@dataclass(frozen=True, slots=True)
class FileReplaceReport:
    root: Path
    pattern: str
    query: str
    replacement: str
    options: SearchOptions
    entries: tuple[FileReplaceEntry, ...]
    scanned_files: int
    total_matches: int
    total_replacements: int
    #: Files that matched but could not be written, with the reason (#4694 row 11).
    #: Every other file's change stands: each is written on its own, atomically.
    failures: tuple[tuple[Path, str], ...] = ()


def search_files(
    root: Path,
    pattern: str,
    query: str,
    options: SearchOptions | None = None,
    *,
    encoding: str = "utf-8",
    progress: Callable[[str, int, int], None] | None = None,
) -> FileSearchReport:
    options = options or SearchOptions()
    entries: list[FileSearchEntry] = []
    total_matches = 0
    files = _iter_matching_files(root, pattern)
    scanned_files = len(files)
    for index, path in enumerate(files, start=1):
        if progress is not None:
            progress(str(path), index, scanned_files)
        try:
            text, _line_ending = _read_text(path, encoding)
        except (UnicodeDecodeError, OSError):
            continue  # a binary or differently-encoded file is not a match, not a crash
        matches = find_matches(text, query, options)
        if not matches:
            continue
        line_matches = _group_matches_by_line(text, matches)
        entries.append(
            FileSearchEntry(
                path=path,
                match_count=len(matches),
                lines=line_matches,
            )
        )
        total_matches += len(matches)
    return FileSearchReport(
        root=root,
        pattern=pattern,
        query=query,
        options=options,
        entries=tuple(entries),
        scanned_files=scanned_files,
        total_matches=total_matches,
    )


def replace_files(
    root: Path,
    pattern: str,
    query: str,
    replacement: str,
    options: SearchOptions | None = None,
    *,
    encoding: str = "utf-8",
    progress: Callable[[str, int, int], None] | None = None,
) -> FileReplaceReport:
    options = options or SearchOptions()
    entries: list[FileReplaceEntry] = []
    total_matches = 0
    total_replacements = 0
    failures: list[tuple[Path, str]] = []
    files = _iter_matching_files(root, pattern)
    scanned_files = len(files)
    for index, path in enumerate(files, start=1):
        if progress is not None:
            progress(str(path), index, scanned_files)
        try:
            text, line_ending = _read_text(path, encoding)
        except (UnicodeDecodeError, OSError):
            continue  # never touch (or abort over) a file that cannot be read as text
        matches = find_matches(text, query, options)
        if not matches:
            continue
        updated_text, replacement_count = replace_all(text, query, replacement, options)
        try:
            _write_text(path, updated_text, encoding, line_ending)
        except (OSError, UnicodeEncodeError) as exc:
            # One read-only or locked file must not abort the batch after the
            # files before it were already rewritten (#4694 row 11).
            failures.append((path, getattr(exc, "strerror", None) or str(exc)))
            continue
        entries.append(
            FileReplaceEntry(
                path=path,
                match_count=len(matches),
                replacement_count=replacement_count,
            )
        )
        total_matches += len(matches)
        total_replacements += replacement_count
    return FileReplaceReport(
        root=root,
        pattern=pattern,
        query=query,
        replacement=replacement,
        options=options,
        entries=tuple(entries),
        scanned_files=scanned_files,
        total_matches=total_matches,
        total_replacements=total_replacements,
        failures=tuple(failures),
    )


def render_search_report(report: FileSearchReport, mode: str) -> str:
    header = [
        "Search in Files",
        f"Root: {report.root}",
        f"Pattern: {report.pattern}",
        f"Query: {report.query}",
        f"Scanned files: {report.scanned_files}",
        f"Total matches: {report.total_matches}",
        "",
    ]
    body: list[str] = []
    if not report.entries:
        body.append("No matches found.")
        return "\n".join(header + body)

    for entry in report.entries:
        if mode == "filenames":
            body.append(str(entry.path))
            continue
        if mode == "counts":
            body.append(f"{entry.path}: {entry.match_count}")
            continue
        if mode == "filenames_lines_counts":
            body.append(f"{entry.path}: {entry.match_count}")
            for line in entry.lines:
                body.append(
                    f"  Line {line.line_number} ({line.match_count} match(es)): {line.text}"
                )
            body.append("")
            continue
        body.append(f"{entry.path}: {entry.match_count}")
        for line in entry.lines:
            body.append(f"  Line {line.line_number} ({line.match_count} match(es)): {line.text}")
        body.append("")
    return "\n".join(header + body).rstrip()


def render_replace_preview(report: FileSearchReport, replacement: str) -> str:
    lines = [
        "Replace Across Files Preview",
        f"Root: {report.root}",
        f"Pattern: {report.pattern}",
        f"Query: {report.query}",
        f"Replacement: {replacement}",
        f"Files with matches: {len(report.entries)}",
        f"Total matches: {report.total_matches}",
        "",
    ]
    if not report.entries:
        lines.append("No matches found.")
        return "\n".join(lines)
    for entry in report.entries:
        lines.append(f"{entry.path}: {entry.match_count}")
        for line in entry.lines[:10]:
            lines.append(f"  Line {line.line_number}: {line.text}")
        if len(entry.lines) > 10:
            lines.append(f"  ...and {len(entry.lines) - 10} more line(s)")
        lines.append("")
    return "\n".join(lines).rstrip()


def render_replace_report(report: FileReplaceReport) -> str:
    lines = [
        "Replace Across Files",
        f"Root: {report.root}",
        f"Pattern: {report.pattern}",
        f"Query: {report.query}",
        f"Replacement: {report.replacement}",
        f"Scanned files: {report.scanned_files}",
        f"Files changed: {len(report.entries)}",
        f"Total matches: {report.total_matches}",
        f"Total replacements: {report.total_replacements}",
        "",
    ]
    if report.failures:
        lines.insert(-1, f"Files not changed (could not be written): {len(report.failures)}")
    if not report.entries:
        lines.append("No files were changed.")
    for entry in report.entries:
        lines.append(f"{entry.path}: {entry.replacement_count} replacement(s)")
    for path, reason in report.failures:
        lines.append(f"{path}: not changed, {reason}")
    return "\n".join(lines).rstrip()


def _iter_matching_files(root: Path, pattern: str) -> list[Path]:
    root = root.expanduser()
    wildcard = pattern.strip() or "*"
    if root.is_file():
        return [root]
    if not root.exists():
        raise FileNotFoundError(f"Starting folder not found: {root}")
    if not uses_file_pattern_query(wildcard):
        return [path for path in root.rglob(wildcard) if path.is_file()]
    query = parse_query(wildcard)
    if query is None:
        return [path for path in root.rglob("*") if path.is_file()]
    found: list[Path] = []
    for path in root.rglob("*"):
        if path.is_file() and file_pattern_matches(query, path, root):
            found.append(path)
    return found


#: The file pattern is already a glob, so ``*`` and ``?`` keep their glob
#: meaning; only these turn it into a query of globs (quill.core.list_search).
_FILE_PATTERN_QUERY_CHARACTERS = frozenset('&|!"')


def uses_file_pattern_query(pattern: str) -> bool:
    """True when a file pattern combines globs (``*.md | *.txt``, ``!*.bak``)."""
    return any(char in _FILE_PATTERN_QUERY_CHARACTERS for char in pattern)


def file_pattern_matches(query: QueryNode, path: Path, root: Path) -> bool:
    """Does *path* satisfy a file-pattern query? Each term is a whole-name glob.

    Case is ignored. A term holding a slash is matched against the path below
    *root* instead of the bare name (``docs/*.md``); a quoted term is one exact
    file name, with ``*`` and ``?`` taken literally.
    """
    name = path.name.casefold()
    try:
        relative = path.relative_to(root).as_posix().casefold()
    except ValueError:
        relative = name

    def term_test(term: QueryTerm) -> bool:
        text = term.text.replace("\\", "/")
        target = relative if "/" in text else name
        if term.exact:
            return target == text
        return fnmatchcase(target, text)

    return query.test(term_test)


#: Larger files are skipped by Search and Replace in Files: reading each one
#: whole would hold it in memory, and a file past the editor's own 50 MB
#: GATE-PERF ceiling is not text a person edits this way (#4694 row 11).
MAX_SEARCH_FILE_BYTES = 50 * 1024 * 1024


def _read_text(path: Path, encoding: str) -> tuple[str, str]:
    """*path*'s text and line ending; ``OSError`` for a file too large or binary."""
    if path.stat().st_size > MAX_SEARCH_FILE_BYTES:
        raise OSError(f"{path.name} is larger than Search in Files reads.")
    with path.open("r", encoding=encoding, newline="") as file_handle:
        text = file_handle.read()
    if "\x00" in text:  # it decoded, but a NUL means a binary file
        raise OSError(f"{path.name} is a binary file.")
    return text, _detect_line_ending(text)


def _write_text(path: Path, text: str, encoding: str, line_ending: str) -> None:
    if line_ending == _MIXED:
        # Keep each line's own ending: normalising to one style would rewrite
        # lines the replacement never touched (#4694 row 11).
        write_text_atomic(path, text, encoding=encoding, newline="")
        return
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    if line_ending == "\r\n":
        normalized = normalized.replace("\n", "\r\n")
    elif line_ending == "\r":
        normalized = normalized.replace("\n", "\r")
    write_text_atomic(path, normalized, encoding=encoding, newline="")


def _group_matches_by_line(
    text: str, matches: list[tuple[int, int]]
) -> tuple[FileSearchLineMatch, ...]:
    spans = _line_spans(text)
    # PERF-14: precompute line-start offsets once and resolve each match with a
    # binary search instead of a per-match linear scan, so grouping M matches over
    # L lines stays O(M log L) rather than O(M * L) on large files.
    line_starts = [start for start, _end, _line in spans]
    grouped: dict[int, list[tuple[int, int]]] = {}
    for start, end in matches:
        line_number = _line_number_for_position(line_starts, start)
        grouped.setdefault(line_number, []).append((start, end))
    line_matches: list[FileSearchLineMatch] = []
    for line_number in sorted(grouped):
        start, end, line_text = spans[line_number - 1]
        line_matches.append(
            FileSearchLineMatch(
                line_number=line_number,
                text=line_text.rstrip("\r\n"),
                match_count=len(grouped[line_number]),
            )
        )
    return tuple(line_matches)


def _line_spans(text: str) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    start = 0
    for line in text.splitlines(keepends=True):
        end = start + len(line)
        spans.append((start, end, line))
        start = end
    if not spans:
        spans.append((0, 0, ""))
    return spans


def _line_number_for_position(line_starts: list[int], position: int) -> int:
    if not line_starts:
        return 1
    index = bisect_right(line_starts, position)
    return max(1, min(index, len(line_starts)))


_MIXED = "mixed"


def _detect_line_ending(text: str) -> str:
    """The file's one line ending, or ``_MIXED`` when it uses more than one."""
    crlf = text.count("\r\n")
    bare_cr = text.count("\r") - crlf
    bare_lf = text.count("\n") - crlf
    if sum(1 for count in (crlf, bare_cr, bare_lf) if count) > 1:
        return _MIXED
    if crlf:
        return "\r\n"
    if bare_cr:
        return "\r"
    return "\n"
