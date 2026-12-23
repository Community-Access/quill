"""Search and List all use the library index, and fall back to the files (#5103).

The index (``library.sqlite3``) used to be built and checked but never read. Now
search and listing read it when it agrees with every file they visit, and read the
session files when it is missing, from an older version, out of date, or broken.
Both paths must give exactly the same results, so each test runs both.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from PIL import Image

from quill.io.scanning import session_library
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import write_session
from quill.io.scanning.session_library import (
    INDEX_NAME,
    SearchLimits,
    SessionLibraryIndex,
    list_sessions,
    search_sessions,
)


def page(tmp_path: Path, corrected: str, **fields) -> ScanPage:
    image = tmp_path / f"image-{abs(hash(corrected))}.png"
    Image.new("RGB", (4, 3), "white").save(image)
    made = ScanPage(image, corrected=corrected)
    for name, value in fields.items():
        setattr(made, name, value)
    return made


@pytest.fixture
def library(tmp_path):
    folder = tmp_path / "library"
    (folder / "nested").mkdir(parents=True)
    write_session(
        folder / "bills.qscan",
        [
            page(tmp_path, "Consumers Energy\nAmount due $84.12", tags=("Utilities",)),
            page(tmp_path, "Nothing to see", metadata={"category": "Bills"}),
            page(tmp_path, "ÉNERGIE straße 5 and the Energy co-op"),
        ],
        0,
    )
    write_session(folder / "letters.qscan", [page(tmp_path, "Dear Anna, energy is cheap")], 0)
    write_session(folder / "nested" / "deep.qscan", [page(tmp_path, "deep energy page")], 0)
    (folder / "broken.qscan").write_bytes(b"not a session")
    return folder


def rebuild(folder: Path) -> int:
    index = SessionLibraryIndex(folder / INDEX_NAME)
    try:
        return index.rebuild()
    finally:
        index.close()


def shape(result):
    return (
        [(hit.path, hit.filename, hit.page_number, hit.excerpt) for hit in result.hits],
        list(result.errors),
        result.scanned_files,
        result.cancelled,
        result.truncated,
    )


def never_read(monkeypatch):
    """Fail the test if a session file is opened: the index must answer alone."""

    def refuse(*_args, **_kwargs):
        raise AssertionError("a session file was read although the index agrees")

    monkeypatch.setattr(session_library, "read_session", refuse)


QUERIES = ("energy", "STRASSE", "$84", "utilities", "category: bills", "a", "no such words")


@pytest.mark.parametrize("subfolders", [False, True])
def test_an_agreeing_index_answers_search_with_the_files_results(library, monkeypatch, subfolders):
    from_files = {
        query: search_sessions(library, query, include_subfolders=subfolders, use_index=False)
        for query in QUERIES
    }
    assert rebuild(library) == 3  # the broken file is kept with its reason, not counted
    never_read(monkeypatch)
    for query in QUERIES:
        indexed = search_sessions(library, query, include_subfolders=subfolders)
        assert indexed.used_index, query
        assert not from_files[query].used_index
        assert shape(indexed) == shape(from_files[query]), query


@pytest.mark.parametrize("subfolders", [False, True])
def test_an_agreeing_index_answers_list_all_like_the_files(library, monkeypatch, subfolders):
    from_files = list_sessions(library, include_subfolders=subfolders, use_index=False)
    rebuild(library)
    never_read(monkeypatch)
    indexed = list_sessions(library, include_subfolders=subfolders)
    assert indexed.used_index
    assert shape(indexed) == shape(from_files)
    assert any("Could not validate" in error.message for error in indexed.errors)


def test_the_limits_apply_the_same_way_to_the_index(library, monkeypatch):
    limits = SearchLimits(max_files=1, max_results=1, max_excerpt_length=8)
    from_files = search_sessions(library, "energy", limits=limits, use_index=False)
    rebuild(library)
    never_read(monkeypatch)
    indexed = search_sessions(library, "energy", limits=limits)
    assert indexed.used_index and indexed.truncated
    assert shape(indexed) == shape(from_files)


def test_without_an_index_the_files_are_read(library):
    result = search_sessions(library, "energy")
    assert not result.used_index and result.hits
    assert not (library / INDEX_NAME).exists(), "searching never creates an index"


def test_a_changed_file_makes_the_search_read_the_files(library):
    rebuild(library)
    letters = library / "letters.qscan"
    write_session(letters, [page(letters.parent.parent, "Dear Anna, energy went up")], 0)
    stamp = letters.stat()
    os.utime(letters, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 5_000_000_000))
    result = search_sessions(library, "went up")
    assert not result.used_index
    assert [(hit.filename, hit.page_number) for hit in result.hits] == [("letters.qscan", 1)]
    assert shape(result) == shape(search_sessions(library, "went up", use_index=False))


def test_a_new_file_makes_the_search_read_the_files(library):
    rebuild(library)
    write_session(library / "zebra.qscan", [page(library.parent, "a new energy page")], 0)
    result = search_sessions(library, "new energy")
    assert not result.used_index
    assert [hit.filename for hit in result.hits] == ["zebra.qscan"]


def test_a_damaged_index_makes_the_search_read_the_files(library):
    rebuild(library)
    for leftover in library.glob(INDEX_NAME + "-*"):
        leftover.unlink()
    (library / INDEX_NAME).write_bytes(b"this is not a database")
    result = search_sessions(library, "energy")
    assert not result.used_index
    assert shape(result) == shape(search_sessions(library, "energy", use_index=False))


def test_an_index_from_the_older_version_is_not_read_but_rebuilt(library):
    import sqlite3

    connection = sqlite3.connect(library / INDEX_NAME)
    connection.execute("CREATE TABLE sessions (path TEXT PRIMARY KEY, filename TEXT)")
    connection.commit()
    connection.close()
    assert not search_sessions(library, "energy").used_index
    assert rebuild(library) == 3
    assert search_sessions(library, "energy").used_index


def test_the_index_check_and_its_own_search_agree_with_the_files(library):
    rebuild(library)
    index = SessionLibraryIndex(library / INDEX_NAME)
    try:
        report = index.integrity()
        assert report["missing"] == () and report["stale"] == () and report["orphaned"] == ()
        assert index.search("UTILITIES") == ((str(library / "bills.qscan"), "bills.qscan"),)
    finally:
        index.close()
