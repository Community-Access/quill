"""Compare with File survives a file it cannot read (#4691 row 19).

The read was unguarded, so a locked, vanished or undecodable file raised out of
the command. The comparison already under way, and where the user was, must be
exactly as they were, with one sentence saying why.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.ui import main_frame_compare
from quill.ui.main_frame_compare import CompareMixin

ID_OK = 1


class _FileDialog:
    path = ""

    def __init__(self, *_a: object, **_k: object) -> None:
        pass

    def __enter__(self) -> _FileDialog:
        return self

    def __exit__(self, *_a: object) -> bool:
        return False

    def GetPath(self) -> str:  # noqa: N802
        return _FileDialog.path


class _Host(CompareMixin):
    def __init__(self) -> None:
        self._wx = SimpleNamespace(
            FileDialog=_FileDialog,
            FD_OPEN=0,
            FD_FILE_MUST_EXIST=0,
            ID_OK=ID_OK,
            ICON_INFORMATION=0,
            OK=0,
        )
        self.frame = None
        self.status: list[str] = []
        self.boxes: list[str] = []
        self.editor = SimpleNamespace(GetValue=lambda: "one\ntwo\n")
        self.document = SimpleNamespace(name="mine.txt", path=None)
        self._compare_session = None
        self.focus_moves = 0

    def _show_modal_dialog(self, _dialog: object, _label: str) -> int:
        return ID_OK

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _show_message_box(self, message: str, *_a: object) -> int:
        self.boxes.append(message)
        return 0


@pytest.fixture
def host(tmp_path: Path) -> _Host:
    _FileDialog.path = str(tmp_path / "other.txt")
    return _Host()


def test_an_unreadable_file_keeps_the_running_comparison(host, monkeypatch) -> None:
    session = object()
    host._compare_session = session

    def locked(_path: Path):
        raise PermissionError("the file is in use by another program")

    monkeypatch.setattr(main_frame_compare, "read_text_document", locked)

    host.compare_with_file()  # must not raise

    assert host._compare_session is session
    assert host.boxes == []
    assert host.status == [
        "Cannot read other.txt: the file is in use by another program. "
        "The current comparison is unchanged."
    ]


def test_an_unreadable_file_with_no_comparison_running_just_says_so(host, monkeypatch) -> None:
    def gone(_path: Path):
        raise FileNotFoundError("No such file")

    monkeypatch.setattr(main_frame_compare, "read_text_document", gone)

    host.compare_with_file()

    assert host._compare_session is None
    assert host.status == ["Cannot read other.txt: No such file."]


def test_a_decode_failure_is_one_sentence_too(host, monkeypatch) -> None:
    def garbled(_path: Path):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

    monkeypatch.setattr(main_frame_compare, "read_text_document", garbled)

    host.compare_with_file()

    assert len(host.status) == 1 and host.status[0].startswith("Cannot read other.txt: ")
