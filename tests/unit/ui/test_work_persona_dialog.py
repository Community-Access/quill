"""Behavioral tests for WorkPersonaDialog (#896)."""

from __future__ import annotations

from pathlib import Path

import pytest
import wx

from quill.core.work_persona import WorkPersona, WorkPersonaStore
from quill.ui.work_persona_dialog import WorkPersonaDialog
from tests.wx_session import shared_wx_app


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def _dialog(wx_app, tmp_path: Path, *, apply_cb=None):
    store = WorkPersonaStore(tmp_path)
    store.create(WorkPersona(name="Work", technical_profile="writer"))
    store.create(WorkPersona(name="School", technical_profile="essential"))
    frame = wx.Frame(None)
    dlg = WorkPersonaDialog(frame, store, apply_cb=apply_cb)
    return dlg, frame, store


def test_lists_personas_sorted_and_loads_first_into_form(wx_app, tmp_path: Path) -> None:
    dlg, frame, _store = _dialog(wx_app, tmp_path)
    assert dlg._listbox.GetCount() == 2
    assert dlg._name_ctrl.GetValue() == "School"
    dlg.dialog.Destroy()
    frame.Destroy()


def test_new_clears_the_form_for_a_fresh_persona(wx_app, tmp_path: Path) -> None:
    dlg, frame, _store = _dialog(wx_app, tmp_path)
    dlg._on_new(None)
    assert dlg._name_ctrl.GetValue() == ""
    assert dlg._listbox.GetSelection() == wx.NOT_FOUND
    dlg.dialog.Destroy()
    frame.Destroy()


def test_save_requires_a_name(wx_app, tmp_path: Path) -> None:
    dlg, frame, store = _dialog(wx_app, tmp_path)
    dlg._on_new(None)
    dlg._name_ctrl.SetValue("")
    dlg._on_save(None)
    assert len(store) == 2
    dlg.dialog.Destroy()
    frame.Destroy()


def test_save_creates_a_new_persona(wx_app, tmp_path: Path) -> None:
    dlg, frame, store = _dialog(wx_app, tmp_path)
    dlg._on_new(None)
    dlg._name_ctrl.SetValue("Hobby")
    dlg._on_save(None)
    assert len(store) == 3
    assert store.get("Hobby") is not None
    dlg.dialog.Destroy()
    frame.Destroy()


def test_save_updates_the_selected_persona(wx_app, tmp_path: Path) -> None:
    dlg, frame, store = _dialog(wx_app, tmp_path)
    dlg._listbox.SetSelection(1)  # "Work"
    dlg._on_selection_changed(None)
    dlg._folder_ctrl.SetValue("C:/Projects/Work")
    dlg._on_save(None)
    assert store.get("Work").working_folder == "C:/Projects/Work"
    assert len(store) == 2
    dlg.dialog.Destroy()
    frame.Destroy()


def test_delete_removes_the_selected_persona(wx_app, tmp_path: Path) -> None:
    dlg, frame, store = _dialog(wx_app, tmp_path)
    dlg._listbox.SetSelection(0)
    dlg._on_selection_changed(None)
    dlg._confirm_delete = lambda _persona: True
    dlg._on_delete(None)
    assert len(store) == 1
    dlg.dialog.Destroy()
    frame.Destroy()


def test_apply_calls_the_supplied_callback_with_the_selected_persona(
    wx_app, tmp_path: Path
) -> None:
    calls: list[WorkPersona] = []
    dlg, frame, _store = _dialog(wx_app, tmp_path, apply_cb=calls.append)
    dlg._listbox.SetSelection(1)  # "Work"
    dlg._on_selection_changed(None)
    dlg._on_apply(None)
    assert len(calls) == 1
    assert calls[0].name == "Work"
    dlg.dialog.Destroy()
    frame.Destroy()


def test_add_and_remove_favorite_file(wx_app, tmp_path: Path) -> None:
    dlg, frame, _store = _dialog(wx_app, tmp_path)
    sample = tmp_path / "chapter1.md"
    sample.write_text("hi", encoding="utf-8")
    dlg._favorite_files.append(str(sample))
    dlg._refresh_favorites_list()
    assert dlg._favorites_list.GetCount() == 1
    dlg._favorites_list.SetSelection(0)
    dlg._on_remove_file(None)
    assert dlg._favorites_list.GetCount() == 0
    dlg.dialog.Destroy()
    frame.Destroy()


def test_no_personas_disables_action_buttons(wx_app, tmp_path: Path) -> None:
    store = WorkPersonaStore(tmp_path)  # empty
    frame = wx.Frame(None)
    dlg = WorkPersonaDialog(frame, store)
    assert not dlg._btn_delete.IsEnabled()
    assert not dlg._btn_apply.IsEnabled()
    assert not dlg._btn_shortcut.IsEnabled()
    dlg.dialog.Destroy()
    frame.Destroy()


# -- #4712 row 25: Delete asks first; Save and Generate Shortcut say what happened ------


def _said(dlg) -> list[str]:
    said: list[str] = []
    dlg._announce = said.append
    return said


