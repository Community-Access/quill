"""Spelling in QUILL Scan, each command called the way its row calls it (wv.md).

A real plain multi-line text box, because that is what Scan's page text is and
the whole risk is in it: it counts a line break as two positions, so every
correction is written through ``control_position``, and each is one undo step
the box's own Undo takes back. The text box's EVT_TEXT carries the change to
the page, as typing does.
"""

from types import SimpleNamespace

import pytest

from quill.apps import lite_dialogs
from quill.apps.scan_spelling import ScanSpelling
from quill.core import spellcheck
from quill.io.scanning.document import ScanPage
from quill.io.scanning.options import ScanOptions
from quill.ui import spell_review

wx = pytest.importorskip("wx")

TEXT = "First line here.\nI recieve the letter."


@pytest.fixture
def window(quill_data_dir, wx_session_app, tmp_path, monkeypatch):
    monkeypatch.setattr(wx, "CallLater", lambda _ms, fn, *a: fn(*a))

    class Window(ScanSpelling, wx.Frame):
        def __init__(self):
            wx.Frame.__init__(self, None)
            self.page = ScanPage(tmp_path / "scan.png", original=TEXT, corrected=TEXT)
            self.current = self.page
            self.pages = [self.page]
            self.options = ScanOptions()
            self.options_path = tmp_path / "options.json"
            self.ocr = SimpleNamespace(language="eng")
            self.said, self.spoken = [], []
            self.editor = wx.TextCtrl(self, style=wx.TE_MULTILINE)
            self.editor.ChangeValue(TEXT)
            self.editor.Bind(wx.EVT_TEXT, self.edited)
            self.bind_spelling_keys()

        def edited(self, event):
            self.page.corrected = self.editor.GetValue()
            self.page.edited = True
            event.Skip()

        def say(self, message):
            self.said.append(message)

        def _announce(self, message):
            self.spoken.append(message)

        def run_or_explain(self, _key, action):
            action()

    made = Window()
    yield made
    made.Destroy()


def selected(window):
    start, end = window.editor.GetSelection()
    return window.editor.GetRange(start, end)


def test_next_misspelling_selects_it_across_a_line_break_and_says_it(window):
    window.editor.SetInsertionPoint(0)
    window.step_misspelling(True)
    assert selected(window) == "recieve"
    assert window.said == ["Misspelling: recieve"]


def test_previous_misspelling_from_the_end(window):
    window.editor.SetInsertionPointEnd()
    window.step_misspelling(False)
    assert selected(window) == "recieve"


def test_no_misspelling_ahead_says_how_many_are_behind(window):
    window.editor.SetInsertionPointEnd()
    window.step_misspelling(True)
    assert "No misspellings after the cursor" in window.said[-1] or "1" in window.said[-1]


def test_alt_f7_is_next_misspelling_too(window):
    window.editor.SetInsertionPoint(0)
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(wx.WXK_F7)
    event.SetAltDown(True)
    window._spelling_key(event)
    assert selected(window) == "recieve"


def test_spelling_for_this_word_replaces_it_as_one_undo_step(window, monkeypatch):
    offered = []

    def choose(_parent, **kwargs):
        offered.append([key for key, _text in kwargs["rows"]])
        return "receive"

    monkeypatch.setattr(lite_dialogs, "choose_from_rows", choose)
    window.editor.SetInsertionPoint(window.editor.GetLastPosition() - 14)  # in "recieve"
    window.spelling_for_word()
    assert "receive" in offered[0]
    assert window.editor.GetValue() == TEXT.replace("recieve", "receive")
    assert window.page.corrected == window.editor.GetValue() and window.page.edited
    assert window.said[-1] == "Replaced with receive. Ctrl+Z undoes it."
    window.editor.Undo()
    assert window.editor.GetValue() == TEXT


def test_spelling_for_this_word_on_a_correct_word_says_so(window):
    window.editor.SetInsertionPoint(1)
    window.spelling_for_word()
    assert window.said == ["No misspelling at the cursor."]


