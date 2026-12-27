"""A DAISY book handed to QUILL Player as a file: its ``.ncx`` or its zip.

QUILL's Send to Media Player and the command line both reach
``_open_launch_arguments``. A DAISY 3 zip is unpacked beside itself and opened
as a book; a DAISY 2.02 zip and any other zip are refused in one sentence, and
nothing is unpacked for them.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

pytestmark = pytest.mark.usefixtures("wx_session_app")


def _daisy_zip(folder: Path) -> Path:
    path = folder / "Notes.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("Notes/book.ncx", "<ncx/>")
        archive.writestr("Notes/book.mp3", b"ID3")
    return path


class _Player:
    """Stands in for the Player frame: what the launch path calls on it."""

    def __init__(self) -> None:
        self.loaded: list[tuple[str, Path]] = []
        self.said: list[str] = []

    def _load_daisy(self, ncx: Path) -> None:
        self.loaded.append(("daisy", ncx))

    def _load_book(self, path: Path) -> None:
        self.loaded.append(("book", path))

    def _show_message_box(self, text: str, _title: str) -> None:
        self.said.append(text)


def _frame() -> _Player:
    from quill.apps.player_address import PlayerAddressMixin

    class Frame(_Player, PlayerAddressMixin):
        pass

    return Frame()


def test_a_daisy_book_on_the_command_line_opens_as_a_book(tmp_path: Path) -> None:
    frame = _frame()
    ncx = tmp_path / "book.ncx"
    ncx.write_text("<ncx/>", encoding="utf-8")
    assert frame._open_launch_arguments([str(ncx)]) is True
    assert frame.loaded[-1] == ("daisy", ncx)
    assert frame._open_launch_arguments([str(_daisy_zip(tmp_path))]) is True
    assert frame.loaded[-1][1].name == "book.ncx"
    other = tmp_path / "photos.zip"
    with zipfile.ZipFile(other, "w") as archive:
        archive.writestr("a.jpg", b"x")
    assert frame._open_launch_arguments([str(other)]) is False
    assert frame.said[-1] == "photos.zip is not a DAISY book."
    assert not (tmp_path / "photos").exists()  # nothing unpacked


def test_a_daisy_2_book_is_named_and_not_unpacked(tmp_path: Path) -> None:
    from quill.apps.player_daisy_zip import is_daisy2_zip, open_daisy_zip

    old = tmp_path / "Old.zip"
    with zipfile.ZipFile(old, "w") as archive:
        archive.writestr("Old/ncc.html", "<html/>")
    assert is_daisy2_zip(old) is True
    assert open_daisy_zip(old) is None
    frame = _frame()
    assert frame._open_launch_arguments([str(old)]) is False
    assert frame.said[-1] == "Old.zip is a DAISY 2 book; QUILL Player opens DAISY 3 books."
    assert not (tmp_path / "Old").exists()
    broken = tmp_path / "broken.zip"
    broken.write_bytes(b"not a zip")
    assert is_daisy2_zip(broken) is False and open_daisy_zip(broken) is None
