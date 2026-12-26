"""DAISY export writes into the folder the user named, dots and all (#4691 row 17).

The picker's answer was treated as a file name and its "extension" stripped, so
"Report v1.2 (DAISY)" became the folder "Report v1" -- a different folder from
the one chosen, and possibly somebody else's.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from quill.io.daisy import NCC_FILENAME
from quill.ui.main_frame import MainFrame

ID_OK, YES, NO = 1, 2, 8


def _frame(chosen: Path, *, answer: int = YES) -> SimpleNamespace:
    class _FileDialog:
        def __init__(self, *_a: object, **_k: object) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_a: object) -> bool:
            return False

        def GetPath(self) -> str:  # noqa: N802
            return str(chosen)

    status: list[str] = []
    boxes: list[str] = []
    written: list[Path] = []

    def box(message: str, *_a: object) -> int:
        boxes.append(message)
        return answer

    frame = SimpleNamespace(
        _wx=SimpleNamespace(
            FileDialog=_FileDialog,
            FD_SAVE=0,
            ID_OK=ID_OK,
            ICON_INFORMATION=0,
            ICON_QUESTION=0,
            ICON_ERROR=0,
            OK=0,
            YES_NO=0,
            NO_DEFAULT=0,
            YES=YES,
            ID_YES=YES,
        ),
        frame=None,
        editor=SimpleNamespace(GetValue=lambda: "# Chapter one\n\nSome words.\n"),
        document=SimpleNamespace(name="Report v1.2.md"),
        status=status,
        boxes=boxes,
        written=written,
        _suggested_save_basename=lambda _fallback="": "Report v1.2",
        _file_dialog_default_dir=lambda: str(chosen.parent),
        _show_modal_dialog=lambda _dialog, _label: ID_OK,
        _show_message_box=box,
        _set_status=status.append,
        _report_written=lambda _action, _done, path: written.append(Path(path)),
    )
    frame._start_daisy_export = MainFrame._start_daisy_export.__get__(frame)
    frame._daisy_export_finished = MainFrame._daisy_export_finished.__get__(frame)
    frame._daisy_export_failed = MainFrame._daisy_export_failed.__get__(frame)
    return frame


def test_a_dotted_name_is_the_folder_that_gets_the_book(tmp_path: Path) -> None:
    chosen = tmp_path / "Report v1.2 (DAISY)"
    frame = _frame(chosen)

    MainFrame.export_daisy(frame)

    assert (chosen / NCC_FILENAME).is_file()
    assert not (tmp_path / "Report v1").exists(), "the old code wrote here instead"
    assert frame.written == [chosen]
    assert frame.status[-1] == f"Exported DAISY talking book to {chosen / NCC_FILENAME}"


@pytest.mark.parametrize("name", ["Book.final", "v2.0", "notes.txt"])
def test_any_dotted_name_is_kept_whole(tmp_path: Path, name: str) -> None:
    chosen = tmp_path / name
    frame = _frame(chosen)

    MainFrame.export_daisy(frame)

    assert (chosen / NCC_FILENAME).is_file()
    assert sorted(p.name for p in tmp_path.iterdir()) == [name]


def test_a_sibling_folder_with_the_stripped_name_is_never_touched(tmp_path: Path) -> None:
    sibling = tmp_path / "Report v1"
    sibling.mkdir()
    (sibling / "precious.txt").write_text("mine", encoding="utf-8")
    chosen = tmp_path / "Report v1.2 (DAISY)"
    frame = _frame(chosen, answer=NO)

    MainFrame.export_daisy(frame)

    assert frame.boxes == [], "no 'folder is not empty' question about a folder nobody chose"
    assert [p.name for p in sibling.iterdir()] == ["precious.txt"]
    assert (chosen / NCC_FILENAME).is_file()


def test_choosing_an_existing_file_is_refused_and_the_file_is_untouched(tmp_path: Path) -> None:
    chosen = tmp_path / "already.md"
    chosen.write_text("a real file", encoding="utf-8")
    frame = _frame(chosen)

    MainFrame.export_daisy(frame)

    assert chosen.read_text(encoding="utf-8") == "a real file"
    assert frame.written == []
    assert "is a file" in frame.boxes[0]
    assert frame.status[-1] == "DAISY export cancelled"
