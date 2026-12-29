"""Quill Inkwell's tools for the text in any program, on the real frame.

IW-SPELL-1, IW-SPELL-4 to IW-SPELL-8, IW-SEL-1 to IW-SEL-3, IW-WRITE-4,
IW-WRITE-5, IW-CMD-2 and IW-CMD-4. Real frames and real dialogs, never shown
(the modal seam answers for the person); Safe Mode, so no keyboard hook and no
system-wide key. The other program is a fake: its focused control, its
selection, and what was written back.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.usefixtures("closed_machine_doors")


class FakeTarget:
    """The focused control of another program."""

    def __init__(self, window: int = 101, *, protected: bool = False) -> None:
        self.window_handle = window
        self.protected = protected
        self.process_name = "notepad.exe"

    def same_identity(self, other: Any) -> bool:
        return other is not None and other.window_handle == self.window_handle

    def supports(self, _capability: Any) -> bool:
        return True


class FakeRuntime:
    def __init__(self, selected: str = "") -> None:
        self.selected = selected
        self.replaced: list[tuple[str, str]] = []

    def capture_selection(self, *, expected_window: int) -> Any:
        return SimpleNamespace(selected_text=self.selected)

    def replace_selection(self, replacement: Any, *, expected_window: int) -> Any:
        from quill.core.external_text import ExternalTextReason, OperationResult, OperationStatus

        self.replaced.append((replacement.expected_source, replacement.replacement_text))
        return OperationResult(OperationStatus.APPLIED, ExternalTextReason.APPLIED, "")


@pytest.fixture
def inkwell(quill_data_dir: Path, wx_session_app):
    from quill.apps.inkwell import QuillInkwellFrame

    frame = QuillInkwellFrame(safe_mode=True)
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    frame.target = FakeTarget()
    frame.runtime = FakeRuntime()
    frame.copied = []
    frame._destination_now = lambda: frame.target
    frame._text_runtime = lambda: frame.runtime
    frame._bring_back = lambda _window: None
    frame._after_focus_settles = lambda action: action()
    frame._inkwell_in_front = lambda: False
    frame._copy_to_clipboard = lambda text: frame.copied.append(text) or True
    frame.held = []
    frame._insert_held = lambda held, after=None: frame.held.append(held)
    yield frame
    frame._preference_saver.flush()
    frame._task_manager.shutdown(wait=True)
    timer = getattr(frame, "_ipc_timer", None)
    if timer is not None:
        timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()


def _labels(frame: Any, title: str) -> list[str]:
    bar = frame.frame.GetMenuBar()
    menu = bar.GetMenu(bar.FindMenu(title))
    return [i.GetItemLabel() for i in menu.GetMenuItems() if not i.IsSeparator()]


def _answer(frame: Any, act) -> list[str]:
    """The modal seam: *act(dialog)* plays the person, then OK; the titles shown."""
    titles: list[str] = []

    def show(dialog: Any, title: str = "") -> int:
        titles.append(title)
        return act(dialog)

    frame._show_modal_dialog = show
    return titles


def _ok(change=lambda _d: None):
    def act(dialog: Any) -> int:
        change(dialog)
        return wx.ID_OK

    return act


# -- the menus --------------------------------------------------------------- #


def test_the_tools_menu_holds_the_tools_with_their_keys(inkwell) -> None:
    labels = _labels(inkwell, "Tools")
    assert labels[:2] == ["&Preferences...\tCtrl+,", "App &Sounds\tAlt+Shift+M"]
    assert labels[2:] == [
        "Spell &Check the Selection\tF7",
        "Spell and &Define the Word\tShift+F7",
        "C&hange Case of the Selection...\tShift+F3",
        "Co&unt the Selection\tCtrl+Alt+Shift+C",
        "Copy a &Table...\tCtrl+Alt+T",
        "Symbols and &Emoji...\tCtrl+Shift+F2",
        "Insert by &Alt Code...\tCtrl+Shift+F3",
        "&Quick Note...\tCtrl+Alt+N",
        "&Notes for Programs...\tCtrl+Alt+Shift+N",
    ]
    letters = [label.split("&")[1][0].lower() for label in labels]
    assert len(letters) == len(set(letters))


def test_help_has_ask_how_to_and_copy_last_announcement(inkwell) -> None:
    labels = _labels(inkwell, "Help")
    assert "Ask Inkwell How &To...\tCtrl+F1" in labels
    assert "&Copy Last Announcement\tCtrl+F9" in labels
    letters = [label.split("&")[1][0].lower() for label in labels if "&" in label]
    assert len(letters) == len(set(letters))


def test_the_tray_has_quick_note(inkwell, monkeypatch) -> None:
    menu = wx.Menu()
    inkwell._build_tray_menu(menu)
    rows = [i.GetItemLabel() for i in menu.GetMenuItems() if not i.IsSeparator()]
    assert "Quick &Note..." in rows
    opened: list[bool] = []
    monkeypatch.setattr(inkwell, "open_quick_note", lambda: opened.append(True))
    item = next(i for i in menu.GetMenuItems() if i.GetItemLabel() == "Quick &Note...")
    event = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
    menu.ProcessEvent(event)
    assert opened == [True]
    menu.Destroy()


def test_the_command_palette_says_each_commands_key(inkwell) -> None:
    """IW-CMD-2: finding a command once teaches its key."""
    from quill.ui.menu_palette import find, menu_rows

    rows = find(menu_rows(inkwell.frame.GetMenuBar()), "count the selection")
    assert rows[0].key == "Ctrl+Alt+Shift+C"
    assert rows[0].spoken() == "Count the Selection, Ctrl+Alt+Shift+C -- Tools"
    from quill.ui.menu_palette import MenuRow

    no_key = MenuRow(1, "Help", "Release Channel", False, False, True)
    assert no_key.spoken() == "Release Channel -- Help"


# -- case, counts and putting back (IW-SPELL-7, IW-SPELL-8) ------------------- #


def test_change_case_puts_the_new_text_back_in_place(inkwell) -> None:
    inkwell.runtime.selected = "the quick fox"
    titles = _answer(inkwell, _ok(lambda d: d.listbox.SetSelection(0)))  # UPPERCASE
    inkwell.change_selection_case()
    assert titles == ["Change Case"]
    assert inkwell.runtime.replaced == [("the quick fox", "THE QUICK FOX")]
    assert inkwell.said[-1] == "Changed to UPPERCASE."


def test_cancelling_the_case_changes_nothing(inkwell) -> None:
    inkwell.runtime.selected = "the quick fox"
    _answer(inkwell, lambda _d: wx.ID_CANCEL)
    inkwell.change_selection_case()
    assert inkwell.runtime.replaced == [] and inkwell.said == []


def test_count_says_the_selections_words(inkwell) -> None:
    inkwell.runtime.selected = "One two.\nThree."
    inkwell.count_selection()
    assert inkwell.said == ["Selection: 3 words, 15 characters, 2 lines, 2 paragraphs."]


def test_a_password_box_is_never_read(inkwell) -> None:
    inkwell.target = FakeTarget(protected=True)
    inkwell.runtime.selected = "secret"
    inkwell.count_selection()
    assert inkwell.said == ["That is a password field, so Inkwell does not read it."]


def test_nothing_selected_is_said(inkwell) -> None:
    inkwell.runtime.selected = "  "
    inkwell.count_selection()
    assert inkwell.said == ["Select some text first, then press the key again."]


def test_from_inkwells_own_menu_it_steps_aside_first(inkwell) -> None:
    targets = [None, inkwell.target]
    stepped: list[bool] = []
    inkwell._destination_now = lambda: targets.pop(0) if targets else inkwell.target
    inkwell._inkwell_in_front = lambda: True
    inkwell._step_aside = lambda: stepped.append(True)
    inkwell.runtime.selected = "one two"
    inkwell.count_selection()
    assert stepped == [True]
    assert inkwell.said[-1].startswith("Selection: 2 words")


def test_a_focus_that_moved_is_never_written_to_and_copy_is_offered(inkwell) -> None:
    inkwell.runtime.selected = "the quick fox"
    calls = [inkwell.target, FakeTarget(window=999)]
    inkwell._destination_now = lambda: calls.pop(0) if calls else None
    inkwell._ask_copy_instead = lambda said: inkwell.said.append(said) or True
    _answer(inkwell, _ok(lambda d: d.listbox.SetSelection(0)))  # UPPERCASE
    inkwell.change_selection_case()
    assert inkwell.runtime.replaced == []
    assert inkwell.said[0] == "Nothing was put back, because the focus is not where you started."
    assert inkwell.copied == ["THE QUICK FOX"]
    assert inkwell.said[-1] == "Copied the new text."


# -- spelling and the word (IW-SPELL-1, IW-SPELL-4) ---------------------------- #


def test_spell_check_the_selection_puts_the_corrections_back(inkwell, monkeypatch) -> None:
    import quill.ui.spell_review as spell_review

    def review(_wx, _parent, text, apply, **kwargs):
        assert kwargs["scope_label"] == "selection"
        start = text.index("teh")
        apply(start, start + 3, "the")
        return True

    monkeypatch.setattr(spell_review, "review_text", review)
    inkwell.runtime.selected = "I saw teh cat"
    inkwell.spell_check_selection()
    assert inkwell.runtime.replaced == [("I saw teh cat", "I saw the cat")]
    assert inkwell.said[-1] == "Corrected."


def test_spell_check_with_nothing_changed_writes_nothing(inkwell, monkeypatch) -> None:
    import quill.ui.spell_review as spell_review

    monkeypatch.setattr(spell_review, "review_text", lambda *_a, **_k: True)
    inkwell.runtime.selected = "All fine here"
    inkwell.spell_check_selection()
    assert inkwell.runtime.replaced == []


def test_look_up_word_replaces_it_with_the_chosen_synonym(inkwell) -> None:
    inkwell._text_before_caret = lambda _target: "I am happy. "
    seen: list[Any] = []

    def window(report: Any) -> str:
        seen.append(report)
        return "glad"

    inkwell._word_window = window
    inkwell.look_up_word()
    assert seen[0].word == "happy"
    held = inkwell.held[0]
    assert held.text == "glad. " and held.backspace_count == len("happy. ")


def test_the_word_window_lists_facts_and_chooses_a_synonym(inkwell) -> None:
    from quill.apps.inkwell_tools_windows import WordInfoDialog
    from quill.core.inkwell_tools.word_info import word_report

    report = word_report("happy", dictionary=set())
    dialog = WordInfoDialog(inkwell.frame, report, define=None)
    try:
        assert dialog.GetTitle() == "Word: happy"
        assert dialog.facts.GetString(0) == "Spelling: h a p p y"
        dialog.words.SetSelection(1)
        assert dialog.chosen == report.choices[1][1]
    finally:
        dialog.Destroy()


def test_no_word_before_the_cursor_is_said(inkwell) -> None:
    inkwell._text_before_caret = lambda _target: "   "
    inkwell.look_up_word()
    assert inkwell.said == ["No word just before the cursor. Type one, then press the key."]


# -- symbols and Alt codes (IW-SPELL-5, IW-SPELL-6) ------------------------------ #


def test_a_symbol_found_by_name_is_inserted_and_remembered(inkwell) -> None:
    def pick(dialog: Any) -> None:
        dialog.query.SetValue("euro sign")
        dialog.refill()

    _answer(inkwell, _ok(pick))
    inkwell.open_symbol_picker()
    assert inkwell.held[0].text == "€"
    assert inkwell._tools().symbol_recent[0] == "€"


def test_an_empty_search_lists_favourites_then_recent(inkwell) -> None:
    from quill.apps.inkwell_tools_windows import SymbolPickerDialog

    tools = inkwell._tools()
    tools.symbol_recent = ["€", "✓"]
    tools.symbol_favourites = ["✓"]
    dialog = SymbolPickerDialog(inkwell.frame, tools, inkwell._announce)
    try:
        assert [row.char for row in dialog.shown] == ["✓", "€"]
        dialog.toggle_favourite()
        assert tools.symbol_favourites == [] and inkwell.said[-1] == "Removed from favourites."
    finally:
        dialog.Destroy()


def test_an_alt_code_inserts_its_character(inkwell) -> None:
    _answer(inkwell, _ok(lambda d: d.code.SetValue("0233")))
    inkwell.open_alt_code()
    assert inkwell.held[0].text == "é"


def test_an_alt_code_that_gives_nothing_is_said(inkwell) -> None:
    _answer(inkwell, _ok(lambda d: d.code.SetValue("99999999")))
    inkwell.open_alt_code()
    assert inkwell.held == [] and inkwell.said[-1] == "That code gives no character."


def test_your_own_alt_code_is_saved(inkwell) -> None:
    from quill.apps.inkwell_tools_windows import AltCodeDialog

    answers = iter(["999", "→"])
    dialog = AltCodeDialog(
        inkwell.frame, inkwell._tools(), inkwell._announce, lambda _p, _t: next(answers)
    )
    try:
        dialog.save_own()
        assert inkwell._tools().alt_codes == {"999": "→"}
        dialog.code.SetValue("999")
        assert dialog.chosen == "→"
        dialog.add_favourite()
        assert inkwell._tools().alt_favourites == ["999"]
    finally:
        dialog.Destroy()


# -- two-point selection and tables (IW-SEL-1, IW-SEL-2) -------------------------- #


def test_two_marks_copy_append_and_delete_the_text_between(inkwell, monkeypatch) -> None:
    import quill.platform.windows.foreground as foreground
    import quill.platform.windows.selection_text as selection_text

    marks = iter(["start", "end"])
    monkeypatch.setattr(foreground, "foreground_window_info", lambda: SimpleNamespace(hwnd=5))
    monkeypatch.setattr(selection_text, "mark_here", lambda _hwnd: next(marks))
    monkeypatch.setattr(selection_text, "text_between", lambda a, b: "the marked words")
    monkeypatch.setattr(selection_text, "select_between", lambda a, b: True)
    inkwell.copy_marked_text()
    assert inkwell.said[-1] == "Mark the start first: the Inkwell key, then B."
    inkwell.mark_selection_start()
    assert inkwell.said[-1].startswith("Start marked.")
    inkwell.copy_marked_text()
    assert inkwell.said[-1] == "Mark the end first: the Inkwell key, then N."
    inkwell.mark_selection_end()
    assert inkwell.said[-1].startswith("End marked: 3 words between the marks, selected.")
    inkwell.copy_marked_text()
    assert inkwell.copied == ["the marked words"] and inkwell.said[-1] == "Copied 3 words."
    inkwell._clipboard_text = lambda: "before"
    inkwell.append_marked_text()
    assert inkwell.copied[-1] == "before\nthe marked words"
    deletes: list[bool] = []
    inkwell._press_delete = lambda: deletes.append(True) or True
    inkwell.delete_marked_text()
    assert deletes == [True] and inkwell.said[-1] == "Deleted the marked text."


def test_a_program_without_text_to_mark_is_said(inkwell, monkeypatch) -> None:
    import quill.platform.windows.foreground as foreground
    import quill.platform.windows.selection_text as selection_text

    monkeypatch.setattr(foreground, "foreground_window_info", lambda: SimpleNamespace(hwnd=5))
    monkeypatch.setattr(selection_text, "mark_here", lambda _hwnd: None)
    inkwell.mark_selection_start()
    assert "cannot mark a place here" in inkwell.said[-1]


def test_table_capture_copies_the_row_you_are_in(inkwell) -> None:
    from quill.core.inkwell_tools.tables import CapturedTable

    inkwell._read_table = lambda: CapturedTable((("a", "b"), ("c", "d")), ("H1", "H2"), 1, 0)
    titles = _answer(inkwell, _ok(lambda d: d.listbox.SetSelection(1)))  # the row
    inkwell.capture_table()
    assert titles == ["Copy a Table"]
    assert inkwell.copied == ["c\td"] and inkwell.said[-1] == "Copied this row."


def test_outside_a_table_is_said(inkwell) -> None:
    inkwell._read_table = lambda: None
    inkwell.capture_table()
    assert inkwell.said == ["Table Capture works in a table: move into a cell first."]


# -- copy last announcement, plain text, how to (IW-SEL-3, IW-CMD-4) -------------- #


def test_copy_last_announcement(inkwell) -> None:
    inkwell._last_announcement_text = lambda: ""
    inkwell.copy_last_announcement()
    assert inkwell.said[-1] == "Quill Inkwell has said nothing yet to copy."
    inkwell._last_announcement_text = lambda: "Expanded brb."
    inkwell.copy_last_announcement()
    assert inkwell.copied == ["Expanded brb."]
    assert inkwell.said[-1] == "Copied what Inkwell said last."


def test_the_clipboard_made_plain_text(inkwell) -> None:
    inkwell._clipboard_text = lambda: "Bold words"
    inkwell.clipboard_as_plain_text()
    assert inkwell.copied == ["Bold words"]
    assert inkwell.said[-1] == "The clipboard is plain text now."


def test_ask_how_to_answers_from_the_guide(inkwell) -> None:
    answer = inkwell.how_to_answer("how do I turn off a group")
    assert "group" in answer.lower()
    assert inkwell.said[-1] == answer
    assert inkwell.how_to_answer("  ").startswith("Type a question first")


def test_the_how_to_window_has_no_ai_button_in_safe_mode(inkwell) -> None:

    found: list[str] = []

    def act(dialog: Any) -> int:
        dialog.question.SetValue("how do I turn off a group")
        dialog.look_up()
        found.append(dialog.answer.GetValue())
        labels = [c.GetLabel() for c in dialog.GetChildren() if isinstance(c, wx.Button)]
        assert "Ask the &AI from the Guide" not in labels
        return wx.ID_CANCEL

    _answer(inkwell, act)
    inkwell.ask_inkwell_how()
    assert "group" in found[0].lower()


# -- notes (IW-WRITE-4, IW-WRITE-5) ----------------------------------------------- #


def test_a_quick_note_is_saved_in_quill_notes(inkwell, tmp_path: Path) -> None:
    inkwell._notes_folder = lambda: tmp_path / "Quill Notes"
    titles = _answer(inkwell, _ok(lambda d: d.text.SetValue("Call the bank.")))
    inkwell.open_quick_note()
    assert titles[0].startswith("Quick Note, ")
    saved = list((tmp_path / "Quill Notes").glob("Note *.txt"))
    assert len(saved) == 1 and saved[0].read_text(encoding="utf-8").strip() == "Call the bank."
    assert inkwell.said[-1] == f"Saved in Quill Notes as {saved[0].name}."


def test_an_empty_quick_note_is_not_saved(inkwell, tmp_path: Path) -> None:
    inkwell._notes_folder = lambda: tmp_path / "Quill Notes"
    _answer(inkwell, _ok())
    inkwell.open_quick_note()
    assert not (tmp_path / "Quill Notes").exists()
    assert inkwell.said[-1] == "The note was empty, so nothing was saved."


def test_a_note_for_a_program_is_kept_and_shown_there(inkwell, monkeypatch) -> None:
    import quill.ui.inkwell_text_viewer as viewer

    def write(dialog: Any) -> None:
        dialog.program.SetValue("outlook.exe")
        dialog.text.SetValue("Ctrl+Shift+M is a new message.")
        dialog.keep()

    _answer(inkwell, _ok(write))
    inkwell.edit_program_notes()
    assert inkwell._tools().program_notes == {"outlook.exe": "Ctrl+Shift+M is a new message."}
    shown: list[tuple[str, str]] = []
    monkeypatch.setattr(
        viewer, "show_text", lambda _p, _pl, _k, title, text: shown.append((title, text))
    )
    inkwell._front_process = lambda: "outlook.exe"
    inkwell.show_program_note()
    assert shown == [("Note for Outlook", "Ctrl+Shift+M is a new message.")]
    inkwell._front_process = lambda: "winword.exe"
    inkwell.show_program_note()
    assert inkwell.said[-1].startswith("No note for ")


def test_the_tools_windows_titles_are_in_the_help_catalogue() -> None:
    from quill.core.inkwell_surface_help import is_known_title

    for title in (
        "Change Case",
        "Copy a Table",
        "AI on the Selection",
        "Letters After the Inkwell Key",
        "Symbols and Emoji",
        "Insert by Alt Code",
        "Word: happy",
        "Quick Note, Tuesday 29 December 2026, 2:05 PM",
        "AI: Make it shorter",
        "Review Each Change",
        "Saved Prompts",
        "Inkwell Key",
    ):
        assert is_known_title(title), title
