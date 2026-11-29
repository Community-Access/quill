"""The wiki page list, read straight from the managed copy (GX12).

GitHub has no wiki API, so the list is whatever the git copy holds: these pin
what counts as a page and in what order, without a clone.
"""

from __future__ import annotations

from pathlib import Path

from quill.core.github import wiki_pages as wp


def _touch(folder: Path, *names: str) -> None:
    for name in names:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")


def test_a_missing_folder_has_no_pages(tmp_path: Path) -> None:
    assert wp.list_pages(tmp_path / "never-fetched") == []
    assert wp.list_pages(str(tmp_path / "never-fetched")) == []


def test_home_comes_first_then_pages_by_title_ignoring_case(tmp_path: Path) -> None:
    _touch(tmp_path, "zebra.md", "Apple.md", "home.md", "banana.md")

    assert [p.title for p in wp.list_pages(tmp_path)] == ["home", "Apple", "banana", "zebra"]


def test_hyphens_in_the_file_name_are_spaces_in_the_title(tmp_path: Path) -> None:
    _touch(tmp_path, "Getting-Started.md")

    (page,) = wp.list_pages(tmp_path)

    assert page.title == "Getting Started"
    assert page.label == "Getting Started (Getting-Started.md)"


def test_only_page_formats_count_and_git_internals_never_do(tmp_path: Path) -> None:
    _touch(tmp_path, "Home.md", "notes.txt", "logo.png", "Guide.MD", "Manual.adoc")
    _touch(tmp_path, ".git/COMMIT_EDITMSG.md", ".git/refs/x.md")

    assert [p.path.name for p in wp.list_pages(tmp_path)] == ["Home.md", "Guide.MD", "Manual.adoc"]


def test_pages_in_subfolders_are_listed_too(tmp_path: Path) -> None:
    _touch(tmp_path, "Home.md", "guides/Install.md")

    assert [p.path.relative_to(tmp_path).as_posix() for p in wp.list_pages(tmp_path)] == [
        "Home.md",
        "guides/Install.md",
    ]
