"""A picture copied for the AI to look at is removed when the AI is done (#4709 row 34).

Suggest Alternative Text and Describe Image write a library picture, or one
from the clipboard, to the temporary folder for the AI to read. Nothing took
it away again: answered, failed or never asked, the copy stayed.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.wordpress import media_alt as ma
from quill.ui import wordpress_dialogs as dlg
from quill.ui import wordpress_media_ai as mai

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


class Host:
    def __init__(self, mode: str) -> None:
        self.mode = mode
        self.announced: list[str] = []
        self.seen: list[tuple[Path, bool]] = []
        self.parent = None

    def announce(self, text: str) -> None:
        self.announced.append(text)

    def show_modal(self, *_a: Any) -> int:
        return 0

    def current_path(self) -> Path | None:
        return None

    def ai_describe_image(self, path: Path, _question: str, on_done: Any, on_error: Any) -> bool:
        self.seen.append((path, path.exists()))
        if self.mode == "declined":
            return False
        if self.mode == "raises":
            raise RuntimeError("the AI bridge fell over")
        if self.mode == "fails":
            on_error("the service is busy")
        else:
            on_done("Two volunteers behind a stall")
        return True


class Commands(mai.WordPressMediaAi):
    def __init__(self, host: Host) -> None:
        self.host = host


@pytest.fixture
def temp_root(tmp_path, monkeypatch) -> Path:
    monkeypatch.setattr(mai.tempfile, "gettempdir", lambda: str(tmp_path))
    return tmp_path / mai._PICTURES


def _left(root: Path) -> list[Path]:
    return [p for p in root.rglob("*")] if root.exists() else []


@pytest.mark.parametrize("mode", ["answers", "fails", "declined"])
def test_suggest_removes_its_copy_however_it_ends(temp_root, mode: str) -> None:
    host = Host(mode)
    filled: list[str] = []
    Commands(host)._suggest_alt(PNG, None, "fair.png", ma.ImageContext(), filled.append)
    path, existed = host.seen[0]
    assert existed, "the AI was given a real file to read"
    assert path.parent.parent == temp_root
    assert _left(temp_root) == []
    assert filled == (["Two volunteers behind a stall"] if mode == "answers" else [])


def test_describe_removes_its_copy_after_the_report(temp_root, monkeypatch) -> None:
    shown: list[bool] = []
    host = Host("answers")
    monkeypatch.setattr(
        dlg, "show_report", lambda *_a, **_k: shown.append(host.seen[0][0].exists())
    )
    Commands(host)._describe(PNG, None, "fair.png")
    assert shown == [True]  # still there while the answer is being used
    assert _left(temp_root) == []


def test_a_bridge_that_raises_still_leaves_nothing_behind(temp_root) -> None:
    host = Host("raises")
    with pytest.raises(RuntimeError):
        Commands(host)._describe(PNG, None, "fair.png")
    assert _left(temp_root) == []


def test_a_window_with_no_ai_leaves_nothing_behind(temp_root) -> None:
    host = Host("answers")
    host.ai_describe_image = None  # type: ignore[assignment]
    Commands(host)._describe(PNG, None, "fair.png")
    assert host.announced[-1] == "AI help is not available in this window."
    assert _left(temp_root) == []


def test_the_persons_own_file_is_never_removed(temp_root, tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dlg, "show_report", lambda *_a, **_k: None)
    mine = tmp_path / "my photos" / "fair.png"
    mine.parent.mkdir()
    mine.write_bytes(PNG)
    Commands(Host("answers"))._describe(mine, None, "fair.png")
    Commands(Host("fails"))._describe(mine, None, "fair.png")
    assert mine.exists()


def test_two_pictures_with_one_name_do_not_share_a_file(temp_root) -> None:
    first = mai.temp_picture("fair.png", PNG)
    second = mai.temp_picture("fair.png", PNG + b"1")
    assert first != second and first.read_bytes() != second.read_bytes()
    mai.discard_temp_picture(first)
    assert second.exists() and not first.exists()
    mai.discard_temp_picture(second)
    assert _left(temp_root) == []
