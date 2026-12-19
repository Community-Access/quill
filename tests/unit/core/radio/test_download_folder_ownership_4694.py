"""#4694 rows 27 and 28: Remove All Downloads takes only its own show's files,
and Radio's download folder names stay legal on Windows.

Row 27 is a fix on main, not a verified pass of the Radio 4.0 release
candidate: #3390's evidence and the release-gate check (#4450) still stand on
their own.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import load_library, new_id, save_library
from quill.core.radio import download_cleanup, download_prefs


def _prefs_rooted(tmp_path: Path) -> None:
    download_prefs.save(tmp_path, download_prefs.DownloadPrefs(root=str(tmp_path / "dl")))


def _follow(tmp_path: Path, title: str, episodes: list[str], *, feed: str = "") -> None:
    library = load_library(tmp_path)
    show = PodcastShow(id=new_id(), title=title, feed_url=feed or f"https://f.example/{new_id()}")
    show.episodes = [
        PodcastEpisode(guid=name, title=name, audio_url=f"https://cdn.example/{name}.mp3")
        for name in episodes
    ]
    library.shows.append(show)
    save_library(tmp_path, library)


def _planned_folder(tmp_path: Path, title: str) -> Path:
    """Where Download All files *title*'s episodes (the writer's own rule)."""
    prefs = download_prefs.load(tmp_path)
    return download_prefs.plan_destination(
        prefs, source="Subscribed Podcasts", work=title or "Podcast"
    )


# --- row 27 ----------------------------------------------------------------------


def test_cleanup_looks_where_a_symbol_only_title_was_filed(tmp_path: Path) -> None:
    _prefs_rooted(tmp_path)
    _follow(tmp_path, "+++", ["One"])
    folder = _planned_folder(tmp_path, "+++")
    assert download_cleanup.show_download_dir(tmp_path, "+++") == folder
    folder.mkdir(parents=True)
    (folder / "One.mp3").write_bytes(b"x")
    assert download_cleanup.downloaded_file_count(tmp_path, "+++") == 1
    assert download_cleanup.remove_show_downloads(tmp_path, "+++").startswith("Removed 1 ")


@pytest.mark.parametrize(
    ("mine", "theirs"),
    [
        ("C++ Weekly", "C Weekly"),  # '+' is stripped: both file under "C Weekly"
        ("+++", "???"),  # symbol-only titles all file under "Podcast"
    ],
)
def test_a_shared_folder_keeps_the_other_shows_files(tmp_path: Path, mine, theirs) -> None:
    _prefs_rooted(tmp_path)
    _follow(tmp_path, mine, ["Mine A", "Mine B", "Same Name"])
    _follow(tmp_path, theirs, ["Theirs A", "Same Name"])
    folder = _planned_folder(tmp_path, mine)
    assert folder == _planned_folder(tmp_path, theirs), "the premise: one shared folder"
    folder.mkdir(parents=True)
    for name in (
        "Mine A.mp3",
        "Mine B.mp3.part",
        "Mine A.mp3.licence.txt",
        "Theirs A.mp3",
        "Same Name.mp3",  # either show could have written it: not taken
        "hand made.txt",  # nobody's episode: not taken
    ):
        (folder / name).write_bytes(b"x")

    assert download_cleanup.downloaded_file_count(tmp_path, mine) == 3
    spoken = download_cleanup.remove_show_downloads(tmp_path, mine)
    assert spoken == "Removed 3 downloaded files."
    left = sorted(entry.name for entry in folder.iterdir())
    assert left == ["Same Name.mp3", "Theirs A.mp3", "hand made.txt"]


def test_two_shows_with_one_title_take_nothing(tmp_path: Path) -> None:
    _prefs_rooted(tmp_path)
    _follow(tmp_path, "News", ["Monday"])
    _follow(tmp_path, "News", ["Tuesday"])
    folder = _planned_folder(tmp_path, "News")
    folder.mkdir(parents=True)
    (folder / "Monday.mp3").write_bytes(b"x")
    (folder / "Tuesday.mp3").write_bytes(b"x")
    assert download_cleanup.remove_show_downloads(tmp_path, "News") == (
        "There is nothing downloaded for that show."
    )
    assert len(list(folder.iterdir())) == 2


def test_an_unreadable_library_takes_nothing(tmp_path: Path) -> None:
    _prefs_rooted(tmp_path)
    _follow(tmp_path, "Solo", ["One"])
    folder = _planned_folder(tmp_path, "Solo")
    folder.mkdir(parents=True)
    (folder / "One.mp3").write_bytes(b"x")
    for path in tmp_path.glob("*.json"):
        if path.name != download_prefs.config_path(tmp_path).name:
            path.write_text("{not json", encoding="utf-8")
    download_cleanup.remove_show_downloads(tmp_path, "Solo")
    assert (folder / "One.mp3").exists()


def test_a_folder_of_its_own_still_takes_every_file(tmp_path: Path) -> None:
    _prefs_rooted(tmp_path)
    _follow(tmp_path, "Solo", ["One"])
    folder = _planned_folder(tmp_path, "Solo")
    folder.mkdir(parents=True)
    (folder / "One.mp3").write_bytes(b"x")
    (folder / "renamed by hand.mp3").write_bytes(b"x")
    assert download_cleanup.remove_show_downloads(tmp_path, "Solo") == (
        "Removed 2 downloaded files."
    )


# --- row 28 ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Aux.fm", "Aux file.fm"),
        ("Con.2", "Con file.2"),
        ("nul.radio show", "nul file.radio show"),
        ("Con", "Con file"),  # unchanged from before
        ("Auxiliary", "Auxiliary"),
        ("Conference.fm", "Conference.fm"),
    ],
)
def test_reserved_device_names_with_an_extension_are_renamed(title, expected) -> None:
    assert download_prefs.safe_segment(title) == expected
