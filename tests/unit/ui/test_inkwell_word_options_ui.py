"""The windows behind the new per-entry and per-group choices: the edit window's
word boxes and How it arrives, the Programs window's never form, the Groups
window's How It Arrives, and the Learn Mode switch (IW-TPL-18, IW-TPL-19,
IW-ORG-2, IW-ORG-3, IW-SR-5)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest
import wx

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _entry(trigger: str, **kw: Any) -> Abbreviation:
    return Abbreviation(id=trigger, abbreviation=trigger, expansion=f"{trigger} text", **kw)


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None)
    yield window
    window.Destroy()


# -- the edit window ---------------------------------------------------------- #


def test_the_edit_window_loads_and_keeps_every_new_choice(frame: Any) -> None:
    from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

    entry = _entry("ign", anywhere=True, deny_apps=("cmd",), delivery="paste")
    dlg = _AbbreviationEditDialog(frame, entry, library=_library(entry))
    try:
        assert dlg._anywhere_ctrl.GetValue() is True
        assert dlg._immediate_ctrl.GetValue() is False
        assert dlg._delivery_ctrl.GetStringSelection() == "Always offer a copy to paste"
        for control in (dlg._anywhere_ctrl, dlg._immediate_ctrl, dlg._delivery_ctrl):
            assert control.GetHelpText()  # F1 says what each is for
        dlg._anywhere_ctrl.SetValue(False)
        dlg._immediate_ctrl.SetValue(True)
        dlg._delivery_ctrl.SetSelection(1)
        edited = _entry("ign")
        dlg.apply_to(edited)
        assert (edited.anywhere, edited.immediate, edited.delivery) == (False, True, "type")
        assert edited.deny_apps == ("cmd",)  # the never list it was opened with
    finally:
        dlg.close()


def test_a_new_entry_is_whole_word_on_an_ending_key_and_follows_its_group(frame: Any) -> None:
    from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

    dlg = _AbbreviationEditDialog(frame, None, library=_library())
    try:
        dlg._abbr_ctrl.SetValue("sig")
        dlg._exp_ctrl.SetValue("Regards")
        made = _entry("x")
        dlg.apply_to(made)
        assert (made.anywhere, made.immediate, made.delivery, made.deny_apps) == (
            False,
            False,
            "inherit",
            (),
        )
    finally:
        dlg.close()


# -- the Programs window ------------------------------------------------------ #


def test_the_programs_window_offers_only_in_and_never_in(frame: Any, monkeypatch) -> None:
    from quill.ui import abbreviation_programs_dialog as mod

    monkeypatch.setattr(mod, "running_program_stems", lambda exclude=(): [])
    dlg = mod.ProgramsDialog(frame, deny_apps=("WindowsTerminal.exe",))
    try:
        assert [dlg.rule.GetString(i) for i in range(dlg.rule.GetCount())] == list(mod.RULES)
        assert dlg.never is True and dlg.names == ["windowsterminal"]
        assert (dlg.apps, dlg.deny_apps) == ((), ("windowsterminal",))
        dlg.rule.SetSelection(0)
        assert (dlg.apps, dlg.deny_apps) == (("windowsterminal",), ())
        assert dlg.rule.GetHelpText()
    finally:
        dlg.close()


def test_the_programs_summary_says_never(frame: Any) -> None:
    from quill.ui.abbreviation_programs_dialog import describe_programs

    assert describe_programs((), ("cmd", "windowsterminal")) == "Never in cmd, windowsterminal"
    assert describe_programs(("outlook",)) == "outlook"


def test_choosing_the_never_form_returns_both_lists(frame: Any, monkeypatch) -> None:
    from quill.ui import abbreviation_programs_dialog as mod

    monkeypatch.setattr(mod, "running_program_stems", lambda exclude=(): [])

    def answer(self: Any) -> int:
        self.rule.SetSelection(1)
        self.names = ["cmd"]
        return wx.ID_OK

    monkeypatch.setattr(mod.ProgramsDialog, "show", answer)
    assert mod.choose_program_rule(frame, ("outlook",), what="sig", announce=None) == (
        (),
        ("cmd",),
    )
    monkeypatch.setattr(mod.ProgramsDialog, "show", lambda self: wx.ID_CANCEL)
    assert mod.choose_program_rule(frame, ("outlook",), what="sig", announce=None) is None


# -- the Groups window -------------------------------------------------------- #


def test_a_group_can_be_set_to_type_or_paste_and_says_so(frame: Any) -> None:
    from quill.ui import abbreviation_groups_dialog as mod

    library = _library(_entry("wsig", category="Work"), _entry("hola", category="Spanish"))
    saves: list[int] = []
    said: list[str] = []
    dlg = mod.GroupsDialog(frame, library, lambda: saves.append(1) or True, said.append)
    try:
        dlg.list.SetSelection(1)
        dlg.sync()
        assert dlg.delivery.IsEnabled() and dlg.delivery.GetHelpText()
        dlg.set_delivery("Work", "paste")
        assert library.delivery_of("Work") == "paste" and saves == [1]
        assert said[-1] == "Work is always offered to paste."
        assert dlg.list.GetString(1).endswith(", always offered to paste")
        menu, rows = dlg.delivery_menu()
        try:
            checked = [rows[i.GetId()] for i in menu.GetMenuItems() if i.IsChecked()]
            assert checked == ["paste"] and sorted(rows.values()) == ["inherit", "paste", "type"]
        finally:
            menu.Destroy()
        dlg.set_delivery("Work", "inherit")
        assert said[-1] == "Work follows each program's choice."
        assert library.group_delivery == {}
    finally:
        dlg.close()


def test_a_failed_save_puts_the_group_back(frame: Any) -> None:
    from quill.ui import abbreviation_groups_dialog as mod

    library = _library(_entry("wsig", category="Work"))
    dlg = mod.GroupsDialog(frame, library, lambda: False, lambda _m: None)
    try:
        dlg.set_delivery("Work", "type")
        assert library.delivery_of("Work") == "inherit"
    finally:
        dlg.close()


# -- Learn Mode --------------------------------------------------------------- #


def test_learn_mode_is_a_checked_menu_row_that_saves_and_says_so(frame: Any) -> None:
    from quill.core.expansion.settings import InkwellSettings
    from quill.ui.inkwell_outcomes import InkwellOutcomesMixin

    queued: list[Any] = []
    said: list[str] = []
    host = InkwellOutcomesMixin()
    host.frame = frame  # type: ignore[attr-defined]
    host._settings = InkwellSettings()  # type: ignore[attr-defined]
    host._preference_saver = SimpleNamespace(queue=queued.append)  # type: ignore[attr-defined]
    host._announce = lambda message, **_k: said.append(message)  # type: ignore[attr-defined]
    menu = wx.Menu()
    item_id = host._append_learn_mode_row(menu)
    bar = wx.MenuBar()
    bar.Append(menu, "&Abbreviations")
    frame.SetMenuBar(bar)
    label = bar.FindItemById(item_id).GetItemLabel()
    assert label.startswith("Lea&rn Mode\t") and bar.IsChecked(item_id) is False
    host.toggle_learn_mode()
    assert host._settings.learn_mode is True and bar.IsChecked(item_id) is True  # type: ignore[attr-defined]
    assert said[-1].startswith("Learn mode on") and len(queued) == 1
    host.toggle_learn_mode()
    assert bar.IsChecked(item_id) is False and said[-1].startswith("Learn mode off")
