"""Project Gutenberg's audiobook shelf, downloaded on request (Radio 4.0.0).

The shelf used to ship inside the station seed; on 2026-12-26 Gutendex answered
503 after 105 seconds and two seed builds staged it empty. Now it comes from
Project Gutenberg's own catalogue file when the listener asks, and these tests
hold the rules: a good download replaces it, a short, failed or cancelled one
keeps it, Safe Mode fetches nothing, and the browse branch shows what is on
disk -- or one row saying the list is not downloaded yet. No network, no wx.
"""

from __future__ import annotations

import csv
import gzip
import io

import pytest

from quill.core.radio import browse_sources, directory_cache, gutenberg_shelf
from quill.core.radio.browse_libraries import GUTENBERG_DOWNLOAD_LABEL, GUTENBERG_NOT_DOWNLOADED
from quill.core.radio.catalog.store import CatalogStore

_FIELDS = ["Text#", "Type", "Issued", "Title", "Language", "Authors", "Subjects", "LoCC",
           "Bookshelves"]  # fmt: skip


def _catalogue(sound: int, text: int = 3) -> bytes:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=_FIELDS)
    writer.writeheader()
    for n in range(sound):
        writer.writerow({
            "Text#": str(1000 + n),
            "Type": "Sound",
            "Title": f"Book {n:04d}",
            "Language": "fr" if n % 10 == 0 else "en",
            "Authors": "Keyhoe, Donald E. (Donald Edward), 1897-1988; Reader [Performer]",
            "Subjects": "Detective and mystery stories" if n % 2 else "Poetry",
            "Bookshelves": "",
        })
    for n in range(text):
        writer.writerow({"Text#": str(n + 1), "Type": "Text", "Title": f"Text {n}"})
    return gzip.compress(out.getvalue().encode("utf-8"))


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "profile"))
    directory_cache.clear()

    def no_network(*_args, **_kwargs):
        raise AssertionError("a test must not reach Project Gutenberg")

    monkeypatch.setattr(gutenberg_shelf, "_read_bounded", no_network)
    yield
    directory_cache.clear()


def _down(_cancelled):
    raise gutenberg_shelf.GutenbergShelfError("Project Gutenberg answered with error 503.")


def test_the_catalogue_yields_only_sound_rows_with_clean_authors() -> None:
    books = gutenberg_shelf.parse_catalogue(_catalogue(3))
    assert [b.book_id for b in books] == ["1000", "1001", "1002"]
    assert books[0].authors == "Keyhoe, Donald E. (Donald Edward), Reader"
    assert books[0].topics == "Poetry"


@pytest.mark.parametrize("data", [b"", b"not gzip", gzip.compress(b"a,b\n1,2\n")])
def test_a_damaged_catalogue_is_an_error_never_an_empty_shelf(data) -> None:
    with pytest.raises(gutenberg_shelf.GutenbergShelfError):
        gutenberg_shelf.parse_catalogue(data)


def test_a_good_download_replaces_the_shelf() -> None:
    first = gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(100))
    assert (first.updated, first.count, first.previous) == (True, 100, 0)
    again = gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(60))
    assert (again.updated, again.count, again.previous) == (True, 60, 100)
    shelf = gutenberg_shelf.load()
    assert shelf is not None and len(shelf.books) == 60


@pytest.mark.parametrize("count", [0, 1, 49])
def test_a_short_download_keeps_the_shelf(count) -> None:
    gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(100))
    before = gutenberg_shelf.shelf_path().read_bytes()
    outcome = gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(count))
    assert not outcome.updated and outcome.previous == 100
    assert "fault on their side" in outcome.reason
    assert gutenberg_shelf.shelf_path().read_bytes() == before


def test_a_failed_download_keeps_the_shelf_and_says_why() -> None:
    gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(100))
    before = gutenberg_shelf.shelf_path().read_bytes()
    outcome = gutenberg_shelf.refresh(fetch=_down)
    assert not outcome.updated and outcome.count == 100
    assert outcome.reason == "Project Gutenberg answered with error 503."
    assert "[QUILL-" not in outcome.reason
    assert gutenberg_shelf.shelf_path().read_bytes() == before


def test_a_cancelled_download_keeps_the_shelf() -> None:
    gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(100))

    def stopped(cancelled):
        assert cancelled() is True
        raise gutenberg_shelf.ShelfCancelled("stopped")

    outcome = gutenberg_shelf.refresh(fetch=stopped, cancelled=lambda: True)
    assert not outcome.updated and outcome.reason == "The download was stopped."
    assert len(gutenberg_shelf.load().books) == 100


