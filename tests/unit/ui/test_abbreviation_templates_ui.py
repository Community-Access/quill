"""The abbreviation windows' template tools, groups, programs, Quick Insert review
and importing (IW-TPL-6, IW-TPL-9, IW-TPL-14, IW-TPL-16, IW-TPL-20, IW-ORG-1,
IW-ORG-2, IW-ORG-4, IW-SR-4, IW-IMP). Shared by Quill Inkwell, QUILL and QUILL Lite.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _entry(trigger: str, text: str = "", **kw: Any) -> Abbreviation:
    return Abbreviation(id=trigger, abbreviation=trigger, expansion=text or f"{trigger} text", **kw)


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _edit(frame: Any, entry: Abbreviation | None = None, library: Any = None) -> Any:
    from quill.ui.abbreviation_manager_dialog import _AbbreviationEditDialog

    return _AbbreviationEditDialog(frame, entry, library=library)


# -- Insert Variable ---------------------------------------------------------- #


def test_the_variable_menu_lists_every_catalogue_row_by_group(frame: Any) -> None:
    from quill.core.expansion.variables import CATALOGUE, GROUPS

    dlg = _edit(frame)
    try:
        menu, rows = dlg.variable_menu()
        try:
            titles = [item.GetItemLabelText() for item in menu.GetMenuItems()]
            assert titles == list(GROUPS)
            assert list(rows.values()) == [v for g in GROUPS for v in CATALOGUE if v.group == g]
            # Every submenu row has an access key, and none is claimed twice.
            for item in menu.GetMenuItems():
                letters = [
                    row.GetItemLabel().split("&", 1)[1][:1].lower()
                    for row in item.GetSubMenu().GetMenuItems()
                    if "&" in row.GetItemLabel()
                ]
                assert len(letters) == len(set(letters))
        finally:
            menu.Destroy()
    finally:
        dlg.close()


def test_a_variable_goes_in_at_the_caret_after_asking_its_parts(frame: Any, monkeypatch) -> None:
    from quill.core.expansion.variables import CATALOGUE

    dlg = _edit(frame)
    try:
        dlg._exp_ctrl.SetValue("Dear , thanks")
        dlg._exp_ctrl.SetInsertionPoint(5)
        text_box = next(v for v in CATALOGUE if v.keyword == "field" and len(v.parts) == 1)
        monkeypatch.setattr(dlg, "ask_parts", lambda _v: {"label": "Name"})
        dlg.insert_variable(text_box)
        assert dlg._exp_ctrl.GetValue() == "Dear ${field:Name}, thanks"
        assert dlg._exp_ctrl.GetInsertionPoint() == len("Dear ${field:Name}")
        # A section goes in open and closed, with the caret between.
        section = next(v for v in CATALOGUE if v.closing)
        monkeypatch.setattr(dlg, "ask_parts", lambda _v: {})
        dlg._exp_ctrl.SetValue("")
        dlg.insert_variable(section)
        value, caret = dlg._exp_ctrl.GetValue(), dlg._exp_ctrl.GetInsertionPoint()
        assert value.endswith(section.closing) and caret == len(value) - len(section.closing)
        # Cancelling the questions inserts nothing.
        monkeypatch.setattr(dlg, "ask_parts", lambda _v: None)
        dlg.insert_variable(text_box)
        assert dlg._exp_ctrl.GetValue() == value
    finally:
        dlg.close()


def test_build_with_wizard_opens_the_builder_and_writes_its_result_back(
    frame: Any, monkeypatch
) -> None:
    import quill.ui.abbreviation_edit_more as more

    calls: list[dict[str, Any]] = []
    answers: list[str | None] = ["Dear ${field:Name}, thanks", None]

    def fake_builder(parent: Any, *, initial_text: str = "", lookup: Any = None) -> str | None:
        calls.append({"parent": parent, "initial_text": initial_text, "lookup": lookup})
        return answers.pop(0)

    monkeypatch.setattr(more, "run_template_builder", fake_builder)
    library = _library(_entry("sig", "Best regards"))
    dlg = _edit(frame, library=library)
    try:
        button = dlg._wizard_btn
        assert button.GetLabel() == "Build with &Wizard..."
        assert button.GetHelpText().startswith("Alt+W. ")
        dlg._exp_ctrl.SetValue("Dear , thanks")
        click = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
        click.SetEventObject(button)
        button.GetEventHandler().ProcessEvent(click)
        assert len(calls) == 1
        assert calls[0]["parent"] is dlg.dialog
        assert calls[0]["initial_text"] == "Dear , thanks"
        # The builder sees the library's entries, so its preview can show them.
        assert calls[0]["lookup"] is not None
        assert dlg._exp_ctrl.GetValue() == "Dear ${field:Name}, thanks"
        # Cancelling the builder leaves the expansion exactly as it was.
        button.GetEventHandler().ProcessEvent(click)
        assert len(calls) == 2
        assert calls[1]["initial_text"] == "Dear ${field:Name}, thanks"
        assert dlg._exp_ctrl.GetValue() == "Dear ${field:Name}, thanks"
    finally:
        dlg.close()


def test_build_with_wizard_without_a_library_passes_no_lookup(frame: Any, monkeypatch) -> None:
    import quill.ui.abbreviation_edit_more as more

    seen: list[Any] = []
    monkeypatch.setattr(
        more,
        "run_template_builder",
        lambda _parent, *, initial_text="", lookup=None: seen.append(lookup) or None,
    )
    dlg = _edit(frame)
    try:
        dlg.build_with_wizard()
        assert seen == [None]
    finally:
        dlg.close()


def test_the_parts_window_starts_with_each_default(frame: Any) -> None:
    from quill.core.expansion.variables import CATALOGUE
    from quill.ui.abbreviation_edit_more import _PartsDialog

    number = next(v for v in CATALOGUE if v.keyword == "number")
    asker = _PartsDialog(frame, number)
    try:
        assert asker.answers() == {p.name: p.default for p in number.parts}
        assert asker.dialog.GetTitle() == "Insert Variable"
    finally:
        asker.close()


# -- extra triggers, pattern, programs, and the check on save --------------- #


def test_extra_triggers_pattern_and_programs_round_trip(frame: Any) -> None:
    entry = _entry("addr", aliases=("myaddr",), apps=("outlook",))
    dlg = _edit(frame, entry)
    try:
        assert dlg._aliases_ctrl.GetValue() == "myaddr"
        assert dlg._apps_ctrl.GetValue() == "outlook"
        dlg._aliases_ctrl.SetValue("myaddr, home addr ,, ADDR, myaddr")
        dlg._pattern_ctrl.SetValue(True)
        dlg._apps = ("outlook", "thunderbird")
        dlg.apply_to(entry)
        assert entry.aliases == ("myaddr", "home addr")
        assert entry.pattern is True and entry.apps == ("outlook", "thunderbird")
    finally:
        dlg.close()


def test_save_says_template_pattern_nesting_and_conflict_problems(frame: Any) -> None:
    library = _library(_entry("sig2", category="Work"), _entry("addr"))
    dlg = _edit(frame, library=library)
    try:
        dlg._abbr_ctrl.SetValue("sig")
        dlg._exp_ctrl.SetValue("${optional:Refund}money back ${abbr:nothere}")
        problems = dlg.save_problems()
        text = " ".join(problems).lower()
        assert "sig is also the start of sig2 in the work group" in text
        assert "nothere" in text
        assert any("end" in p.lower() or "close" in p.lower() for p in problems)
        dlg._abbr_ctrl.SetValue("(")
        dlg._exp_ctrl.SetValue("fine")
        dlg._pattern_ctrl.SetValue(True)
        assert any("pattern" in p.lower() for p in dlg.save_problems())
    finally:
        dlg.close()


class _Event:
    skipped = False

    def Skip(self) -> None:  # noqa: N802 - wx's name
        self.skipped = True


def test_ok_with_problems_goes_back_by_default_and_can_save_anyway(frame: Any, monkeypatch) -> None:
    library = _library(_entry("sig"))
    dlg = _edit(frame, library=library)
    try:
        dlg._abbr_ctrl.SetValue("sig")
        dlg._exp_ctrl.SetValue("Mine")
        asked: list[list[str]] = []
        monkeypatch.setattr(dlg, "keep_despite", lambda p: asked.append(p) or False)
        event = _Event()
        dlg._on_ok(event)
        assert event.skipped is False
        assert asked and "sig is also the trigger of another abbreviation" in asked[0][0].lower()
        monkeypatch.setattr(dlg, "keep_despite", lambda _p: True)
        event = _Event()
        dlg._on_ok(event)
        assert event.skipped is True
    finally:
        dlg.close()


def test_a_clean_entry_saves_without_a_question(frame: Any, monkeypatch) -> None:
    dlg = _edit(frame, library=_library(_entry("btw")))
    try:
        dlg._abbr_ctrl.SetValue("omw")
        dlg._exp_ctrl.SetValue("On my way, ${field:Name}.")
        monkeypatch.setattr(dlg, "keep_despite", lambda _p: pytest.fail("asked"))
        event = _Event()
        dlg._on_ok(event)
        assert event.skipped is True
    finally:
        dlg.close()


def test_programs_window_adds_and_removes_by_name(frame: Any, monkeypatch) -> None:
    from quill.ui import abbreviation_programs_dialog as mod

    monkeypatch.setattr(mod, "running_program_stems", lambda exclude=(): ["notepad"])
    said: list[str] = []
    dlg = mod.ProgramsDialog(frame, ("Outlook.exe",), announce=said.append)
    try:
        assert dlg.apps == ("outlook",)
        dlg.entry.SetValue(r"C:\Program Files\Mozilla Thunderbird\thunderbird.exe")
        dlg.add_typed()
        assert dlg.apps == ("outlook", "thunderbird") and said[-1] == "Added thunderbird."
        dlg.list.SetSelection(0)
        dlg.remove_selected()
        dlg.list.SetSelection(0)
        dlg.remove_selected()
        assert dlg.apps == () and said[-1].endswith("It works in every program.")
    finally:
        dlg.close()
    assert mod.describe_programs(()) == "Every program"


# -- delete warning ------------------------------------------------------------ #


def test_delete_says_what_else_uses_the_entry(frame: Any) -> None:
    from quill.ui.abbreviation_manager_dialog import AbbreviationManagerDialog

    library = _library(
        _entry("sig", "Jeff"),
        _entry("mail1", "Hi ${abbr:sig}"),
        _entry("mail2", "Bye ${abbr:SIG}"),
        _entry("btw"),
    )
    manager = AbbreviationManagerDialog(frame, library)
    try:
        assert manager.delete_warning(library.abbreviations[0]) == (
            "sig is used by 2 other abbreviations"
        )
        assert manager.delete_warning(library.abbreviations[3]) == ""
    finally:
        manager.close()


# -- groups ---------------------------------------------------------------------- #


def test_groups_switch_off_and_on_and_set_programs(frame: Any, monkeypatch) -> None:
    from quill.ui import abbreviation_groups_dialog as mod
    from quill.ui import abbreviation_programs_dialog as programs

    library = _library(
        _entry("wsig", category="Work"),
        _entry("wsig2", category="Work"),
        _entry("hola", category="Spanish"),
    )
    saves: list[int] = []
    said: list[str] = []
    dlg = mod.GroupsDialog(frame, library, lambda: saves.append(1) or True, said.append)
    try:
        assert [dlg.list.GetString(i) for i in range(dlg.list.GetCount())] == [
            "Spanish, on, 1 abbreviation, every program",
            "Work, on, 2 abbreviations, every program",
        ]
        assert "wsig is also the start of wsig2" in dlg.conflicts.GetValue()
        dlg.list.SetSelection(1)
        dlg.sync()
        dlg.toggle_selected()
        assert library.group_is_on("Work") is False
        assert said[-1] == "Work is off: its 2 abbreviations will not expand."
        assert dlg.list.GetString(1).startswith("Work, off")
        assert dlg.toggle.GetLabel() == "Turn &On"
        monkeypatch.setattr(programs, "choose_program_rule", lambda *_a, **_k: (("outlook",), ()))
        dlg.choose_programs()
        assert [a.apps for a in library.abbreviations] == [("outlook",), ("outlook",), ()]
        assert dlg.list.GetString(1).endswith("outlook")
        assert [r.label for r in dlg.context_rows()] == [
            "Turn &On",
            "&Programs...",
            "How It &Arrives...",
        ]
        dlg.toggle_selected()
        assert library.group_is_on("Work") is True and len(saves) == 3
    finally:
        dlg.close()


# -- Quick Insert ---------------------------------------------------------------- #


def test_quick_insert_lists_the_summary_filters_by_group_and_reviews(
    frame: Any, monkeypatch
) -> None:
    from quill.ui import quick_insert_dialog as mod

    library = _library(
        _entry("letter", "Dear ${field:Name},\nThanks", category="Work"),
        _entry("btw", "by the way"),
    )
    dlg = mod.QuickInsertDialog(frame, library)
    try:
        rows = {dlg._list.GetItemText(i, 0): dlg._list.GetItemText(i, 1) for i in range(2)}
        assert rows == {"letter": "2 lines, 1 field: Name", "btw": "1 line"}
        dlg._group_ctrl.SetSelection(dlg._group_ctrl.FindString("Work"))
        dlg._on_filter(None)
        assert dlg._list.GetItemCount() == 1
        assert dlg.review_text_of(library.abbreviations[0]) == (
            "Asks first: Name. Then types:\nDear ,\nThanks"
        )
        assert dlg.review_text_of(library.abbreviations[1]) == "by the way"
        shown: list[str] = []

        class _Review:
            def __init__(self, _parent: Any, trigger: str, text: str) -> None:
                shown.append(f"{trigger}: {text}")

            def show(self) -> int:
                return wx.ID_CANCEL

            def close(self) -> None:
                pass

        monkeypatch.setattr(mod, "_ReviewDialog", _Review)
        dlg.review_selected()
        assert shown and shown[0].startswith("letter: ") and dlg.chosen is None
        labels = [row.label for row in dlg._context_rows()]
        assert labels == ["&Insert", "&Review...", "&Hear", "Vie&w", "&Copy Expansion"]
    finally:
        dlg.close()


# -- importing ------------------------------------------------------------------- #


def test_the_import_window_lists_every_importer_and_explains_the_blocked_ones(
    frame: Any,
) -> None:
    from quill.core.expansion.importers import menu_entries
    from quill.ui.abbreviation_import_dialog import ImportSourceDialog

    dlg = ImportSourceDialog(frame)
    try:
        keys = [row.key for row in dlg.rows]
        assert keys[:2] == ["detect", "backup"]
        assert keys[2:] == [info.key for info in menu_entries()]
        blocked = [row for row in dlg.rows if not row.available]
        assert blocked and all("needs a sample file" in row.label for row in blocked)
        dlg.list.SetSelection(dlg.rows.index(blocked[0]))
        dlg.sync()
        assert "sample" in dlg.about.GetValue()
        assert "sample" in dlg.refusal()
        dlg.list.SetSelection(0)
        assert dlg.refusal() == ""
    finally:
        dlg.close()


def _espanso(tmp_path: Path) -> Path:
    path = tmp_path / "base.yml"
    path.write_text(
        "matches:\n"
        "  - trigger: ':sig'\n    replace: 'Theirs'\n"
        "  - trigger: ':addr'\n    replace: '12 High Street'\n",
        encoding="utf-8",
    )
    return path


def test_import_previews_applies_into_a_group_and_undoes(
    quill_data_dir: Path, frame: Any, monkeypatch, tmp_path: Path
) -> None:
    from quill.core.expansion.importers import import_file
    from quill.ui import abbreviation_import_dialog as mod

    library = _library(_entry(":sig", "Mine"))
    seen: dict[str, Any] = {}

    def show(self: Any) -> int:
        seen["summary"] = self.summary.GetValue()
        seen["details"] = [self.details.GetString(i) for i in range(self.details.GetCount())]
        self.group.SetValue("Espanso things")
        return wx.ID_OK

    monkeypatch.setattr(mod.ImportPreviewDialog, "show", show)
    said: list[str] = []
    monkeypatch.setattr(mod, "_say", lambda _h, _p, sentence, *_a, **_k: said.append(sentence))
    changed: list[int] = []
    report = import_file(_espanso(tmp_path))
    assert mod.preview_and_apply(
        frame, library, report, save=lambda: True, on_changed=lambda: changed.append(1)
    )
    assert seen["summary"].startswith("2 entries, 1 conflict")
    assert any(":sig is already in your library" in line for line in seen["details"])
    groups = {a.abbreviation: (a.category, a.expansion) for a in library.abbreviations}
    assert groups == {":sig": ("", "Mine"), ":addr": ("Espanso things", "12 High Street")}
    assert said[-1] == (
        "Imported 1 abbreviation into Espanso things. Undo Last Import takes them back."
    )

    class _Yes:
        def __init__(self, *_a: Any, **_k: Any) -> None:
            pass

        def ShowModal(self) -> int:  # noqa: N802 - wx's name
            return wx.ID_YES

        def Destroy(self) -> None:  # noqa: N802 - wx's name
            pass

    monkeypatch.setattr(mod.wx, "MessageDialog", _Yes)
    assert mod.undo_last_import(frame, library, save=lambda: True, on_changed=lambda: None)
    assert [a.abbreviation for a in library.abbreviations] == [":sig"]
    assert said[-1] == "Took back the last import: 1 abbreviation."
    assert not mod.undo_last_import(frame, library, save=lambda: True)
    assert said[-1] == "There is no import to undo."


def test_a_cancelled_preview_changes_nothing(frame: Any, monkeypatch, tmp_path: Path) -> None:
    from quill.core.expansion.importers import import_file
    from quill.ui import abbreviation_import_dialog as mod

    monkeypatch.setattr(mod.ImportPreviewDialog, "show", lambda _self: wx.ID_CANCEL)
    library = _library(_entry("btw"))
    assert not mod.preview_and_apply(frame, library, import_file(_espanso(tmp_path)))
    assert [a.abbreviation for a in library.abbreviations] == ["btw"]


def test_undo_warns_about_entries_edited_since(quill_data_dir: Path) -> None:
    from quill.core.expansion.importers import ImportedEntry, ImportReport, apply_plan, plan_import
    from quill.core.expansion.importers.last_import import (
        edited_since,
        load_last_import,
        save_last_import,
        undo_kept,
    )

    report = ImportReport(format_name="Espanso", source_name="base.yml")
    report.add(ImportedEntry("addr", "12 High Street", "match 1"))
    plan = plan_import(report, [])
    result = apply_plan([], plan, new_id=lambda: "n1")
    save_last_import(result.record, plan)
    kept = load_last_import()
    assert kept is not None and kept.summary().startswith("1 abbreviation added from base.yml")
    result.entries[0].expansion = "14 High Street"
    assert edited_since(result.entries, kept) == ["addr"]
    after, count = undo_kept(result.entries, kept)
    assert after == [] and count == 1
