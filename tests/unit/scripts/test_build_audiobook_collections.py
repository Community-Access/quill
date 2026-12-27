"""The audiobook collection builder: what it picks, and the shape of what it writes.

Two halves. The pure rules (finished English books, one recording of each,
ranked by downloads, titles as people say them) run on made-up catalogue
records. Then the committed output in ``docs/site/collections/audiobooks`` is
checked as the apps will read it: an index whose every row names a real file
whose book count is true, and OPML the app's own reader accepts.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from quill.core.media.librivox import LibriVoxBook, catalog_page
from quill.core.podcasts import audiobook_collections as core
from quill.core.podcasts.opml import parse_opml

_ROOT = Path(__file__).resolve().parents[3]
_SCRIPT = _ROOT / "scripts" / "build_audiobook_collections.py"
_SITE = _ROOT / "docs" / "site" / "collections" / "audiobooks"


@pytest.fixture(scope="module")
def builder() -> Any:
    spec = importlib.util.spec_from_file_location("build_audiobook_collections", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look their module up by name
    spec.loader.exec_module(module)
    return module


def _book(book_id: str, title: str, **extra: Any) -> LibriVoxBook:
    values: dict[str, Any] = {
        "authors": "Lewis Carroll",
        "language": "English",
        "total_seconds": 3600,
        "archive_id": f"item_{book_id}",
        "page_url": f"https://librivox.org/{title.lower().replace(' ', '-')}/",
        "rss_url": f"https://librivox.org/rss/{book_id}",
    }
    values.update(extra)
    return LibriVoxBook(book_id, title, **values)


# -- the rules --------------------------------------------------------------------


def test_only_finished_english_books_one_recording_each_most_downloaded_first(builder) -> None:
    books = [
        _book("1", "Alice's Adventures in Wonderland"),
        _book("2", "Alice's Adventures in Wonderland (version 2)"),
        _book("3", "Alice's Adventures in Wonderland (Dramatic Reading)"),
        _book("4", "Through the Looking-Glass"),
        _book("5", "Alice im Wunderland", language="German"),
        _book("6", "Unfinished", total_seconds=0),
        _book("7", "No Archive", archive_id=""),
        _book("8", "Sylvie and Bruno"),
    ]
    downloads = {"item_1": 10, "item_2": 50, "item_3": 40, "item_4": 30, "item_8": 0}
    chosen = builder.select_books(books, downloads, 10)
    assert [book.book_id for book in chosen] == ["2", "4", "8"]
    assert [book.book_id for book in builder.select_books(books, downloads, 1)] == ["2"]
    limited = builder.select_books(books, downloads, 10, allowed_ids={"4", "8"})
    assert [book.book_id for book in limited] == ["4", "8"]


def test_titles_are_said_the_way_people_say_them(builder) -> None:
    garden = _book(
        "56",
        "Secret Garden (version 2)",
        authors="Frances Hodgson Burnett",
        page_url="https://librivox.org/the-secret-garden-by-frances-hodgson-burnett/",
    )
    assert builder.show_title(garden) == "The Secret Garden, by Frances Hodgson Burnett"
    nobody = _book("9", "Beowulf", authors="")
    assert builder.show_title(nobody) == "Beowulf"


def test_descriptions_are_short_plain_text(builder) -> None:
    raw = (
        "<p>Tom lives in St. Petersburg, Missouri, with his aunt.</p> " + "More words. " * 40
    ) + "(Summary by a volunteer)"
    short = builder.short_description(raw)
    assert short.startswith("Tom lives in St. Petersburg, Missouri, with his aunt.")
    assert "<" not in short and "Summary by" not in short
    assert len(short) <= 240


def test_a_collection_is_written_as_opml_and_indexed(builder, tmp_path: Path) -> None:
    spec = builder.CollectionSpec("tiny", "Tiny", "A tiny collection.", ("Poetry",), 5)
    books = [_book("1", "Poems"), _book("2", "More Poems"), _book("3", "Not Poems")]
    rows = builder.write_collections(
        tmp_path,
        books,
        {"Poetry": {"1", "2"}},
        {"item_1": 5, "item_2": 9},
        date(2026, 12, 26),
        specs=(spec,),
    )
    assert [(row[0].title, row[1]) for row in rows] == [("Tiny", 2)]
    index = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    assert index["collections"] == [
        {
            "id": "tiny",
            "title": "Tiny",
            "description": "A tiny collection.",
            "book_count": 2,
            "file": "tiny.opml",
            "built": "2026-12-26",
        }
    ]
    shows = parse_opml((tmp_path / "tiny.opml").read_text(encoding="utf-8"))
    assert [show.feed_url for show in shows] == [
        "https://librivox.org/rss/2",
        "https://librivox.org/rss/1",
    ]
    assert {tuple(show.folder_path) for show in shows} == {("Tiny",)}


def test_the_catalogue_is_read_without_sections_and_by_genre() -> None:
    asked: list[str] = []

    def fetch(url: str) -> bytes:
        asked.append(url)
        return json.dumps({
            "books": [
                {
                    "id": "56",
                    "title": "Secret Garden",
                    "language": "English",
                    "totaltimesecs": 32905,
                    "url_rss": "https://librivox.org/rss/56",
                    "url_zip_file": "https://archive.org/compress/secret_garden_librivox/x.zip",
                }
            ]
        }).encode()

    books = catalog_page(500, genre="Children's Fiction", fetch=fetch)
    assert "extended" not in asked[0]
    assert "genre=Children%27s%20Fiction" in asked[0] and "offset=500" in asked[0]
    assert books[0].archive_id == "secret_garden_librivox"
    assert books[0].total_seconds == 32905
    assert books[0].rss_url == "https://librivox.org/rss/56"


# -- the committed output ------------------------------------------------------------


def test_the_published_index_names_real_files_with_true_counts() -> None:
    raw = (_SITE / "index.json").read_bytes()
    data = json.loads(raw)
    assert data["version"] == 1
    collections = core.parse_index(raw)
    assert len(collections) == len(data["collections"]) >= 6
    for row in data["collections"]:
        assert set(row) == {"id", "title", "description", "book_count", "file", "built"}
        assert row["description"].endswith(".")
        date.fromisoformat(row["built"])
    for collection in collections:
        text = (_SITE / collection.file_name).read_text(encoding="utf-8")
        shows = parse_opml(text)
        assert len(shows) == collection.book_count, collection.title
        assert 25 <= collection.book_count <= 100, collection.title
        assert all(show.feed_url.startswith("https://librivox.org/rss/") for show in shows)
        assert len({show.feed_url for show in shows}) == len(shows)
        assert {tuple(show.folder_path) for show in shows} == {(collection.title,)}


def test_every_published_file_is_in_the_index() -> None:
    listed = {
        collection.file_name for collection in core.parse_index((_SITE / "index.json").read_bytes())
    }
    on_disk = {path.name for path in _SITE.glob("*.opml")}
    assert on_disk == listed