def test_safe_mode_fetches_nothing() -> None:
    def fetch(_c):
        raise AssertionError("Safe Mode fetched")

    with pytest.raises(gutenberg_shelf.GutenbergShelfError, match="Safe Mode"):
        gutenberg_shelf.refresh(safe_mode=True, fetch=fetch)
    with pytest.raises(gutenberg_shelf.GutenbergShelfError):
        gutenberg_shelf.recordings(gutenberg_shelf.ShelfBook("1", "B"), safe_mode=True)


def test_not_now_is_remembered() -> None:
    assert not gutenberg_shelf.prompt_declined()
    gutenberg_shelf.remember_declined()
    assert gutenberg_shelf.prompt_declined()


# -- the browse branch --------------------------------------------------------


def test_the_missing_list_is_one_row_that_names_the_command() -> None:
    nodes = browse_sources.browse("gutenberg")
    assert len(nodes) == 1 and nodes[0].is_action
    assert nodes[0].node_id == "gutenbergdownload"
    assert nodes[0].label == GUTENBERG_DOWNLOAD_LABEL
    assert nodes[0].note == GUTENBERG_NOT_DOWNLOADED
    assert "not downloaded yet" in nodes[0].note and "Refresh Audiobook List" in nodes[0].note
    assert browse_sources.browse("gutenbergtopic")[0].node_id == "gutenbergdownload"


def test_the_downloaded_shelf_browses_by_topic_and_language() -> None:
    gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(20))
    root = browse_sources.browse("gutenberg")
    assert root[0].label == "All Audiobooks" and root[0].child_count == 20
    assert len(browse_sources.browse("gutenbergtopic")) == 20
    detective = browse_sources.browse("gutenbergtopic:detective")
    assert len(detective) == 10 and all(n.node_id.startswith("gutenbergbook:") for n in detective)
    assert len(browse_sources.browse("gutenberglang:fr")) == 2


_RDF = b"""<?xml version="1.0" encoding="utf-8"?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
  xmlns:dcterms="http://purl.org/dc/terms/" xmlns:pgterms="http://www.gutenberg.org/2009/pgterms/">
 <pgterms:ebook rdf:about="ebooks/1000">
  <dcterms:hasFormat><pgterms:file rdf:about="https://www.gutenberg.org/files/1000/b.ogg">
   <dcterms:format><rdf:Description><rdf:value>audio/ogg</rdf:value></rdf:Description>
   </dcterms:format></pgterms:file></dcterms:hasFormat>
  <dcterms:hasFormat><pgterms:file rdf:about="https://www.gutenberg.org/files/1000/1000-02.mp3">
   <dcterms:format><rdf:Description><rdf:value>audio/mpeg</rdf:value></rdf:Description>
   </dcterms:format></pgterms:file></dcterms:hasFormat>
  <dcterms:hasFormat><pgterms:file rdf:about="https://www.gutenberg.org/files/1000/1000-01.mp3">
   <dcterms:format><rdf:Description><rdf:value>audio/mpeg</rdf:value></rdf:Description>
   </dcterms:format></pgterms:file></dcterms:hasFormat>
 </pgterms:ebook>
</rdf:RDF>
"""


def test_opening_a_book_lists_its_recordings_in_part_order(monkeypatch) -> None:
    gutenberg_shelf.refresh(fetch=lambda _c: _catalogue(1))
    monkeypatch.setattr(gutenberg_shelf, "_fetch_record", lambda book_id: _RDF)
    leaves = browse_sources.browse("gutenbergbook:1000")
    assert [n.label for n in leaves] == ["Book 0000, part 1 of 2", "Book 0000, part 2 of 2"]
    assert leaves[0].station.stream_url.endswith("1000-01.mp3")

    # The next look-up fails: the cached recordings still answer.
    monkeypatch.setattr(directory_cache, "_MISSES", {})
    monkeypatch.setattr(gutenberg_shelf, "_RECORD_MAX_AGE_SECONDS", 0)
    monkeypatch.setattr(gutenberg_shelf, "_fetch_record", lambda book_id: _down(None))
    assert len(browse_sources.browse("gutenbergbook:1000")) == 2


def test_an_old_seeded_catalog_shelf_no_longer_answers(tmp_path) -> None:
    """A profile catalog imported from a pre-4.0 seed has Gutenberg rows; they
    must not shadow the downloaded shelf (or the not-downloaded row)."""
    store = CatalogStore(tmp_path / "catalog")
    writer = store.begin_generation()
    writer.replace_audiobooks(
        "gutenberg", [("u", "Frozen", "", "", "")], [("u", 0, "Frozen", "https://x/1.mp3")]
    )
    writer.commit()
    try:
        nodes = browse_sources.browse("gutenbergtopic", catalog=store)
    finally:
        store.close()
    assert [n.node_id for n in nodes] == ["gutenbergdownload"]
