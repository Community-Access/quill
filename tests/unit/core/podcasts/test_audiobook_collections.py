"""The audiobook collections core: fetch, keep the last good copy, plan, words."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.podcasts import audiobook_collections as core
from quill.core.podcasts.audiobook_collections import (
    AudiobookCollection,
    AudiobookCollectionsError,
)
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary

INDEX = {
    "version": 1,
    "built": "2026-12-26",
    "collections": [
        {
            "id": "childrens-classics",
            "title": "Children's Classics",
            "description": "Stories for young listeners.",
            "book_count": 3,
            "file": "childrens-classics.opml",
            "built": "2026-12-26",
        },
        {"id": "bad", "title": "Bad", "file": "../escape.opml", "book_count": 1},
        {"id": "untitled", "title": " ", "file": "untitled.opml"},
    ],
}

OPML = """<?xml version="1.0" encoding="utf-8"?>
<opml version="2.0"><head><title>Children's Classics</title></head><body>
<outline text="Children's Classics">
  <outline type="rss" text="The Secret Garden, by Frances Hodgson Burnett"
    xmlUrl="https://librivox.org/rss/56" description="Mary Lennox." language="en"/>
  <outline type="rss" text="Peter Pan, by J. M. Barrie" xmlUrl="https://librivox.org/rss/71"/>
  <outline type="rss" text="Heidi, by Johanna Spyri" xmlUrl="https://librivox.org/rss/90"/>
