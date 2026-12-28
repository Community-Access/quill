"""Fill In builds one control per kind of question, and its Review and Add another loops work."""

from __future__ import annotations

import pytest
import wx
import wx.adv

from quill.core.expansion import field_memory
from quill.ui import fill_in_dialog


@pytest.fixture(autouse=True)
def _private_memory(monkeypatch, tmp_path):  # type: ignore[no-untyped-def]
    path = tmp_path / field_memory.FILE_NAME
    monkeypatch.setattr(field_memory, "memory_path", lambda data_dir=None: path)
    return path


def _controls(dialog: wx.Dialog) -> dict[str, wx.Window]:
    found: dict[str, wx.Window] = {}

    def walk(window: wx.Window) -> None:
        for child in window.GetChildren():
            if not isinstance(child, (wx.StaticText, wx.Button)) and child.GetName():
                found[child.GetName()] = child
            walk(child)

    walk(dialog)
    return found


def test_each_kind_gets_its_own_control(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    template = (
        "${optional:Extra}${field:Name}${end} ${area:Notes} ${number:Qty=2} "
        "${datefield:Due=2027-01-04} ${choice:Tone|Formal|Friendly} ${choices:Bring|Tea|Cake}"
    )

    def show(dialog, _title):  # type: ignore[no-untyped-def]
        c = _controls(dialog)
        assert isinstance(c["Extra"], wx.CheckBox)
        assert isinstance(c["Notes"], wx.TextCtrl) and c["Notes"].IsMultiLine()
        assert isinstance(c["Qty"], wx.SpinCtrlDouble)
        assert isinstance(c["Due"], wx.adv.DatePickerCtrl)
        assert isinstance(c["Tone"], wx.Choice)
        assert isinstance(c["Bring"], wx.ListBox)
        for name in ("Extra", "Name", "Notes", "Qty", "Due", "Tone", "Bring"):
            assert c[name].GetHelpText(), name
        assert dialog.FindWindowById(fill_in_dialog.ID_REVIEW) is not None
        c["Name"].SetValue("Ana")
        c["Notes"].SetValue("one\ntwo")
        c["Tone"].SetSelection(1)
        c["Bring"].SetSelection(1)
        return wx.ID_OK

    result = fill_in_dialog.prompt_for_fields(None, template, show)
    assert result == "Ana one\ntwo 2 January 04, 2027 Friendly Cake"


def test_an_unticked_section_dims_its_questions(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    def show(dialog, _title):  # type: ignore[no-untyped-def]
        c = _controls(dialog)
        assert c["Name"].IsEnabled()
        c["Extra"].SetValue(False)
        event = wx.CommandEvent(wx.EVT_CHECKBOX.typeId, c["Extra"].GetId())
        event.SetEventObject(c["Extra"])
        c["Extra"].GetEventHandler().ProcessEvent(event)
        assert not c["Name"].IsEnabled()
        return wx.ID_OK

    result = fill_in_dialog.prompt_for_fields(
        None, "${optional:Extra}${field:Name}${end}done", show
    )
    assert result == "done"


def test_add_another_keeps_answers_and_adds_a_row(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    template = "${repeat:Items}${field:Item};${end}"
    rounds: list[list[str]] = []

    def show(dialog, _title):  # type: ignore[no-untyped-def]
        c = _controls(dialog)
        names = sorted(n for n in c if n.startswith("Item,"))
        rounds.append(names)
        if len(rounds) == 1:
            c[names[0]].SetValue("Tea")
            return fill_in_dialog._ADD_ROW_BASE
        assert c[names[0]].GetValue() == "Tea"
        c[names[1]].SetValue("Cake")
        return wx.ID_OK

    result = fill_in_dialog.prompt_for_fields(None, template, show)
    assert rounds == [["Item, Items 1"], ["Item, Items 1", "Item, Items 2"]]
    assert result == "Tea;Cake;"


def test_review_reads_the_text_and_returns_to_the_form(wx_session_app) -> None:  # type: ignore[no-untyped-def]
    shown: list[str] = []

    def show(dialog, title):  # type: ignore[no-untyped-def]
        if isinstance(dialog, wx.MessageDialog):
            shown.append(dialog.GetMessage())
            return wx.ID_OK
        c = _controls(dialog)
        if not shown:
            c["Name"].SetValue("Ana")
            return fill_in_dialog.ID_REVIEW
        assert c["Name"].GetValue() == "Ana"
        return wx.ID_OK

    result = fill_in_dialog.prompt_for_fields(None, "Hi ${field:Name}${key:Tab}", show)
    assert shown == ["Hi Ana (press Tab)"]
    assert result == "Hi Ana${key:Tab}"


def test_cancel_inserts_nothing_and_remembers_nothing(wx_session_app, _private_memory) -> None:  # type: ignore[no-untyped-def]
    def show(dialog, _title):  # type: ignore[no-untyped-def]
        _controls(dialog)["Name"].SetValue("Bea")
        return wx.ID_CANCEL

    assert fill_in_dialog.prompt_for_fields(None, "${field:Name; remember}", show) is None
    assert not _private_memory.exists()


def test_a_remembering_field_starts_with_last_time(wx_session_app, _private_memory) -> None:  # type: ignore[no-untyped-def]
    template = "${field:Name; remember}"
    seen: list[str] = []

    def show(dialog, _title):  # type: ignore[no-untyped-def]
        control = _controls(dialog)["Name"]
        seen.append(control.GetValue())
        control.SetValue("Bea")
        return wx.ID_OK

    assert fill_in_dialog.prompt_for_fields(None, template, show) == "Bea"
    assert fill_in_dialog.prompt_for_fields(None, template, show) == "Bea"
    assert seen == ["", "Bea"]