def test_delete_asks_by_name_and_no_keeps_the_persona(wx_app, tmp_path: Path) -> None:
    dlg, frame, store = _dialog(wx_app, tmp_path)
    said = _said(dlg)
    asked: list[str] = []
    dlg._confirm_delete = lambda persona: bool(asked.append(persona.name))
    dlg._listbox.SetSelection(1)  # "Work"
    dlg._on_selection_changed(None)
    dlg._on_delete(None)
    assert asked == ["Work"]
    assert store.get("Work") is not None and len(store) == 2
    assert dlg._listbox.GetCount() == 2
    assert said[-1] == "Persona 'Work' was kept."
    dlg._confirm_delete = lambda _persona: True
    dlg._on_delete(None)
    assert store.get("Work") is None and dlg._listbox.GetCount() == 1
    assert said[-1] == "Deleted persona 'Work'."
    dlg.dialog.Destroy()
    frame.Destroy()


def test_the_delete_question_names_the_persona_and_defaults_to_no(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    from quill.ui import dialog_contract

    dlg, frame, _store = _dialog(wx_app, tmp_path)
    shown: list[tuple[str, str, bool]] = []

    def show(dialog, label, **_k):
        style = dialog.GetMessageDialogStyle()
        shown.append((label, dialog.GetMessage(), bool(style & wx.NO_DEFAULT)))
        return wx.ID_NO

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", show)
    assert dlg._confirm_delete(WorkPersona(name="Work", technical_profile="writer")) is False
    label, message, no_is_default = shown[0]
    assert label == "Delete Persona" and no_is_default
    assert message.startswith("Delete the persona 'Work'?")
    assert "cannot be brought back" in message
    dlg.dialog.Destroy()
    frame.Destroy()


def test_a_delete_the_disk_refuses_leaves_the_persona_listed(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    from quill.core import work_persona as core

    dlg, frame, store = _dialog(wx_app, tmp_path)
    said = _said(dlg)
    dlg._confirm_delete = lambda _persona: True

    def refuse(*_a, **_k):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(core, "write_json_atomic", refuse)
    dlg._listbox.SetSelection(1)
    dlg._on_selection_changed(None)
    dlg._on_delete(None)
    assert store.get("Work") is not None and dlg._listbox.GetCount() == 2
    assert said[-1] == (
        "Persona 'Work' could not be deleted (Permission denied). It is still in the list."
    )
    dlg.dialog.Destroy()
    frame.Destroy()


def test_a_save_the_disk_refuses_says_so_and_keeps_what_was_typed(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    from quill.core import work_persona as core

    dlg, frame, store = _dialog(wx_app, tmp_path)
    said = _said(dlg)

    def refuse(*_a, **_k):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(core, "write_json_atomic", refuse)
    dlg._on_new(None)
    dlg._name_ctrl.SetValue("Evening")
    dlg._folder_ctrl.SetValue(str(tmp_path))
    dlg._on_save(None)
    assert store.get("Evening") is None and len(store) == 2  # memory is as the file still is
    assert dlg._listbox.GetCount() == 2
    assert said[-1].startswith("Persona 'Evening' could not be saved (Permission denied).")
    assert "Saved persona" not in " ".join(said)
    assert dlg._name_ctrl.GetValue() == "Evening"
    assert dlg._folder_ctrl.GetValue() == str(tmp_path)
    monkeypatch.undo()
    dlg._on_save(None)  # the same press, once the disk allows it
    assert store.get("Evening") is not None and said[-1] == "Saved persona 'Evening'."
    dlg.dialog.Destroy()
    frame.Destroy()


class _Folder:
    """The folder chooser, answering with *path* (or cancelling)."""

    def __init__(self, path: Path | None) -> None:
        self._path = path

    def __call__(self, *_a, **_k):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_a) -> None:
        return None

    def ShowModal(self) -> int:  # noqa: N802 - wx's name
        return wx.ID_OK if self._path is not None else wx.ID_CANCEL

    def GetPath(self) -> str:  # noqa: N802 - wx's name
        return str(self._path)


def test_generate_shortcut_says_saved_only_when_the_file_is_there(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    from quill.core import persona_launcher
    from quill.ui import work_persona_dialog as module

    dlg, frame, _store = _dialog(wx_app, tmp_path)
    said = _said(dlg)
    monkeypatch.setattr(module.wx, "DirDialog", _Folder(tmp_path))
    made = tmp_path / "QUILL - School.bat"

    def write(_name: str, target: Path) -> Path:
        made.write_text("start", encoding="utf-8")
        return made

    monkeypatch.setattr(persona_launcher, "write_launch_shortcut", write)
    dlg._on_shortcut(None)
    assert said[-1] == f"Shortcut saved to {made}."
    monkeypatch.setattr(
        persona_launcher, "write_launch_shortcut", lambda _n, target: target / "never.lnk"
    )
    dlg._on_shortcut(None)
    assert said[-1].startswith(f"No shortcut was saved: nothing was written in {tmp_path}.")
    assert "try another folder" in said[-1]

    def refuse(_name: str, _target: Path) -> Path:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(persona_launcher, "write_launch_shortcut", refuse)
    dlg._on_shortcut(None)
    assert said[-1].startswith("No shortcut was saved: ") and "try another folder" in said[-1]
    count = len(said)
    monkeypatch.setattr(module.wx, "DirDialog", _Folder(None))
    dlg._on_shortcut(None)  # cancelled: nothing is written and nothing is claimed
    assert len(said) == count
    dlg.dialog.Destroy()
    frame.Destroy()
