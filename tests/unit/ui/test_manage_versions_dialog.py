"""#2683: Manage Versions confirms a delete, says what it did, and reports a failed save."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.notebook_store import Notebook  # noqa: E402
from quill.ui import main_frame_notebook as module  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402


def _button(dialog: Any, text: str) -> Any:
    def walk(win: Any) -> Any:
        for child in win.GetChildren():
            if isinstance(child, wx.Button) and child.GetLabel().replace("&", "") == text:
                return child
            found = walk(child)
            if found is not None:
                return found
        return None

    return walk(dialog)


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    answer: int,
    save_fails: bool,
    action: str = "Delete",
) -> tuple[Notebook, list[str], list[str], list[Any]]:
    shared_wx_app()
    nb = Notebook(name="n")
    nb._path = tmp_path / "n.quillnotebook"
    nb.save_snapshot("first", [])
    nb.save_snapshot("second", [])
    status: list[str] = []
    boxes: list[str] = []
    seen: list[Any] = []
    saves: list[Path] = []

    def fake_save(_nb: Notebook, path: Path) -> None:
        if save_fails:
            raise OSError("disk is read-only")
        saves.append(path)

    monkeypatch.setattr(module, "save_notebook", fake_save)
    frame = wx.Frame(None)

    def show_modal(dialog: Any, _label: str) -> int:
        listbox = dialog.FindWindowByName("Versions") or next(
            c for c in dialog.GetChildren() if isinstance(c, wx.ListBox)
        )
        listbox.SetSelection(0)
        _button(dialog, action).Command(wx.CommandEvent(wx.wxEVT_BUTTON))
        seen.append((listbox.GetCount(), listbox.GetSelection(), listbox.GetString(0)))
        return wx.ID_CLOSE

    def message_box(message: str, caption: str, style: int = 0, *_a: Any) -> int:
        boxes.append(message)
        return answer

    fake = SimpleNamespace(
        _wx=wx,
        frame=frame,
        _active_notebook=nb,
        _show_modal_dialog=show_modal,
        _show_message_box=message_box,
        _set_status=status.append,
    )
    try:
        module.NotebookUIMixin.manage_notebook_snapshots(fake)  # type: ignore[arg-type]
    finally:
        frame.Destroy()
    return nb, status, boxes, seen


def test_delete_asks_first_and_no_keeps_the_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nb, _status, boxes, _ = _run(tmp_path, monkeypatch, answer=wx.NO, save_fails=False)
    assert len(boxes) == 1 and "first" in boxes[0]
    assert [s.name for s in nb.snapshots] == ["first", "second"]


def test_confirmed_delete_is_announced_and_selects_the_next_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nb, status, _boxes, seen = _run(tmp_path, monkeypatch, answer=wx.YES, save_fails=False)
    assert [s.name for s in nb.snapshots] == ["second"]
    assert any('Deleted version "first"' in s for s in status)
    count, selection, _first = seen[0]
    assert (count, selection) == (1, 0)


def test_failed_save_is_reported_and_the_version_is_kept(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    nb, status, boxes, seen = _run(tmp_path, monkeypatch, answer=wx.YES, save_fails=True)
    assert [s.name for s in nb.snapshots] == ["first", "second"]  # restored, in order
    assert any("Could not save the notebook" in s for s in status)
    assert any("read-only" in b for b in boxes)
    assert seen[0][0] == 2  # the row is still listed