</outline></body></opml>
"""


class FakeSite:
    """Answers like quillforall.org, or fails, and records every request."""

    def __init__(self, files: dict[str, bytes] | None = None) -> None:
        self.files = files if files is not None else {}
        self.requests: list[str] = []
        self.down = False

    def __call__(self, url: str) -> bytes:
        self.requests.append(url)
        if self.down:
            raise OSError("the network is down")
        name = url.removeprefix(core.BASE_URL)
        if name not in self.files:
            raise OSError(f"404 {name}")
        return self.files[name]


@pytest.fixture
def site() -> FakeSite:
    return FakeSite({
        "index.json": json.dumps(INDEX).encode(),
        "childrens-classics.opml": OPML.encode(),
    })


def _classics() -> AudiobookCollection:
    return AudiobookCollection(
        "childrens-classics", "Children's Classics", "Stories.", 3, "childrens-classics.opml"
    )


# -- the index -------------------------------------------------------------------


def test_parse_index_keeps_only_safe_titled_rows() -> None:
    rows = core.parse_index(json.dumps(INDEX))
    assert [row.file_name for row in rows] == ["childrens-classics.opml"]
    assert rows[0].book_count == 3
    assert rows[0].label == "Children's Classics, 3 books. Stories for young listeners."


@pytest.mark.parametrize("raw", ["not json", "[]", '{"collections": []}', '{"collections": 3}'])
def test_parse_index_refuses_an_index_with_nothing_usable(raw: str) -> None:
    with pytest.raises(AudiobookCollectionsError):
        core.parse_index(raw)


def test_load_index_fetches_and_keeps_a_copy(site: FakeSite, tmp_path: Path) -> None:
    index = core.load_index(fetch=site, cache=tmp_path)
    assert not index.from_cache
    assert index.collections[0].title == "Children's Classics"
    assert site.requests == [core.BASE_URL + "index.json"]
    assert (tmp_path / "index.json").read_bytes() == site.files["index.json"]


def test_load_index_failure_keeps_the_last_good_copy(site: FakeSite, tmp_path: Path) -> None:
    core.load_index(fetch=site, cache=tmp_path)
    site.down = True
    index = core.load_index(fetch=site, cache=tmp_path)
    assert index.from_cache
    assert index.collections[0].title == "Children's Classics"


def test_a_broken_index_never_replaces_a_good_one(site: FakeSite, tmp_path: Path) -> None:
    core.load_index(fetch=site, cache=tmp_path)
    good = (tmp_path / "index.json").read_bytes()
    site.files["index.json"] = b"<html>an error page</html>"
    index = core.load_index(fetch=site, cache=tmp_path)
    assert index.from_cache
    assert (tmp_path / "index.json").read_bytes() == good


def test_load_index_failure_with_no_copy_says_so(site: FakeSite, tmp_path: Path) -> None:
    site.down = True
    with pytest.raises(AudiobookCollectionsError, match="could not be reached"):
        core.load_index(fetch=site, cache=tmp_path)


def test_safe_mode_fetches_nothing(site: FakeSite, tmp_path: Path) -> None:
    core.load_index(fetch=site, cache=tmp_path)
    site.requests.clear()
    with pytest.raises(AudiobookCollectionsError, match="Safe Mode"):
        core.load_index(safe_mode=True, fetch=site, cache=tmp_path)
    with pytest.raises(AudiobookCollectionsError, match="Safe Mode"):
        core.load_collection(_classics(), safe_mode=True, fetch=site, cache=tmp_path)
    assert site.requests == []


def test_the_cache_is_machine_local(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr("quill.core.paths.machine_local_dir", lambda: tmp_path)
    assert core.cache_dir() == tmp_path / "audiobook-collections"


# -- one collection --------------------------------------------------------------


def test_load_collection_fetches_and_keeps_a_copy(site: FakeSite, tmp_path: Path) -> None:
    loaded = core.load_collection(_classics(), fetch=site, cache=tmp_path)
    assert not loaded.from_cache
    assert "librivox.org/rss/56" in loaded.opml_text
    assert (tmp_path / "childrens-classics.opml").exists()


def test_load_collection_failure_keeps_the_last_good_copy(site: FakeSite, tmp_path: Path) -> None:
    core.load_collection(_classics(), fetch=site, cache=tmp_path)
    site.down = True
    loaded = core.load_collection(_classics(), fetch=site, cache=tmp_path)
    assert loaded.from_cache
    assert "librivox.org/rss/71" in loaded.opml_text


def test_an_empty_collection_is_not_kept(site: FakeSite, tmp_path: Path) -> None:
    site.files["childrens-classics.opml"] = b"<opml version='2.0'><body/></opml>"
    with pytest.raises(AudiobookCollectionsError):
        core.load_collection(_classics(), fetch=site, cache=tmp_path)
    assert not (tmp_path / "childrens-classics.opml").exists()


def test_a_collection_with_a_path_in_its_name_is_never_fetched(
    site: FakeSite, tmp_path: Path
) -> None:
    sneaky = AudiobookCollection("x", "X", "", 1, "../../settings.opml")
    with pytest.raises(AudiobookCollectionsError):
        core.load_collection(sneaky, fetch=site, cache=tmp_path)
    assert site.requests == []


def test_the_egress_site_refuses_any_other_address() -> None:
    with pytest.raises(AudiobookCollectionsError):
        core._fetch("https://example.com/index.json")


# -- subscribing -----------------------------------------------------------------


def _library_following_peter_pan() -> PodcastLibrary:
    library = PodcastLibrary()
    library.shows.append(
        PodcastShow(id="pp", title="Peter Pan", feed_url="http://librivox.org/rss/71/")
    )
    return library


def test_plan_and_add_skip_books_already_followed() -> None:
    library = _library_following_peter_pan()
    plan = core.plan_collection(library, OPML)
    assert len(plan.new) == 2
    assert len(plan.duplicates_in_library) == 1
    added = core.add_planned(library, plan)
    assert [show.title for show in added] == [
        "The Secret Garden, by Frances Hodgson Burnett",
        "Heidi, by Johanna Spyri",
    ]
    assert all(show.settings is not None for show in added)
    assert all(show.settings.playback_mode == "stream" for show in added)  # type: ignore[union-attr]
    folder = library.find_or_create_folder_path([core.AUDIOBOOKS_FOLDER, "Children's Classics"])
    assert {show.folder_id for show in added} == {folder}
    # Peter Pan stays exactly where it was.
    assert library.find_show("pp").folder_id is None  # type: ignore[union-attr]
    assert len(library.shows) == 3


def test_adding_twice_adds_nothing_the_second_time() -> None:
    library = PodcastLibrary()
    core.add_planned(library, core.plan_collection(library, OPML))
    again = core.plan_collection(library, OPML)
    assert again.new == []
    assert core.add_planned(library, again) == []
    assert core.nothing_new_line(_classics(), again) == (
        "You already have all 3 audiobooks from Children's Classics."
    )


# -- the words -------------------------------------------------------------------


def test_the_question_and_the_outcome() -> None:
    plan = core.plan_collection(_library_following_peter_pan(), OPML)
    question = core.confirm_question(_classics(), plan)
    assert question == (
        "Add 2 audiobooks from Children's Classics? Each book becomes a podcast in "
        "Audiobooks, under Children's Classics, and plays without downloading. "
        "1 is already in your list and is skipped."
    )
    assert core.outcome_line(_classics(), 48, 2) == (
        "Added 48 audiobooks from Children's Classics. 2 were already in your list."
    )
    assert core.outcome_line(_classics(), 1, 1) == (
        "Added 1 audiobook from Children's Classics. 1 was already in your list."
    )
    assert core.outcome_line(_classics(), 3, 0) == "Added 3 audiobooks from Children's Classics."
