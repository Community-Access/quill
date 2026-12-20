"""Abbreviations: a bad import list is refused whole (#3498), and OK on an empty
field keeps the edit dialog open with the draft (#3494)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.ui import abbreviation_manager_dialog as manager
from quill.ui import abbreviation_transfer as transfer


def _library() -> AbbreviationLibrary:
    return AbbreviationLibrary(
        version=1, abbreviations=[Abbreviation(id="brb", abbreviation="brb", expansion="be right")]
    )


BAD_LISTS = {
    "null": {"abbreviations": None},
    "missing": {"version": 1},
    "a_string": {"abbreviations": "brb"},
    "an_object": {"abbreviations": {"id": "omw"}},
    "a_number": {"abbreviations": 7},
    "top_level_list": [{"id": "omw", "abbreviation": "omw", "expansion": "x"}],
}


@pytest.mark.parametrize("payload", BAD_LISTS.values(), ids=BAD_LISTS.keys())
def test_a_file_without_a_usable_list_is_refused_and_nothing_changes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, payload: object
) -> None:
    source = tmp_path / "team.json"
    source.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(transfer, "_choose", lambda *_a, **_k: source)
    boxes: list[str] = []
    monkeypatch.setattr(transfer, "_error", lambda _p, message, _t: boxes.append(message))
    saved: list[object] = []
    monkeypatch.setattr(transfer, "save_abbreviation_library", saved.append)
    library = _library()
    before = [(a.id, a.abbreviation, a.expansion) for a in library.abbreviations]

    assert transfer.import_abbreviations(None, library, None) is False

    assert boxes == [transfer.not_a_list_sentence(source)]
    assert "team.json" in boxes[0] and "unchanged" in boxes[0]
    assert saved == []
    assert [(a.id, a.abbreviation, a.expansion) for a in library.abbreviations] == before


def test_an_empty_list_is_still_a_valid_import() -> None:
    assert transfer.incoming_entries({"abbreviations": []}) == []


class _Ctrl:
    def __init__(self, value: str = "") -> None:
        self.value = value
        self.focused = False

    def GetValue(self) -> str:
        return self.value

    def SetFocus(self) -> None:
        self.focused = True


class _Event:
    def __init__(self) -> None:
        self.skipped = False

    def Skip(self) -> None:
        self.skipped = True


def _edit_dialog(trigger: str, expansion: str) -> manager._AbbreviationEditDialog:
    dlg = manager._AbbreviationEditDialog.__new__(manager._AbbreviationEditDialog)
    dlg._abbr_ctrl = _Ctrl(trigger)
    dlg._exp_ctrl = _Ctrl(expansion)
    dlg.dialog = type("D", (), {"GetTitle": lambda _self: "New Abbreviation"})()
    return dlg


@pytest.mark.parametrize(
    ("trigger", "expansion", "names", "focus"),
    [
        ("", "on my way", "abbreviation", "_abbr_ctrl"),
        ("   ", "on my way", "abbreviation", "_abbr_ctrl"),
        ("omw", "", "expansion", "_exp_ctrl"),
        ("omw", "  \n ", "expansion", "_exp_ctrl"),
        ("", "", "abbreviation", "_abbr_ctrl"),
    ],
)
def test_ok_with_an_empty_field_stays_open_names_it_and_keeps_the_draft(
    monkeypatch: pytest.MonkeyPatch, trigger: str, expansion: str, names: str, focus: str
) -> None:
    boxes: list[tuple[str, str]] = []
    monkeypatch.setattr(
        manager,
        "show_message_box",
        lambda message, title, *_a, **_k: boxes.append((message, title)),
    )
    dlg = _edit_dialog(trigger, expansion)
    event = _Event()

    dlg._on_ok(event)

    assert event.skipped is False  # not passed on: the dialog does not end
    assert len(boxes) == 1 and names in boxes[0][0].lower()
    assert getattr(dlg, focus).focused
    assert (dlg._abbr_ctrl.value, dlg._exp_ctrl.value) == (trigger, expansion)


def test_ok_with_both_fields_filled_closes(monkeypatch: pytest.MonkeyPatch) -> None:
    boxes: list[str] = []
    monkeypatch.setattr(manager, "show_message_box", lambda *a, **_k: boxes.append(a[0]))
    event = _Event()
    _edit_dialog("omw", "on my way")._on_ok(event)
    assert event.skipped is True
    assert boxes == []


def test_the_real_dialog_checks_the_fields_when_ok_is_pressed(
    wx_session_app, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    boxes: list[str] = []
    monkeypatch.setattr(
        manager, "show_message_box", lambda message, *_a, **_k: boxes.append(message)
    )
    dlg = manager._AbbreviationEditDialog(None)
    try:
        ok = dlg.dialog.FindWindowById(wx.ID_OK)
        click = wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_OK)
        click.SetEventObject(ok)
        ok.GetEventHandler().ProcessEvent(click)
        assert len(boxes) == 1 and "abbreviation" in boxes[0].lower()
    finally:
        dlg.close()
