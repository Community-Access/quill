"""A read-only document refusing a Copy Tray paste still closes the dialog (#4690 row 23)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

import quill.ui.copy_tray_dialog as copy_tray_dialog
from quill.core.copy_tray import CopyTray
from quill.core.read_only_guards import DocumentReadOnlyError
from quill.ui.main_frame_copy_tray import CopyTrayMixin


class _FakeDialog:
    def __init__(self, *_a: object, **_k: object) -> None:
        self.dialog = object()
        self.closed = False
        _FakeDialog.last = self

    def selected_text_to_paste(self) -> str:
        return "pasted"

    def selected_slot(self) -> int:
        return 1

    def close(self) -> None:
        self.closed = True


class _Editor:
    def __init__(self) -> None:
        self.value = "doc"

    def GetSelection(self) -> tuple[int, int]:
        return (0, 0)

    def GetValue(self) -> str:
        return self.value

    def GetInsertionPoint(self) -> int:
        return 0

    def SetInsertionPoint(self, _pos: int) -> None:
        pass

    def SetSelection(self, _a: int, _b: int) -> None:
        pass


def _frame(tmp_path, *, read_only: bool):
    tray = CopyTray(tmp_path)
    log: list[str] = []

    def replace(_text: str) -> None:
        if read_only:
            raise DocumentReadOnlyError()

    frame = SimpleNamespace(
        frame=object(),
        _tray=lambda: tray,
        _get_editor_selection=lambda: "",
        _announce=lambda _m: None,
        _show_modal_dialog=lambda _d, _t: 5100,  # wx.ID_OK
        editor=_Editor(),
        _replace_document_text=replace,
        document=SimpleNamespace(set_text=lambda _t: log.append("set_text")),
        _set_status=lambda m: log.append(m),
        _update_paste_tray_labels=lambda: log.append("labels"),
        _refresh_statusbar=lambda: log.append("statusbar"),
    )
    return frame, log


def test_read_only_refusal_still_closes_dialog_and_refreshes(tmp_path, monkeypatch) -> None:
    import wx

    monkeypatch.setattr(copy_tray_dialog, "CopyTrayDialog", _FakeDialog)
    frame, log = _frame(tmp_path, read_only=True)
    frame._show_modal_dialog = lambda _d, _t: wx.ID_OK
    with pytest.raises(DocumentReadOnlyError):
        CopyTrayMixin.open_copy_tray(frame)
    assert _FakeDialog.last.closed
    assert "labels" in log and "statusbar" in log
    assert "set_text" not in log
    assert frame.editor.value == "doc"


def test_normal_paste_closes_dialog_once(tmp_path, monkeypatch) -> None:
    import wx

    monkeypatch.setattr(copy_tray_dialog, "CopyTrayDialog", _FakeDialog)
    frame, log = _frame(tmp_path, read_only=False)
    frame._show_modal_dialog = lambda _d, _t: wx.ID_OK
    CopyTrayMixin.open_copy_tray(frame)
    assert _FakeDialog.last.closed
    assert "set_text" in log
