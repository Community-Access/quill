"""#4694 rows 25 and 26: Radio browse caches stay bounded, and a source that is
down is not asked again on every expand.

No network and no wx.
"""

from __future__ import annotations

import threading

import pytest

from quill.core.radio import browse_failure, directory_cache

# --- row 25: the last-failure slot --------------------------------------------


def _chained_failure() -> RuntimeError:
    try:
        try:
            raise OSError("socket down")
        except OSError as inner:
            raise RuntimeError("source down") from inner
    except RuntimeError as outer:
        return outer


def test_a_remembered_failure_keeps_no_traceback(monkeypatch) -> None:
    monkeypatch.setattr(browse_failure, "LAST_FAILURE", {})
    error = _chained_failure()
    assert error.__traceback__ is not None and error.__cause__.__traceback__ is not None
    browse_failure.remember_failure(error)
    assert error.__traceback__ is None
    assert error.__cause__.__traceback__ is None
    # ...and the chain that classifies it survives.
    assert browse_failure.last_error_was_network() is True


def test_slots_of_finished_threads_are_dropped(monkeypatch) -> None:
    monkeypatch.setattr(browse_failure, "LAST_FAILURE", {})
    worker = threading.Thread(target=browse_failure.remember_failure, args=(RuntimeError("x"),))
    worker.start()
    worker.join()
    assert len(browse_failure.LAST_FAILURE) == 1
    browse_failure.remember_failure(RuntimeError("here"))
    assert list(browse_failure.LAST_FAILURE) == [threading.get_ident()]


# --- row 25: the LibriVox book cache ------------------------------------------


def _book(book_id: str):
    from quill.core.media.librivox import LibriVoxBook, LibriVoxSection

    return LibriVoxBook(
        book_id=book_id,
        title=f"Book {book_id}",
        sections=(LibriVoxSection(index=0, title="One", url=f"https://x/{book_id}.mp3"),),
    )


def test_the_librivox_book_cache_is_capped(monkeypatch) -> None:
    from quill.core.radio import browse_librivox

    monkeypatch.setattr(browse_librivox, "_LIBRIVOX_BOOKS", {})
    monkeypatch.setattr(browse_librivox, "_MAX_LIBRIVOX_BOOKS", 3)
    browse_librivox._remember_books([_book(str(n)) for n in range(5)])
    assert list(browse_librivox._LIBRIVOX_BOOKS) == ["2", "3", "4"]


def test_a_book_the_cache_let_go_is_fetched_again(monkeypatch) -> None:
    from quill.core.media import librivox
    from quill.core.radio import browse_librivox

    monkeypatch.setattr(browse_librivox, "_LIBRIVOX_BOOKS", {})
    asked: list[str] = []

    def by_id(book_id, **_k):
        asked.append(book_id)
        return _book(book_id)

    monkeypatch.setattr(librivox, "book_by_id", by_id)
    nodes = browse_librivox._browse_librivox_book(["77"], safe_mode=False)
    assert asked == ["77"]
    assert [node.label for node in nodes] == ["One"]
    # Remembered again, so a second open does not refetch.
    browse_librivox._browse_librivox_book(["77"], safe_mode=False)
    assert asked == ["77"]


def test_a_missed_book_is_not_fetched_in_safe_mode(monkeypatch) -> None:
    from quill.core.media import librivox
    from quill.core.radio import browse_librivox

    monkeypatch.setattr(browse_librivox, "_LIBRIVOX_BOOKS", {})
    monkeypatch.setattr(
        librivox, "book_by_id", lambda *_a, **_k: pytest.fail("fetched in Safe Mode")
    )
    with pytest.raises(Exception):  # noqa: B017 - LibriVox's own coded refusal
        browse_librivox._browse_librivox_book(["77"], safe_mode=True)


def test_book_by_id_asks_for_that_one_book() -> None:
    from quill.core.media import librivox

    urls: list[str] = []

    def fetch(url: str) -> bytes:
        urls.append(url)
        return b'{"books": [{"id": "77", "title": "T", "sections": []}]}'

    book = librivox.book_by_id("77", fetch=fetch)
    assert book is not None and book.book_id == "77"
    assert "id=77" in urls[0]
    assert librivox.book_by_id("78", fetch=fetch) is None


# --- row 25: the local-media playlist hint ------------------------------------


def test_the_playlist_hint_is_capped(monkeypatch) -> None:
    from quill.core.radio import browse_local_media

    monkeypatch.setattr(browse_local_media, "PLAYLIST_OF", {})
    monkeypatch.setattr(browse_local_media, "_MAX_PLAYLIST_HINTS", 2)
    for n in range(4):
        browse_local_media._remember_playlist_of(f"path{n}", "p")
    browse_local_media._remember_playlist_of("path2", "q")  # refreshed, so kept
    browse_local_media._remember_playlist_of("path9", "p")
    assert browse_local_media.PLAYLIST_OF == {"path2": "q", "path9": "p"}


# --- row 26: the directory cache backs off a failing source -------------------


@pytest.fixture
def _cache(tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    directory_cache.clear()
    clock = [1000.0]
    monkeypatch.setattr(directory_cache, "_monotonic", lambda: clock[0])
    yield clock
    directory_cache.clear()


def test_a_failing_source_is_not_asked_again_on_every_expand(_cache, monkeypatch) -> None:
    monkeypatch.setattr(browse_failure, "LAST_FAILURE", {})
    calls: list[int] = []

    def boom():
        calls.append(1)
        raise OSError("directory down")

    for _ in range(5):
        got, _age = directory_cache.resolve("down", boom, empty=[])
        assert got == []
        # Still reported as broken, not empty, while it is left alone.
        assert browse_failure.last_error_was_network() is True
    assert len(calls) == 1
    _cache[0] += directory_cache.MISS_BACKOFF_SECONDS
    directory_cache.resolve("down", boom, empty=[])
    assert len(calls) == 2


def test_refresh_asks_again_at_once(_cache) -> None:
    calls: list[int] = []

    def boom():
        calls.append(1)
        raise OSError("down")

    directory_cache.resolve("k", boom, empty=[])
    got, _age = directory_cache.resolve("k", lambda: ["back"], refresh=True)
    assert got == ["back"] and calls == [1]


def test_an_empty_answer_is_remembered_without_overwriting_a_good_entry(_cache) -> None:
    directory_cache.save("k", ["good"])
    calls: list[int] = []

    def empty():
        calls.append(1)
        return []

    for _ in range(3):
        got, age = directory_cache.resolve("k", empty, max_age_seconds=0)
        assert got == ["good"] and age is not None
    assert calls == [1]


def test_an_empty_answer_with_no_entry_answers_empty_without_refetching(_cache) -> None:
    calls: list[int] = []

    def empty():
        calls.append(1)
        return []

    assert directory_cache.resolve("cold", empty)[0] == []
    assert directory_cache.resolve("cold", empty)[0] == []
    assert calls == [1]


def test_a_success_clears_the_backoff(_cache) -> None:
    answers = iter([OSError("down"), ["live"], OSError("down again")])

    def fetch():
        answer = next(answers)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    directory_cache.resolve("k", fetch, empty=[])
    _cache[0] += directory_cache.MISS_BACKOFF_SECONDS
    assert directory_cache.resolve("k", fetch, max_age_seconds=0)[0] == ["live"]
    # A fresh failure after a success is tried, not skipped by the old miss.
    assert directory_cache.resolve("k", fetch, max_age_seconds=0)[0] == ["live"]
    with pytest.raises(StopIteration):
        fetch()
