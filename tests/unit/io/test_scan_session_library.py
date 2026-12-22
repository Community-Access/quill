from __future__ import annotations

from pathlib import Path
from threading import Event

import pytest
from PIL import Image

from quill.io.scanning import session_library
from quill.io.scanning.document import ScanPage
from quill.io.scanning.session import write_session
from quill.io.scanning.session_library import SearchLimits, search_sessions


def save_session(path: Path, pages: list[ScanPage]) -> None:
    write_session(path, pages, 0)


def page(tmp_path: Path, name: str, original: str, corrected: str) -> ScanPage:
    image = tmp_path / name
    Image.new("RGB", (4, 3), "white").save(image)
    return ScanPage(image, original=original, corrected=corrected)


def test_search_uses_corrected_text_and_returns_page_excerpt_without_writing_sources(tmp_path):
    folder = tmp_path / "saved"
    folder.mkdir()
    session = folder / "letters.qscan"
    save_session(
        session,
        [
            page(tmp_path, "one.png", "original-only wording", "a corrected page"),
            page(tmp_path, "two.png", "another original", "A corrected meadow phrase appears."),
        ],
    )
    before = session.read_bytes()

    result = search_sessions(folder, "CORRECTED MEADOW")

    assert [(hit.filename, hit.page_number) for hit in result.hits] == [("letters.qscan", 2)]
    assert "corrected meadow phrase" in result.hits[0].excerpt.casefold()
    assert not search_sessions(folder, "original-only").hits
    assert session.read_bytes() == before
    assert result.scanned_files == 1
    assert result.errors == ()


def test_metadata_tags_and_bookmarks_are_searchable(tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    found = page(tmp_path, "metadata.png", "", "ordinary text")
    found.tags = ("Invoice", "April")
    found.metadata = {"category": "Utilities"}
    found.bookmarks = ("Due review",)
    save_session(folder / "metadata.qscan", [found])

    for query in ("invoice", "utilities", "due review"):
        result = search_sessions(folder, query)
        assert len(result.hits) == 1
        assert result.hits[0].filename == "metadata.qscan"


def test_casefold_matching_keeps_excerpt_offsets_in_the_original_text(tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    save_session(
        folder / "unicode.qscan",
        [page(tmp_path, "unicode.png", "", "An example Straße appears on this page.")],
    )

    result = search_sessions(folder, "STRASSE")

    assert len(result.hits) == 1
    assert "Straße" in result.hits[0].excerpt


def test_bad_files_are_reported_beside_successful_search_results(tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    (folder / "broken.qscan").write_bytes(b"not a session")
    valid = folder / "good.qscan"
    save_session(valid, [page(tmp_path, "page.png", "", "needle in corrected text")])

    result = search_sessions(folder, "needle")

    assert [hit.filename for hit in result.hits] == ["good.qscan"]
    assert len(result.errors) == 1
    assert result.errors[0].filename == "broken.qscan"
    assert "Could not validate or read" in result.errors[0].message


def test_search_is_cancellable_and_file_and_result_limits_are_reported(tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    for name in ("a.qscan", "b.qscan"):
        save_session(folder / name, [page(tmp_path, name + ".png", "", "needle")])

    cancelled = Event()
    cancelled.set()
    result = search_sessions(folder, "needle", cancel_event=cancelled)
    assert result.cancelled
    assert result.scanned_files == 0
    assert result.hits == ()

    limited = search_sessions(
        folder,
        "needle",
        limits=SearchLimits(max_files=1, max_results=1),
    )
    assert limited.truncated
    assert len(limited.hits) == 1
    assert any("limited to 1 session files" in error.message for error in limited.errors)
    assert any("Result limit reached" in error.message for error in limited.errors)


def test_search_cancellation_is_checked_after_session_validation(monkeypatch, tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    save_session(folder / "one.qscan", [page(tmp_path, "one.png", "", "needle")])
    cancel_event = Event()
    read = session_library.read_session

    def cancel_after_read(path, destination):
        pages, current = read(path, destination)
        cancel_event.set()
        return pages, current

    monkeypatch.setattr(session_library, "read_session", cancel_after_read)

    result = search_sessions(folder, "needle", cancel_event=cancel_event)

    assert result.cancelled
    assert result.scanned_files == 1
    assert result.hits == ()


def test_individual_file_size_limit_is_explicit(tmp_path):
    folder = tmp_path / "library"
    folder.mkdir()
    save_session(folder / "one.qscan", [page(tmp_path, "one.png", "", "needle")])

    result = search_sessions(
        folder,
        "needle",
        limits=SearchLimits(max_file_bytes=1),
    )

    assert result.scanned_files == 0
    assert result.hits == ()
    assert "file limit" in result.errors[0].message


def test_search_reports_unavailable_folder_and_rejects_empty_or_long_queries(tmp_path):
    missing = search_sessions(tmp_path / "missing", "word")
    assert missing.errors[0].message == "The selected folder is unavailable."

    with pytest.raises(ValueError, match="Enter a word"):
        search_sessions(tmp_path, "  ")
    with pytest.raises(ValueError, match="limited to"):
        search_sessions(tmp_path, "long query", limits=SearchLimits(max_query_length=4))


def test_library_index_rebuild_and_search(tmp_path):
    from quill.io.scanning.session_library import SessionLibraryIndex

    folder = tmp_path / "library"
    folder.mkdir()
    found = page(tmp_path, "indexed.png", "", "A searchable indexed page")
    found.tags = ("Utilities",)
    save_session(folder / "indexed.qscan", [found])
    index = SessionLibraryIndex(folder / "library.sqlite3")
    try:
        assert index.rebuild() == 1
        assert index.search("utilities") == ((str(folder / "indexed.qscan"), "indexed.qscan"),)
    finally:
        index.close()


def test_search_can_include_subfolders(tmp_path):
    folder = tmp_path / "library"
    nested = folder / "letters"
    nested.mkdir(parents=True)
    save_session(nested / "nested.qscan", [page(tmp_path, "nested.png", "", "nested phrase")])

    direct = search_sessions(folder, "nested phrase")
    recursive = search_sessions(folder, "nested phrase", include_subfolders=True)

    assert direct.hits == ()
    assert [(hit.filename, hit.page_number) for hit in recursive.hits] == [("nested.qscan", 1)]


def test_list_sessions_reports_document_state(tmp_path):
    from quill.io.scanning.session_library import list_sessions

    folder = tmp_path / "library"
    folder.mkdir()
    found = page(tmp_path, "listed.png", "", "corrected")
    found.metadata = {"category": "Letters"}
    found.tags = ("Personal",)
    save_session(folder / "listed.qscan", [found])

    listed = list_sessions(folder)
    assert listed.scanned_files == 1
    assert listed.hits[0].page_number == 0
    assert "1 page" in listed.hits[0].excerpt
    assert "Letters" in listed.hits[0].excerpt
    assert "Personal" in listed.hits[0].excerpt