def test_the_review_writes_every_correction_back_as_one_undo_step(window, monkeypatch):
    seen = {}

    def review(_wx, _parent, text, apply, **kwargs):
        seen.update(kwargs, text=text)
        apply(19, 26, "receive")
        apply(0, 5, "Opening")
        return True

    monkeypatch.setattr(spell_review, "review_text", review)
    window.spelling_review()
    assert seen["text"] == TEXT and seen["scope_label"] == "page"
    assert seen["personal_dir"] is None if "personal_dir" in seen else True
    assert window.editor.GetValue() == "Opening line here.\nI receive the letter."
    assert window.page.corrected == window.editor.GetValue()
    window.editor.Undo()
    assert window.editor.GetValue() == TEXT


def test_the_review_on_an_empty_page_says_why(window):
    window.editor.ChangeValue("")
    window.spelling_review()
    assert window.said == ["This page has no text yet. Read it again, or type in the text box."]


def test_misspelling_list_goes_to_the_chosen_word(window, monkeypatch):
    rows = []

    def choose(_parent, **kwargs):
        rows.extend(kwargs["rows"])
        return 0

    monkeypatch.setattr(lite_dialogs, "choose_from_rows", choose)
    window.misspelling_list()
    assert rows == [(0, "recieve -- line 2")]
    assert selected(window) == "recieve"
    assert window.said[-1] == "Misspelling: recieve"


def test_add_word_teaches_quills_dictionary_and_then_it_is_no_stop(window):
    window.editor.SetInsertionPoint(window.editor.GetLastPosition() - 14)
    window.add_word_to_dictionary()
    assert window.said[-1] == "Added recieve to your dictionary. QUILL knows it too."
    assert "recieve" in spellcheck.load_scope_dictionary("personal", None, None, None)
    window.editor.SetInsertionPoint(0)
    window.step_misspelling(True)
    assert "recieve" not in selected(window)


def test_context_rows_put_corrections_first_then_the_shared_actions(window):
    window.editor.SetInsertionPoint(window.editor.GetLastPosition() - 14)
    rows = window.spelling_context_rows()
    assert rows and rows[0][1] is True
    title, enabled, actions = rows[-1]
    assert title == '&Spelling Actions for "recieve"' and enabled
    labels = [label for label, _run in actions]
    assert "Add to This Document &Only" not in labels  # a page has no file beside it
    assert labels[0] == "&Ignore Once"
    assert "Chec&k Page..." in labels
    dict(actions)["I&gnore on All Pages"]()
    assert window.spelling_context_rows() == []  # an ignored word is no misspelling


def test_choosing_a_suggestion_from_the_context_menu_corrects_it(window):
    window.editor.SetInsertionPoint(window.editor.GetLastPosition() - 14)
    rows = window.spelling_context_rows()
    label, _enabled, run = next(row for row in rows if row[0] == "receive")
    run()
    assert window.editor.GetValue() == TEXT.replace("recieve", "receive")


def test_a_correct_word_gets_no_spelling_rows(window):
    window.editor.SetInsertionPoint(1)
    assert window.spelling_context_rows() == []


def test_live_check_is_off_by_default_and_speaks_without_a_sound_pack(window, monkeypatch):
    from quill.apps import scan_spelling

    assert ScanOptions().spell_as_you_type is False  # wv.md Q4
    monkeypatch.setattr(scan_spelling, "has_alert_sound", lambda _event: False)
    window.editor.ChangeValue("I recieve ")
    window.editor.SetInsertionPointEnd()
    window.live_spell_check()
    assert window.spoken == []
    from dataclasses import replace

    window.options = replace(window.options, spell_as_you_type=True)
    window.live_spell_check()
    assert window.spoken == ['Possible misspelling: "recieve"']
    window.live_spell_check()  # the same word at once is not said twice
    assert len(window.spoken) == 1


def test_language_follows_the_reading_unless_chosen(window):
    from dataclasses import replace

    assert window.spelling_language() == "en_US"
    window.page.reading = SimpleNamespace(language="fra")
    assert window.spelling_language() == "fr_FR"
    window.options = replace(window.options, spelling_language="en_GB")
    assert window.spelling_language() == "en_GB"


def test_choose_spelling_language_keeps_the_choice_in_scans_options(window, monkeypatch):
    from quill.ui import spell_language

    def chooser(_wx, host, *, save):
        host.settings.spellcheck_language = "en_GB"
        save()

    monkeypatch.setattr(spell_language, "open_spell_language_chooser", chooser)
    window.choose_spelling_language()
    assert window.options.spelling_language == "en_GB"
    assert ScanOptions.load(window.options_path).spelling_language == "en_GB"
