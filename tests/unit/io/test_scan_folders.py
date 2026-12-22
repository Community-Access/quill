"""A pasted or dropped folder becomes one batch, in reading order (2026-12-09)."""

from __future__ import annotations

from pathlib import Path

from quill.io.scanning.folders import expand_folders, folder_files, has_pages_below, natural_key


def touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x")
    return path


def names(paths, root):
    return [p.relative_to(root).as_posix() for p in paths]


def test_names_sort_as_people_read_them():
    order = sorted([Path("page 10.png"), Path("Page 2.png"), Path("page 1.png")], key=natural_key)
    assert [p.name for p in order] == ["page 1.png", "Page 2.png", "page 10.png"]


def test_a_folder_gives_its_pictures_in_order_and_counts_the_rest(tmp_path):
    for name in (
        "scan 10.jpg",
        "scan 2.png",
        "scan 1.pdf",
        "notes.docx",
        "Thumbs.db",
        ".hidden.png",
    ):
        touch(tmp_path / name)
    touch(tmp_path / "inner" / "deep.png")
    found, other = folder_files(tmp_path, subfolders=False)
    assert names(found, tmp_path) == ["scan 1.pdf", "scan 2.png", "scan 10.jpg"]
    assert other == 1  # the Word file; Thumbs.db and hidden files are not mentioned
    found, _ = folder_files(tmp_path, subfolders=True)
    assert names(found, tmp_path) == ["inner/deep.png", "scan 1.pdf", "scan 2.png", "scan 10.jpg"]


def test_the_question_is_asked_when_folders_inside_hold_supported_pages(tmp_path):
    flat = tmp_path / "flat"
    touch(flat / "a.png")
    (flat / "empty").mkdir()
    touch(flat / "docs" / "readme.txt")
    assert has_pages_below(flat)
    asked = []
    result = expand_folders([flat], lambda folder: asked.append(folder) or True)
    assert asked == [flat]
    assert names(result.files, flat) == ["a.png", "docs/readme.txt"]

    nested = tmp_path / "Letters"
    touch(nested / "1.png")
    touch(nested / "2024" / "b.png")
    assert has_pages_below(nested)
    asked.clear()
    result = expand_folders([nested, nested], lambda folder: asked.append(folder.name) or False)
    assert asked == ["Letters"]  # once per paste, however many folders
    assert names(result.files, nested) == ["1.png"] and result.folders == ["Letters", "Letters"]


def test_files_and_folders_mix_and_nothing_is_added_twice(tmp_path):
    folder = tmp_path / "box"
    one = touch(folder / "one.png")
    loose = touch(tmp_path / "loose.jpg")
    other = touch(tmp_path / "letter.docx")
    result = expand_folders([loose, one, folder, other], lambda folder: True)
    assert [p.name for p in result.files] == ["loose.jpg", "one.png"]
    assert result.skipped == 1 and result.folders == ["box"]
